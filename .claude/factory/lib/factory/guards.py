"""Hook logic: what each role may edit, read, run, spawn and ask. Pure functions over hook payloads."""
import json
import os
import re
import shlex
from pathlib import Path

from . import docs, ops, state, util

GOLDFISH = {"factory-goldfish-task", "factory-goldfish-set"}
# Roles that must not see factory artifacts (spec, interview, other tasks, reports).
NO_ARTIFACTS = GOLDFISH | {"factory-implementer", "factory-reviewer", "factory-docs", "factory-acceptor", "factory-scout"}
# Roles that are never resumed: every check is done by a fresh agent.
FRESH_ONLY = GOLDFISH | {"factory-reviewer", "factory-acceptor", "factory-docs"}
GATE = re.compile(r"\[FACTORY-GATE:([A-Za-z0-9-]+):([a-z0-9-]+)\]")
ARTIFACTS = "docs/factory"
PATH_RE = r"(/\S+)"


class Deny(Exception):
    pass


def _resolve(path, cwd):
    p = Path(os.path.expanduser(str(path)))
    if not p.is_absolute():
        p = Path(cwd) / p
    return Path(os.path.normpath(str(p)))


def _rel(path, root):
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return None


def _has_artifacts(relpath):
    return relpath is not None and re.search(r"(^|/)docs/factory(/|$)", relpath) is not None


def _worktree_of(cwd, root):
    """Root of the linked worktree containing cwd, if it lives under <root>/.claude/worktrees."""
    base = Path(root) / ".claude" / "worktrees"
    rel = _rel(Path(os.path.normpath(str(cwd))), base)
    if rel is None or rel in ("", "."):
        return None
    return base / rel.split("/")[0]


def _scratch(root):
    return util.run_dir(root) / "_scratch"


def _main_may_write(path, root, st):
    """Zones the main session (elephant) may write: its run's artifacts and a scratch directory."""
    if util.is_under(path, _scratch(root)):
        return True
    if st is None:
        return False
    rel = _rel(path, util.docs_dir(root, st["slug"]))
    return rel is not None and rel != "state.json" and not rel.startswith("reports/") and rel != "reports"


# ---- Edit / Write / NotebookEdit ------------------------------------------------------

def guard_edit(p, root):
    ti = p.get("tool_input") or {}
    target = ti.get("file_path") or ti.get("notebook_path")
    if not target:
        return
    cwd = p.get("cwd") or str(root)
    path = _resolve(target, cwd)
    rel = _rel(path, root)
    if rel is None:
        return  # outside the project: not our business
    agent = p.get("agent_type")
    st = state.load_or_none(root)

    if util.is_under(path, util.run_dir(root)):
        if util.is_under(path, _scratch(root)):
            return
        raise Deny("Nothing is written by hand under .claude/factory/run/: agent results are recorded there "
                   "automatically from each agent's final message. Temporary files of the main session go to "
                   ".claude/factory/run/_scratch/.")

    wt = _worktree_of(path, root)
    if wt is not None:
        own = _worktree_of(cwd, root)
        if agent != "factory-implementer" or own != wt:
            raise Deny("Only the factory-implementer agent that owns a task worktree may edit files in it.")
        inner = _rel(path, wt)
        if inner.startswith(".claude/") or _has_artifacts(inner):
            raise Deny("A task must not change factory files (.claude/) or factory artifacts (docs/factory/).")
        if st is None or not any(t["status"] == "in_progress" for t in st["tasks"].values()):
            raise Deny("No task is in progress in the active factory run.")
        return

    if rel == ".claude" or rel.startswith(".claude/"):
        raise Deny("Files under .claude/ are managed by the factory (`factory update`, `fx setup apply`); "
                   "they are never edited directly.")

    if _has_artifacts(rel):
        if agent is None and _main_may_write(path, root, st):
            return
        if rel.endswith("/state.json") or "/reports/" in rel:
            raise Deny("state.json and reports/ are written only by fx (.claude/factory/bin/fx).")
        raise Deny("Factory artifacts are written only by the main session, and only for the active run "
                   f"({'factory/' + st['slug'] if st else 'none active: start a run first'}).")

    if agent == "factory-docs":
        if not rel.endswith(".md"):
            raise Deny("The documentation agent edits Markdown files only.")
        d = rel.rsplit("/", 1)[0] if "/" in rel else ""
        if docs.is_excluded(d):
            raise Deny("This directory is outside the documentation tree.")
        if st is None or st["phase"] not in ("aggregate", "apply"):
            raise Deny("Documentation is written only during aggregation (after all tasks are merged) or after "
                       "the user approved an audit report.")
        if st["kind"] == "docs" and not state.gate_valid(root, st, "docs-report"):
            raise Deny("The user has not approved the audit report (or it changed after approval).")
        return

    if agent == "factory-implementer":
        raise Deny("You are not in your task worktree. Edit only files inside your own worktree "
                   "(your current working directory at start).")
    raise Deny("Every change to project files goes through an approved factory task. Start with "
               "/factory-feature (new functionality) or /factory-change (small change); code is then written "
               "by factory-implementer agents in task worktrees.")


# ---- Read / Grep / Glob ---------------------------------------------------------------

def guard_read(p, root):
    agent = p.get("agent_type")
    if agent not in NO_ARTIFACTS:
        return
    ti = p.get("tool_input") or {}
    cwd = p.get("cwd") or str(root)
    tool = p.get("tool_name")
    msg = ("This role works without factory artifacts (docs/factory/): it must judge the work only from what "
           "it was given and from the code. If something is missing, report it as a finding or a question.")
    for key in ("pattern", "glob"):
        value = str(ti.get(key) or "")
        if tool in ("Glob", "Grep") and (ARTIFACTS in value or ".claude/factory/run" in value):
            if not (tool == "Grep" and key == "pattern"):
                raise Deny(msg)
    target = ti.get("file_path") or ti.get("path")
    if tool in ("Grep", "Glob") and not target:
        target = cwd
    if not target:
        return
    path = _resolve(target, cwd)
    rel = _rel(path, root)
    if rel is None:
        return
    inner = rel
    wt = _worktree_of(path, root)
    if wt is not None:
        inner = _rel(path, wt) or ""
    if _has_artifacts(inner):
        raise Deny(msg)
    if util.is_under(path, util.run_dir(root)) and tool in ("Grep", "Glob"):
        raise Deny("Listing or searching .claude/factory/run/ is not allowed; read only the files you were given.")


# ---- Bash -----------------------------------------------------------------------------

GIT_MUTATION = re.compile(
    r"\bgit\b(?:\s+-[cC]\s+\S+|\s+--\S+)*\s+(commit|merge|rebase|cherry-pick|revert|reset|am|apply|restore|"
    r"checkout|switch|stash|rm|mv|clean|tag|update-ref|filter-branch|worktree\s+(?:add|remove|move|prune)|"
    r"branch\s+(?:-\w*[dDmMfC]\w*|--delete|--move|--force))\b")
WRITE_HINT = re.compile(r"(>|\btee\b|\b(?:sed|perl)\b[^|;&]*\s(?:-[a-zA-Z]*i\b|--in-place)|\bpython3?\b|\bruby\b|\bnode\b|\brm\b|\bmv\b|\bcp\b|\btouch\b|"
                        r"\btruncate\b|\bdd\b|\bchmod\b|\bln\b|\binstall\b|\bcat\s*<<)")
HARMLESS_REDIRECT = re.compile(r"(\d?>&\d|[\d&]?>>?\s*/dev/null)")
PROTECTED = re.compile(r"(state\.json|docs/factory/[^\s'\"]*/reports|\.claude/factory/run(?!/_scratch)|\.claude/hooks|"
                       r"\.claude/settings|\.claude/factory/(lib|bin|config\.json|managed\.json|MANIFEST)|"
                       r"\.claude/(agents|skills))")
FILE_CMDS = {"cp", "mv", "rm", "touch", "mkdir", "rmdir", "truncate", "ln", "install", "chmod", "chown", "tee"}
FX = re.compile(r"(^|[\s;&|(])(\./)?\.claude/factory/bin/fx(\s|$)")


HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")


def _strip_heredocs(command):
    """Remove here-document bodies: they are data, not commands (their text must not be parsed as shell)."""
    out, lines, i = [], command.split("\n"), 0
    while i < len(lines):
        line = lines[i]
        tags = [m.group(2) for m in HEREDOC.finditer(line)]
        out.append(HEREDOC.sub("", line))
        i += 1
        for tag in tags:
            while i < len(lines) and lines[i].strip() != tag:
                i += 1
            i += 1  # the terminator line
    return "\n".join(out)


def _simple_commands(command):
    """Split a shell line into simple commands: [[token, ...], ...]. Best effort."""
    command = _strip_heredocs(command)
    try:
        lex = shlex.shlex(command, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        tokens = list(lex)
    except ValueError:
        tokens = command.split()
    cmds, cur = [], []
    for tok in tokens:
        if tok in (";", "&&", "||", "|", "&", "|&", "(", ")", ";;"):
            if cur:
                cmds.append(cur)
            cur = []
        else:
            cur.append(tok)
    if cur:
        cmds.append(cur)
    return cmds


def _write_targets(command, cwd):
    """Paths a shell line obviously writes to (redirections and common file commands). Best effort."""
    targets = []
    here = Path(cwd)
    for cmd in _simple_commands(command):
        words, i = [], 0
        while i < len(cmd):
            tok = cmd[i]
            if tok in (">", ">>", ">|", "&>", "&>>") and i + 1 < len(cmd):
                targets.append(_resolve(cmd[i + 1], here))
                i += 2
                continue
            words.append(tok)
            i += 1
        while words and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[0]):
            words = words[1:]
        if not words:
            continue
        name = os.path.basename(words[0])
        args = [w for w in words[1:] if not w.startswith("-")]
        if name == "cd" and args:
            here = _resolve(args[0], here)
        elif name in ("bash", "sh", "zsh") and "-c" in words:
            inner = words[words.index("-c") + 1] if words.index("-c") + 1 < len(words) else ""
            targets += _write_targets(inner, here)
        elif name in FILE_CMDS:
            targets += [_resolve(a, here) for a in args]
        elif name in ("sed", "perl") and any(re.match(r"^-\w*i|^--in-place", w) for w in words[1:]):
            targets += [_resolve(a, here) for a in args if _resolve(a, here).exists()]
        elif name == "find" and any(w in ("-delete", "-exec", "-execdir") for w in words):
            targets += [_resolve(a, here) for a in args[:1]]
        elif name == "dd":
            targets += [_resolve(w[3:], here) for w in words if w.startswith("of=")]
    return targets


def guard_bash(p, root):
    command = (p.get("tool_input") or {}).get("command") or ""
    agent = p.get("agent_type")
    cwd = p.get("cwd") or str(root)
    st = state.load_or_none(root)

    if agent in GOLDFISH:
        raise Deny("The goldfish role has no shell access.")
    if re.search(r"\bgh\s+pr\s+merge\b", command):
        raise Deny("Pull requests are merged only with `.claude/factory/bin/fx pr merge`, which checks the "
                   "verification report, the branch history and CI first.")
    if re.search(r"\bgh\s+api\b", command) and re.search(r"(merge|git/refs|/pulls/|branches/.*/protection)", command) \
            and re.search(r"(-X\s*(PUT|POST|PATCH|DELETE)|--method|-f\s|-F\s|--field|--raw-field|--input)", command):
        raise Deny("Changing pull requests or refs through the GitHub API bypasses the factory process.")
    if re.search(r"\bgit\b[^;&|]*\bpush\b", command):
        raise Deny("Pushing goes only through `.claude/factory/bin/fx push` / `fx pr open`.")
    if re.search(r"\bgh\s+repo\s+(create|delete|rename|edit|archive)\b", command):
        raise Deny("Repositories are created with `.claude/factory/bin/fx repo create` after the user answered "
                   "the card about name, visibility and owner.")
    head = _strip_heredocs(command)  # here-document bodies are data: judge only the commands themselves
    if PROTECTED.search(head) and WRITE_HINT.search(HARMLESS_REDIRECT.sub("", head) + (" <<" if head != command else "")) \
            and not FX.search(head):
        raise Deny("This command touches files owned by the factory (state, reports, hooks, settings, agents). "
                   "They change only through fx or `factory update`.")
    if agent in NO_ARTIFACTS and ARTIFACTS in command:
        raise Deny("This role works without factory artifacts (docs/factory/).")

    own = _worktree_of(cwd, root) if agent == "factory-implementer" else None
    if agent == "factory-implementer":
        if own is None:
            raise Deny("The implementer must work inside its task worktree.")
        if re.search(r"\bgit\b[^;&|]*\b(worktree|update-ref|filter-branch)\b", command) or \
                re.search(r"\bgit\b[^;&|]*\bbranch\s+-\w*[dDmM]", command):
            raise Deny("Task agents do not manage worktrees or branches.")
        if re.search(r"\bgit\s+-C\s", command):
            raise Deny("Run git in your own worktree, without -C.")
    elif GIT_MUTATION.search(command) and not FX.search(command):
        raise Deny("Outside task worktrees git history is changed only by fx (.claude/factory/bin/fx): "
                   "commit-docs, task merge, docs commit, run start/switch, pr merge.")

    for target in _write_targets(command, cwd):
        rel = _rel(target, root)
        if rel is None:
            continue
        if util.is_under(target, _scratch(root)):
            continue
        if agent == "factory-implementer":
            inner = _rel(target, own)
            if inner is None:
                raise Deny(f"Write only inside your own worktree ({own}), not to {target}.")
            if inner.startswith(".claude/") or _has_artifacts(inner):
                raise Deny("A task must not change .claude/ or docs/factory/.")
            continue
        if agent is None and _main_may_write(target, root, st):
            continue
        if agent == "factory-docs" and rel.endswith(".md"):
            continue
        raise Deny(f"This command would change {rel}. Every change to project files goes through an approved "
                   "factory task (/factory-feature or /factory-change).")


# ---- Agent ----------------------------------------------------------------------------

def _lines(prompt, keys):
    """Parse 'KEY: value' lines; the prompt must contain exactly these keys, in order, and nothing else."""
    rows = [l for l in (prompt or "").strip().splitlines()]
    if len(rows) != len(keys):
        return None
    out = {}
    for row, key in zip(rows, keys):
        m = re.fullmatch(rf"{key}: (\S(?:.*\S)?)", row)
        if not m:
            return None
        out[key] = m.group(1)
    return out


def guard_agent(p, root):
    ti = p.get("tool_input") or {}
    kind = ti.get("subagent_type") or ""
    if not kind.startswith("factory-"):
        return
    if p.get("agent_type"):
        raise Deny("Factory agents are spawned only by the main session.")
    if kind == "factory-scout":
        return
    prompt = ti.get("prompt") or ""
    st = state.load_or_none(root)
    if st is None:
        raise Deny("No active factory run on this branch.")
    slug = st["slug"]
    rules = ("The prompt of this agent is fixed so that no context can leak into it. Use the exact prompt "
             "printed by fx, with nothing added.")

    if kind == "factory-goldfish-task":
        f = _lines(prompt, ["TASK_FILE"])
        pending = (st["goldfish"].get("pending") or {}).get("tasks", {})
        match = next((i for i in pending.values() if f and f["TASK_FILE"] == str(Path(i["dir"]) / "task.md")), None)
        if not match:
            raise Deny(rules + " (fx goldfish export)")
        if util.sha256_file(f["TASK_FILE"]) != match["hash"]:
            raise Deny("The exported task file was modified: run fx goldfish export again.")
    elif kind == "factory-goldfish-set":
        f = _lines(prompt, ["TASKS_DIR"])
        pending = (st["goldfish"].get("pending") or {}).get("set")
        if not (f and pending and f["TASKS_DIR"] == pending["dir"]):
            raise Deny(rules + " (fx goldfish export)")
    elif kind == "factory-implementer":
        f = _lines(prompt, ["TASK_FILE"])
        entry = next((e for e in st["tasks"].values()
                      if f and e.get("export") and f["TASK_FILE"] == str(Path(e["export"]) / "task.md")), None)
        if not entry:
            raise Deny(rules + " (fx task start <id>)")
        if entry["status"] != "in_progress" or entry.get("worktree"):
            raise Deny("This task already has an implementer: resume that agent with SendMessage instead of "
                       "spawning a new one.")
        tid = next(t for t, e in st["tasks"].items() if e is entry)
        approved = (st["goldfish"]["tasks"].get(tid) or {})
        if approved.get("verdict") != "CLEAN" or approved.get("hash") != util.sha256_file(f["TASK_FILE"]):
            raise Deny("The task file handed to the implementer is not the goldfish-clean version.")
    elif kind == "factory-reviewer":
        f = _lines(prompt, ["TASK_FILE", "WORKTREE", "BASE", "OUT"])
        ok = f and any(e["status"] == "review" and e.get("review_out") == f["OUT"] and e.get("worktree") == f["WORKTREE"]
                       and e.get("base_sha") == f["BASE"] and f["TASK_FILE"] == str(Path(e["export"]) / "task.md")
                       for e in st["tasks"].values())
        if not ok:
            raise Deny(rules + " (fx task verify <id>)")
    elif kind == "factory-acceptor":
        f = _lines(prompt, ["SPEC_FILE", "BASE", "OUT"])
        v = st["verdicts"].get("accept") or {}
        if not (f and st["phase"] == "accept" and v.get("out") == f["OUT"]
                and util.is_under(f["SPEC_FILE"], util.run_dir(root, slug))):
            raise Deny(rules + " (fx accept export)")
    elif kind == "factory-docs":
        mode = (re.match(r"MODE: (\w[\w-]*)", prompt.strip()) or [None, None])[1]
        shapes = {"aggregate": [["MODE", "DIRS_FILE"]], "audit": [["MODE", "SCOPE", "OUT"]],
                  "apply": [["MODE", "SCOPE", "REPORT"]],
                  "verify": [["MODE", "DIRS_FILE", "OUT"], ["MODE", "SCOPE", "OUT"]]}
        f = next((x for x in (_lines(prompt, keys) for keys in shapes.get(mode, [])) if x), None)
        if not f:
            raise Deny(rules + " (fx docs plan / audit-plan / apply-plan / verify-export)")
        for key in ("DIRS_FILE", "OUT", "REPORT"):
            if key in f and not util.is_under(f[key], util.run_dir(root, slug) / "docs"):
                raise Deny(rules)
        need = {"aggregate": ("aggregate",), "audit": ("audit",), "apply": ("apply",), "verify": ("accept",)}[mode]
        if st["phase"] not in need:
            raise Deny(f"MODE {mode} is not allowed in phase '{st['phase']}'.")
        if mode in ("audit", "apply") and st["kind"] != "docs":
            raise Deny("Audits run only in a documentation run (/factory-setup, /factory-docs-audit).")
        if mode == "apply" and not state.gate_valid(root, st, "docs-report"):
            raise Deny("The user has not approved the audit report.")
        if mode == "verify" and (st["verdicts"].get("docs") or {}).get("out") != f["OUT"]:
            raise Deny(rules + " (fx docs verify-export)")
    else:
        raise Deny(f"Unknown factory agent '{kind}'.")


# ---- SendMessage ----------------------------------------------------------------------

def _agents_file(root):
    return util.run_dir(root) / "agents.jsonl"


def record_agent(p, root):
    if not p.get("agent_id") or not p.get("agent_type"):
        return
    f = _agents_file(root)
    f.parent.mkdir(parents=True, exist_ok=True)
    with open(f, "a") as fh:
        fh.write(f"{p['agent_id']}\t{p['agent_type']}\n")


def _agent_type(root, agent_id):
    f = _agents_file(root)
    if not f.exists():
        return None
    for line in f.read_text().splitlines():
        aid, _, kind = line.partition("\t")
        if aid == agent_id:
            return kind
    return None


def guard_send(p, root):
    ti = p.get("tool_input") or {}
    kind = _agent_type(root, (ti.get("to") or "").split(" ")[0])
    if kind in FRESH_ONLY:
        raise Deny(f"A {kind} agent is never resumed: every check is done by a fresh agent with no memory of "
                   "earlier rounds. Spawn a new one with the prompt printed by fx.")
    if kind == "factory-implementer":
        st = state.load_or_none(root)
        m = re.fullmatch(r"(FEEDBACK_FILE|TASK_FILE): (\S+)", (ti.get("message") or "").strip())
        ok = m and st and any(e.get("export") and util.is_under(m.group(2), e["export"]) and Path(m.group(2)).exists()
                              for e in st["tasks"].values())
        if not ok:
            raise Deny("An implementer is resumed only with the exact message printed by fx "
                       "(FEEDBACK_FILE: … or TASK_FILE: …), so that it works from the task file alone.")


# ---- results of context-free agents (SubagentStop) ------------------------------------------

RESULT = "result.md"


def _transcript(path):
    rows = []
    try:
        with open(path) as fh:
            for line in fh:
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    pass
    except OSError:
        pass
    return rows


def _first_prompt(rows):
    for row in rows:
        content = (row.get("message") or {}).get("content")
        if row.get("type") == "user" and isinstance(content, str):
            return content
    return ""


def _final_message(rows, fallback):
    """The agent's final report: its last SubagentHandback message, else the last assistant message."""
    for row in reversed(rows):
        content = (row.get("message") or {}).get("content")
        if isinstance(content, list):
            for part in reversed(content):
                if part.get("type") == "tool_use" and part.get("name") == "SubagentHandback":
                    msg = (part.get("input") or {}).get("message")
                    if msg:
                        return msg
    return fallback or ""


def result_destination(kind, prompt):
    """Where the result of a factory agent belongs, derived only from its fixed prompt."""
    fields = dict(re.findall(r"^([A-Z_]+): (\S(?:.*\S)?)$", prompt.strip(), re.M))
    if kind in ("factory-goldfish-task", "factory-implementer") and "TASK_FILE" in fields:
        return Path(fields["TASK_FILE"]).parent / RESULT
    if kind == "factory-goldfish-set" and "TASKS_DIR" in fields:
        return Path(fields["TASKS_DIR"]) / RESULT
    if kind in ("factory-reviewer", "factory-acceptor", "factory-docs") and "OUT" in fields:
        return Path(fields["OUT"])
    return None


def capture_result(p, root):
    """Record a factory agent's final message as its result file. Agents never write these files themselves."""
    kind = p.get("agent_type") or ""
    if not kind.startswith("factory-") or kind == "factory-scout":
        return
    rows = _transcript(p.get("agent_transcript_path") or "")
    dest = result_destination(kind, _first_prompt(rows))
    if dest is None or not util.is_under(dest, util.run_dir(root)) or not dest.parent.is_dir():
        return
    text = _final_message(rows, p.get("last_assistant_message"))
    if not text.strip():
        return
    dest.write_text(text if text.endswith("\n") else text + "\n")
    if kind == "factory-implementer":
        cwd = p.get("cwd") or ""
        wt = _worktree_of(cwd, root)
        if wt is not None:
            util.write_json(dest.parent / "agent.json", {
                "agent_id": p.get("agent_id"), "worktree": str(wt), "branch": util.current_branch(wt)})


# ---- AskUserQuestion (gates) ------------------------------------------------------------

def _gate_questions(ti):
    found = []
    for q in ti.get("questions") or []:
        m = GATE.search(q.get("question") or "")
        if m:
            found.append((q, m.group(1), m.group(2)))
    return found


def _approve_label(gate):
    return "Kontynuuj" if gate == "goldfish-extend" or gate.startswith("retry-") else "Zatwierdzam"


def guard_ask(p, root):
    ti = p.get("tool_input") or {}
    gates = _gate_questions(ti)
    if not gates:
        return
    if ti.get("answers"):
        raise Deny("A gate question must be answered by the user, not pre-filled.")
    if len(gates) > 1:
        raise Deny("Ask one gate question per card.")
    q, gate, slug = gates[0]
    st = state.load_or_none(root)
    pending = (st or {}).get("pending_gate")
    if not st or st["slug"] != slug or not pending or pending["gate"] != gate:
        raise Deny(f"Gate '{gate}' is not open for this run: run `.claude/factory/bin/fx gate open {gate}` first.")
    if pending["hash"] != "-" and state.gate_subject_hash(root, st, gate) != pending["hash"]:
        raise Deny("The document changed after the gate was opened: open the gate again.")
    labels = [o.get("label") for o in q.get("options") or []]
    if q.get("multiSelect") or labels.count(_approve_label(gate)) != 1:
        raise Deny(f"The gate question must be single-select with exactly one option labelled '{_approve_label(gate)}'.")


def record_ask(p, root):
    ti = p.get("tool_input") or {}
    answers = (p.get("tool_response") or {}).get("answers") or ti.get("answers") or {}
    notes = []
    for q, gate, slug in _gate_questions(ti):
        answer = answers.get(q.get("question"))
        approved = isinstance(answer, str) and answer.strip() == _approve_label(gate)
        notes.append(ops.gate_record(root, slug, gate, approved))
    return "\n".join(notes) if notes else None


# ---- dispatch -------------------------------------------------------------------------

PRE = {"Edit": guard_edit, "Write": guard_edit, "NotebookEdit": guard_edit, "Read": guard_read,
       "Grep": guard_read, "Glob": guard_read, "Bash": guard_bash, "Agent": guard_agent,
       "SendMessage": guard_send, "AskUserQuestion": guard_ask}
FAIL_OPEN = {"Read", "Grep", "Glob"}


def dispatch(event, payload, root=None):
    """Returns (decision, text): decision is 'allow' or 'deny'; text is the reason or extra context."""
    try:
        root = Path(root) if root else util.project_root(os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd"))
    except util.FxError:
        return "allow", None  # not a git repository: not a factory project
    if not util.factory_dir(root).is_dir():
        return "allow", None
    try:
        if event == "pre":
            fn = PRE.get(payload.get("tool_name"))
            if fn:
                fn(payload, root)
        elif event == "post":
            if payload.get("tool_name") == "AskUserQuestion":
                return "allow", record_ask(payload, root)
        elif event == "subagent-start":
            record_agent(payload, root)
        elif event == "subagent-stop":
            capture_result(payload, root)
    except (Deny, util.FxError) as e:
        return "deny", str(e)
    return "allow", None
