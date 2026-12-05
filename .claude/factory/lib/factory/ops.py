"""Operations behind the `fx` commands. Every function enforces its own preconditions."""
import json
import re
import shutil
from contextlib import contextmanager
from pathlib import Path

from . import docs, settings, state, util
from .util import FxError, git

GATE_MARK = "[FACTORY-GATE:{gate}:{slug}]"
APPROVE_LABELS = ("Zatwierdzam", "Kontynuuj")


# ---- small helpers ------------------------------------------------------------------

def _tail(text, limit=4000):
    return text if len(text) <= limit else "…" + text[-limit:]


RESULT = "result.md"


def _first_line(path, key):
    """Value of the first line that looks like 'KEY: VALUE' (the first word of the value)."""
    for line in Path(path).read_text(errors="replace").splitlines():
        m = re.match(rf"^\W*{key}:\s*([A-Z]+)\b", line.strip())
        if m:
            return m.group(1)
    return None


def _field(path, key):
    for line in Path(path).read_text(errors="replace").splitlines():
        m = re.match(rf"^{key}:\s*(\S.*?)\s*$", line.strip())
        if m:
            return m.group(1)
    return None


def _patterns(root):
    cfg = util.load_config(root, required=False) or {}
    return tuple((cfg.get("docs") or {}).get("exclude", []))


def _dirty(root, ignore_prefixes=(), untracked=False):
    """Changed tracked files (and, on request, untracked ones). Untracked files cannot enter history through
    fx, and every verification runs on a clean checkout of a commit, so by default they are not 'dirt'."""
    mode = "--untracked-files=all" if untracked else "--untracked-files=no"
    out = util.sh(["git", "status", "--porcelain", "-z", mode, "--no-renames"], root).stdout
    paths = []
    for entry in (e for e in out.split("\0") if e):
        p = entry[3:]
        if not any(p == pre or p.startswith(pre.rstrip("/") + "/") for pre in ignore_prefixes):
            paths.append(p)
    return paths


def _on_run_branch(root, st):
    if util.current_branch(root) != st["branch"]:
        raise FxError(f"the main checkout must be on {st['branch']} (now: {util.current_branch(root) or 'detached'})")


def _code_unchanged_since(root, sha):
    """True if nothing outside docs/factory changed between sha and HEAD."""
    return util.git_ok(root, "diff", "--quiet", sha, "HEAD", "--", ".", ":(exclude)docs/factory")


def run_checks(cfg, cwd, names=("setup", "lint", "build", "test")):
    results = []
    for name in names:
        cmd = (cfg.get("commands") or {}).get(name)
        if not cmd:
            continue
        proc = util.sh(cmd, cwd, check=False, shell=True, timeout=cfg.get("command_timeout", 1800))
        results.append({"name": name, "cmd": cmd, "rc": proc.returncode,
                        "output": _tail(proc.stdout + proc.stderr)})
        if proc.returncode != 0 and name == "setup":
            break
    return results


def _untracked(cwd):
    out = util.sh(["git", "ls-files", "-z", "--others", "--exclude-standard"], cwd, check=False).stdout
    return {p for p in out.split("\0") if p}


def run_checks_tidy(cfg, cwd, names=("setup", "lint", "build", "test")):
    """run_checks in a working checkout, removing the untracked files the commands leave behind."""
    before = _untracked(cwd)
    try:
        return run_checks(cfg, cwd, names)
    finally:
        for rel in sorted(_untracked(cwd) - before, reverse=True):
            target = Path(cwd) / rel
            target.unlink(missing_ok=True)
            parent = target.parent
            while parent != Path(cwd) and parent.is_dir() and not any(parent.iterdir()):
                parent.rmdir()
                parent = parent.parent


@contextmanager
def clean_checkout(root, slug, ref):
    """A throwaway worktree holding exactly the committed state of `ref`."""
    tmp = util.run_dir(root, slug) / f"check-{state.token()}"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    git(root, "worktree", "add", "-q", "--detach", str(tmp), ref)
    try:
        yield tmp
    finally:
        util.sh(["git", "worktree", "remove", "--force", str(tmp)], root, check=False)


def checks_ok(results):
    return all(r["rc"] == 0 for r in results)


def factory_paths_allowed(st):
    """Only installation-type runs may change factory-managed files (.claude/, CI workflow, ignore files)."""
    return st["kind"] in ("docs", "maint", "new")


def commit_docs(root, st, message):
    """Commit factory artifacts of this run plus factory-managed files. Nothing else may be staged."""
    _on_run_branch(root, st)
    extra = util.FACTORY_PATHS if factory_paths_allowed(st) else ()
    paths = [f"docs/factory/{st['slug']}"] + [p for p in extra if (Path(root) / p).exists()]
    git(root, "add", "-A", "--", *paths)
    staged = [p for p in git(root, "diff", "--cached", "--name-only").splitlines() if p]
    bad = [p for p in staged if not (p.startswith("docs/factory/") or any(
        p == f or p.startswith(f + "/") for f in extra))]
    if bad:
        raise FxError("refusing to commit: files outside factory artifacts are staged:\n  " + "\n  ".join(bad))
    if not staged:
        return False
    git(root, "commit", "-q", "-m", f"docs(factory): {message}", "-m", f"Factory-Run: {st['slug']}")
    return True


# ---- setup --------------------------------------------------------------------------

def setup_detect(root):
    root = Path(root)
    found = {"hints": [], "existing_ci": sorted(p.name for p in (root / ".github/workflows").glob("*.y*ml"))
             if (root / ".github/workflows").is_dir() else []}

    def hint(stack, **cmds):
        found["hints"].append({"stack": stack, **cmds})

    if (root / "package.json").exists():
        scripts = (json.loads((root / "package.json").read_text() or "{}").get("scripts") or {})
        pm = "pnpm" if (root / "pnpm-lock.yaml").exists() else "yarn" if (root / "yarn.lock").exists() else "npm"
        hint(f"node ({pm})", setup=f"{pm} install" if pm != "npm" else "npm ci",
             test=f"{pm} test" if "test" in scripts else None,
             lint=f"{pm} run lint" if "lint" in scripts else None,
             build=f"{pm} run build" if "build" in scripts else None, scripts=sorted(scripts))
    if any(root.glob("*.sln")) or any(root.glob("**/*.csproj")) or any(root.glob("**/*.fsproj")):
        hint("dotnet", setup="dotnet restore", test="dotnet test", build="dotnet build --no-restore",
             lint="dotnet format --verify-no-changes")
    if (root / "Cargo.toml").exists():
        hint("rust", test="cargo test", build="cargo build", lint="cargo clippy -- -D warnings")
    if (root / "go.mod").exists():
        hint("go", test="go test ./...", build="go build ./...", lint="go vet ./...")
    if (root / "pyproject.toml").exists() or (root / "setup.py").exists() or (root / "requirements.txt").exists():
        hint("python", test="pytest or python -m unittest (check the project)", lint="ruff check . (if used)")
    if (root / "Makefile").exists():
        targets = sorted(set(re.findall(r"^([A-Za-z0-9_.-]+):", (root / "Makefile").read_text(errors="replace"), re.M)))
        hint("make", targets=targets)
    found["default_branch_guess"] = util.default_branch(root)
    found["remote"] = util.sh(["git", "remote", "get-url", "origin"], root, check=False).stdout.strip() or None
    found["configured"] = util.config_path(root).exists()
    return found


def setup_apply(root, test, lint, build, setup, merge_method, max_parallel, default_branch,
                docs_exclude, ci_file, ci_required=True):
    if merge_method not in ("squash", "merge", "rebase"):
        raise FxError("merge method must be squash, merge or rebase")
    if not test:
        raise FxError("a test command is required (TDD is mandatory in the factory)")
    cfg = {"version": 1, "default_branch": default_branch,
           "commands": {"setup": setup or None, "test": test, "lint": lint or None, "build": build or None},
           "merge_method": merge_method, "max_parallel": int(max_parallel),
           "docs": {"exclude": list(docs_exclude or [])}, "ci": {"required": bool(ci_required)}}
    util.write_json(util.config_path(root), cfg)
    settings.apply(root, [c for c in cfg["commands"].values() if c])
    settings.ensure_ignores(root)
    if ci_file:
        dest = Path(root) / ".github/workflows/factory-ci.yml"
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ci_file, dest)
    return cfg


# ---- runs ---------------------------------------------------------------------------

def _project_files(root):
    """Tracked or untracked files that are not part of the factory installation."""
    tracked = util.tracked_files(root) if util.has_commits(root) else []
    untracked = util.sh(["git", "ls-files", "-z", "--others", "--exclude-standard"], root).stdout.split("\0")
    out = []
    for p in tracked + [u for u in untracked if u]:
        if p.startswith("docs/factory/") or any(p == f or p.startswith(f + "/") for f in util.FACTORY_PATHS):
            continue
        out.append(p)
    return sorted(set(out))


def run_start(root, kind, slug, title=""):
    if kind not in util.KINDS + ("maint",):
        raise FxError(f"unknown run kind '{kind}'")
    if not state.SLUG.match(slug):
        raise FxError("slug must be lowercase letters, digits and dashes (2-61 chars)")
    branch = util.BRANCH_PREFIX + slug
    if util.git_ok(root, "rev-parse", "--verify", "--quiet", "refs/heads/" + branch):
        raise FxError(f"branch {branch} already exists (use /factory-resume)")
    if util.docs_dir(root, slug).exists():
        raise FxError(f"docs/factory/{slug} already exists: pick another slug")
    base_branch = util.default_branch(root)

    if kind == "new":
        files = _project_files(root)
        if files:
            raise FxError("/factory-new is only for empty projects; this repository already has files "
                          f"({', '.join(files[:5])}…). Use /factory-setup and /factory-feature instead.")
        if not util.has_commits(root):
            git(root, "symbolic-ref", "HEAD", "refs/heads/" + base_branch)
            settings.ensure_ignores(root)
            git(root, "add", "-A", "--", *[p for p in util.FACTORY_PATHS if (Path(root) / p).exists()])
            git(root, "commit", "-q", "-m", "chore: install software factory")
    else:
        util.load_config(root)  # must be configured
        if not util.has_commits(root):
            raise FxError("the repository has no commits yet")
    if util.current_branch(root) != base_branch:
        raise FxError(f"start a run from the default branch ({base_branch}); now on {util.current_branch(root)}")
    allowed_dirty = util.FACTORY_PATHS if kind in ("docs", "maint", "new") else ()
    dirty = _dirty(root, allowed_dirty)
    if dirty:
        raise FxError("the working tree is not clean:\n  " + "\n  ".join(dirty[:20]))
    if util.git_ok(root, "remote", "get-url", "origin") and kind != "new":
        util.sh(["git", "fetch", "-q", "origin", base_branch], root, check=False)
        if util.git_ok(root, "rev-parse", "--verify", "--quiet", f"origin/{base_branch}"):
            if not util.git_ok(root, "merge-base", "--is-ancestor", f"origin/{base_branch}", "HEAD"):
                if _dirty(root):
                    raise FxError(f"{base_branch} is behind origin/{base_branch}: pull first")
                git(root, "merge", "-q", "--ff-only", f"origin/{base_branch}")
    if kind in ("feature", "change"):
        problems, _ = docs.check(root, _patterns(root))
        if problems:
            raise FxError("the README tree of this project is incomplete, so features are blocked until the "
                          "documentation audit is merged (run /factory-setup or /factory-docs-audit). "
                          f"First problems:\n  " + "\n  ".join(problems[:10]))
    base_sha = util.head_sha(root)
    st = state.new(slug, kind, base_branch, base_sha, title)
    state.log(st, "run-start", kind=kind)
    git(root, "switch", "-q", "-c", branch)
    util.docs_dir(root, slug).mkdir(parents=True, exist_ok=True)
    state.save(root, st)
    commit_docs(root, st, f"start {kind} run {slug}")
    return st


def run_switch(root, target):
    st = state.load_or_none(root)
    if st:
        commit_docs(root, st, "save progress")
    dirty = _dirty(root)
    if dirty:
        raise FxError("cannot switch with uncommitted changes:\n  " + "\n  ".join(dirty[:20]))
    branch = util.default_branch(root) if target == "default" else util.BRANCH_PREFIX + target
    git(root, "switch", "-q", branch)
    return branch


# ---- gates --------------------------------------------------------------------------

def goldfish_clean(root, st):
    """(ok, reasons): every task and the task set are goldfish-clean at their current hashes."""
    files = state.task_files(root, st["slug"])
    reasons = []
    for tid, path in files.items():
        g = st["goldfish"]["tasks"].get(tid)
        if not g or g["verdict"] != "CLEAN" or g["hash"] != state.task_hash(path):
            reasons.append(f"{tid}: not goldfish-clean at its current content")
    if len(files) > 1 or st["kind"] != "change":
        s = st["goldfish"].get("set")
        if not s or s["verdict"] != "CLEAN" or s["hash"] != state.tasks_set_hash(root, st["slug"]):
            reasons.append("task set: not goldfish-clean at its current content")
    return (not reasons), reasons


def gate_open(root, gate):
    st = state.load(root)
    slug = st["slug"]
    summary = []
    if gate in ("spec", "tasks", "docs-report"):
        if gate not in state.GATES_BY_KIND.get(st["kind"], []):
            raise FxError(f"a {st['kind']} run has no '{gate}' gate")
        if gate == "spec" and not (util.docs_dir(root, slug) / "interview.md").exists():
            raise FxError("interview.md is missing: the spec must come from the interview")
        if gate == "tasks":
            if "spec" in state.GATES_BY_KIND[st["kind"]] and not state.gate_valid(root, st, "spec"):
                raise FxError("the spec gate is missing or the spec changed after approval: open the spec gate again")
            ok, reasons = goldfish_clean(root, st)
            if not ok:
                raise FxError("tasks are not ready for approval:\n- " + "\n- ".join(reasons))
            for tid, path in state.task_files(root, slug).items():
                t = state.parse_task(path)
                deps = ", ".join(t["depends_on"]) or "-"
                extra = f" | TDD EXEMPT: {t['tdd_exemption']}" if t["tdd"] == "exempt" else ""
                summary.append(f"{tid} {t['title']} | depends on: {deps}{extra}")
        digest = state.gate_subject_hash(root, st, gate)
    elif gate == "goldfish-extend":
        if st["goldfish"].get("failed_rounds", 0) < util.MAX_GOLDFISH_ROUNDS:
            raise FxError("the goldfish round limit has not been reached")
        digest = "-"
    elif gate.startswith("retry-"):
        what = gate[len("retry-"):]
        if what in st["tasks"]:
            if st["tasks"][what]["status"] != "escalated":
                raise FxError(f"task {what} is not escalated")
        elif what not in ("docs", "accept", "ci"):
            raise FxError(f"unknown retry target '{what}'")
        digest = "-"
    else:
        raise FxError(f"unknown gate '{gate}'")
    st["pending_gate"] = {"gate": gate, "hash": digest, "opened": state.now()}
    state.save(root, st)
    return GATE_MARK.format(gate=gate, slug=slug), summary


def gate_record(root, slug, gate, approved):
    """Called by the PostToolUse hook with the user's answer. Returns a message for the transcript."""
    st = state.load(root, slug)
    pending = st.get("pending_gate")
    if not pending or pending["gate"] != gate:
        return f"gate '{gate}' was not opened with fx gate open: answer ignored"
    st["pending_gate"] = None
    if not approved:
        state.log(st, "gate-declined", gate=gate)
        state.save(root, st)
        return f"gate '{gate}' NOT approved"
    if gate in ("spec", "tasks", "docs-report"):
        if state.gate_subject_hash(root, st, gate) != pending["hash"]:
            state.save(root, st)
            return f"gate '{gate}' NOT recorded: the document changed after the card was prepared"
        st["gates"][gate] = {"hash": pending["hash"], "at": state.now()}
        if gate == "tasks":
            files = state.task_files(root, slug)
            st["gates"][gate]["tasks"] = {tid: state.task_hash(p) for tid, p in files.items()}
            for tid in files:
                state.task_entry(st, tid)
        if gate == "spec":
            if st["phase"] in ("recon", "interview"):  # re-approving an amended spec later must not rewind the run
                st["phase"] = "tasks"
        else:
            st["phase"] = {"tasks": "implement", "docs-report": "apply"}[gate]
    elif gate == "goldfish-extend":
        st["goldfish"]["failed_rounds"] = 0
    elif gate.startswith("retry-"):
        what = gate[len("retry-"):]
        if what in st["tasks"]:
            st["tasks"][what].update(status="blocked", attempts=0)
        else:
            st["verdicts"].setdefault(what, {})["attempts"] = 0
    state.log(st, "gate-approved", gate=gate)
    state.save(root, st)
    return f"gate '{gate}' approved and recorded"


# ---- goldfish -----------------------------------------------------------------------

def goldfish_export(root):
    st = state.load(root)
    slug = st["slug"]
    problems = state.lint_tasks(root, slug)
    if problems:
        raise FxError("fix the task files first:\n- " + "\n- ".join(problems))
    if "spec" in state.GATES_BY_KIND[st["kind"]] and not state.gate_valid(root, st, "spec"):
        raise FxError("the spec gate is missing or stale")
    gf = st["goldfish"]
    if gf.get("failed_rounds", 0) >= util.MAX_GOLDFISH_ROUNDS:
        raise FxError(f"{util.MAX_GOLDFISH_ROUNDS} goldfish rounds ended with findings. Ask the user with a card "
                      "(fx gate open goldfish-extend) before another round.")
    files = state.task_files(root, slug)
    todo = [tid for tid, p in files.items()
            if not (gf["tasks"].get(tid, {}).get("verdict") == "CLEAN"
                    and gf["tasks"][tid]["hash"] == state.task_hash(p))]
    rnd = gf["round"] + 1
    base = util.run_dir(root, slug) / "goldfish" / f"r{rnd}"
    pending = {"round": rnd, "tasks": {}, "set": None}
    prompts = []
    if todo:
        for tid in todo:
            d = base / f"{tid}-{state.token()}"
            d.mkdir(parents=True)
            shutil.copyfile(files[tid], d / "task.md")
            pending["tasks"][tid] = {"dir": str(d), "hash": state.task_hash(files[tid])}
            prompts.append(("factory-goldfish-task", f"TASK_FILE: {d / 'task.md'}"))
    else:
        set_hash = state.tasks_set_hash(root, slug)
        needs_set = len(files) > 1 or st["kind"] != "change"
        if needs_set and not (gf.get("set") and gf["set"]["verdict"] == "CLEAN" and gf["set"]["hash"] == set_hash):
            d = base / f"set-{state.token()}"
            d.mkdir(parents=True)
            for tid, p in files.items():
                shutil.copyfile(p, d / p.name)
            # the agent cannot list this directory, so it gets an index of the task files
            (d / "index.txt").write_text("\n".join(p.name for p in files.values()) + "\n")
            pending["set"] = {"dir": str(d), "hash": set_hash}
            prompts.append(("factory-goldfish-set", f"TASKS_DIR: {d}"))
    if not prompts:
        return []
    gf["round"] = rnd
    gf["pending"] = pending
    if st["phase"] in ("tasks", "recon", "interview"):
        st["phase"] = "goldfish"
    state.save(root, st)
    return prompts


def goldfish_collect(root):
    st = state.load(root)
    slug = st["slug"]
    gf = st["goldfish"]
    pending = gf.get("pending")
    if not pending:
        raise FxError("nothing to collect: run fx goldfish export first")
    out_dir = util.docs_dir(root, slug) / "reports" / "goldfish" / f"r{pending['round']}"
    out_dir.mkdir(parents=True, exist_ok=True)
    files = state.task_files(root, slug)
    results, findings = [], False

    def read(d, name):
        report = Path(d) / RESULT
        if not report.exists():
            raise FxError(f"no result recorded for the goldfish agent of {name} (it is saved automatically when "
                          "the agent finishes). If the agent has finished, spawn it again: fx goldfish export")
        verdict = _first_line(report, "VERDICT")
        if verdict not in ("CLEAN", "FINDINGS"):
            raise FxError(f"the goldfish agent of {name} did not start its final message with 'VERDICT: CLEAN' or "
                          "'VERDICT: FINDINGS': spawn it again (fx goldfish export)")
        shutil.copyfile(report, out_dir / f"{name}.md")
        return verdict

    for tid, info in pending["tasks"].items():
        verdict = read(info["dir"], tid)
        stale = tid not in files or state.task_hash(files[tid]) != info["hash"]
        gf["tasks"][tid] = {"hash": info["hash"], "verdict": "STALE" if stale else verdict, "round": pending["round"]}
        findings |= verdict != "CLEAN" or stale
        results.append((tid, gf["tasks"][tid]["verdict"], str(out_dir / f"{tid}.md")))
    if pending["set"]:
        verdict = read(pending["set"]["dir"], "set")
        stale = state.tasks_set_hash(root, slug) != pending["set"]["hash"]
        gf["set"] = {"hash": pending["set"]["hash"], "verdict": "STALE" if stale else verdict, "round": pending["round"]}
        findings |= verdict != "CLEAN" or stale
        results.append(("set", gf["set"]["verdict"], str(out_dir / "set.md")))
    gf["pending"] = None
    if findings:
        gf["failed_rounds"] = gf.get("failed_rounds", 0) + 1
    state.log(st, "goldfish", round=pending["round"], results=[r[:2] for r in results])
    state.save(root, st)
    return results, goldfish_clean(root, st)[0], gf.get("failed_rounds", 0)


# ---- tasks --------------------------------------------------------------------------

ACTIVE = ("in_progress", "verify", "review", "ready")


def _task_guard(root, st, tid):
    if not st["gates"].get("tasks"):
        raise FxError("the task list has not been approved by the user (tasks gate)")
    files = state.task_files(root, st["slug"])
    if tid not in files:
        raise FxError(f"unknown task {tid}")
    if tid not in st["gates"]["tasks"].get("tasks", {}):
        raise FxError(f"{tid} was added after the user approved the task list: goldfish it and open the tasks gate again")
    ok, reasons = goldfish_clean(root, st)
    if not ok:
        raise FxError("task files changed since their last clean goldfish check: run fx goldfish export / collect\n- "
                      + "\n- ".join(reasons))
    return files[tid]


def ready_tasks(root, st):
    cfg = util.load_config(root)
    files = state.task_files(root, st["slug"])
    active = sum(1 for t in st["tasks"].values() if t["status"] in ACTIVE)
    slots = max(0, int(cfg.get("max_parallel", 1)) - active)
    ready = []
    for tid, path in files.items():
        entry = state.task_entry(st, tid)
        if entry["status"] != "pending":
            continue
        deps = state.parse_task(path)["depends_on"]
        if all(st["tasks"].get(d, {}).get("status") == "merged" for d in deps):
            ready.append(tid)
    return ready, slots


def task_start(root, tid):
    st = state.load(root)
    _on_run_branch(root, st)
    path = _task_guard(root, st, tid)
    ready, slots = ready_tasks(root, st)
    if tid not in ready:
        raise FxError(f"{tid} is not ready (status {st['tasks'][tid]['status']} or unmerged dependencies)")
    if slots < 1:
        raise FxError("no free slot: max_parallel tasks are already running")
    d = util.run_dir(root, st["slug"]) / "impl" / f"{tid}-{state.token()}"
    d.mkdir(parents=True)
    shutil.copyfile(path, d / "task.md")
    entry = st["tasks"][tid]
    entry.update(status="in_progress", export=str(d), base_sha=None, branch=None, worktree=None)
    st["phase"] = "implement"
    state.save(root, st)
    commit_docs(root, st, f"start task {tid}")  # the worktree is created from HEAD: keep it clean and current
    return f"TASK_FILE: {d / 'task.md'}"


def _worktrees(root):
    out, cur = {}, {}
    for line in git(root, "worktree", "list", "--porcelain").splitlines() + [""]:
        if not line:
            if cur.get("worktree"):
                out[cur["worktree"]] = cur.get("branch", "").replace("refs/heads/", "")
            cur = {}
        else:
            key, _, value = line.partition(" ")
            cur[key] = value
    return out


def _escalate_or_feedback(root, st, tid, title, body):
    """Count a failed attempt; return the message to send to the implementer or an escalation notice."""
    entry = st["tasks"][tid]
    entry["attempts"] += 1
    n = entry["attempts"]
    rep = util.docs_dir(root, st["slug"]) / "reports" / "tasks" / tid
    rep.mkdir(parents=True, exist_ok=True)
    (rep / f"failure-{n}.md").write_text(f"# {tid}: {title} (attempt {n})\n\n{body}\n")
    state.log(st, "task-failed", task=tid, attempt=n, why=title)
    if n >= util.MAX_ATTEMPTS:
        entry["status"] = "escalated"
        state.save(root, st)
        return {"escalated": True, "report": str(rep / f"failure-{n}.md"),
                "next": f"ask the user with a card: fx gate open retry-{tid}"}
    (Path(entry["export"]) / RESULT).unlink(missing_ok=True)
    fb = Path(entry["export"]) / f"feedback-{n}.md"
    fb.write_text(f"# Feedback for {tid}: {title}\n\nAttempt {n} of {util.MAX_ATTEMPTS} did not pass. "
                  f"Fix the problems below in your worktree, commit, and end with a full report again "
                  f"(first line `STATUS: DONE` or `STATUS: BLOCKED`).\n\n{body}\n")
    entry["status"] = "in_progress"
    state.save(root, st)
    return {"escalated": False, "message": f"FEEDBACK_FILE: {fb}"}


def task_collect(root, tid):
    """Read the implementer's report: DONE (with branch/worktree) or BLOCKED (with questions)."""
    st = state.load(root)
    entry = st["tasks"].get(tid)
    if not entry or entry["status"] != "in_progress":
        raise FxError(f"{tid} is not in progress")
    report = Path(entry["export"]) / RESULT
    if not report.exists():
        raise FxError(f"no result recorded yet for the implementer of {tid}: it is saved automatically when the "
                      "agent finishes. Wait for the agent; if it is gone, use fx task restart.")
    status = _first_line(report, "STATUS")
    rep = util.docs_dir(root, st["slug"]) / "reports" / "tasks" / tid
    rep.mkdir(parents=True, exist_ok=True)
    if status == "BLOCKED":
        n = len(list(rep.glob("blocked-*.md"))) + 1
        shutil.copyfile(report, rep / f"blocked-{n}.md")
        report.unlink()
        entry["status"] = "blocked"
        state.log(st, "task-blocked", task=tid)
        state.save(root, st)
        return {"status": "BLOCKED", "report": str(rep / f"blocked-{n}.md")}
    if status != "DONE":
        report.unlink()
        raise FxError(f"the implementer of {tid} did not start its final message with 'STATUS: DONE' or "
                      f"'STATUS: BLOCKED'. Resume it with SendMessage: TASK_FILE: {Path(entry['export']) / 'task.md'}")
    meta = util.read_json(Path(entry["export"]) / "agent.json", {})  # written by the SubagentStop hook
    wt = meta.get("worktree") or _field(report, "WORKTREE")
    trees = _worktrees(root)
    if not wt or wt not in trees or not util.is_under(wt, Path(root) / ".claude" / "worktrees"):
        raise FxError(f"{tid}: the implementer did not run in a task worktree of this repository")
    branch = trees[wt]
    for other, e in st["tasks"].items():
        if other != tid and e.get("worktree") == wt:
            raise FxError(f"that worktree already belongs to {other}")
    shutil.copyfile(report, rep / f"report-{entry['attempts'] + 1}.md")
    report.unlink()
    entry.update(status="verify", branch=branch, worktree=wt)
    state.save(root, st)
    return {"status": "DONE", "branch": branch, "worktree": wt}


def tdd_check(root, cfg, wt, base, slug):
    commits = git(wt, "rev-list", "--reverse", f"{base}..HEAD").split()
    first = commits[0]
    subject = git(wt, "log", "-1", "--format=%s", first)
    if not re.match(r"^test(\([^)]*\))?!?:", subject):
        return False, f"the first commit of the task must contain only the failing tests and be named 'test: …' (found: '{subject}')"
    if len(commits) < 2:
        return False, "there is no implementation commit after the test commit"
    with clean_checkout(root, slug, first) as tmp:
        results = run_checks(cfg, tmp, ("setup", "test"))
    test = next((r for r in results if r["name"] == "test"), None)
    if test is None:
        return False, "the setup command failed at the test commit, so the red state could not be confirmed:\n" + results[-1]["output"]
    if test["rc"] == 0:
        return False, "tests PASS at the test commit: they do not fail before the implementation, so they prove nothing"
    return True, f"tests fail at {first[:8]} as required (rc {test['rc']})"


def task_verify(root, tid):
    st = state.load(root)
    cfg = util.load_config(root)
    entry = st["tasks"].get(tid)
    if not entry or entry["status"] not in ("verify", "review"):
        raise FxError(f"{tid} is not waiting for verification (run fx task collect first)")
    wt = entry["worktree"]
    base = entry["base_sha"] = git(root, "merge-base", st["branch"], util.head_sha(wt))
    task = state.parse_task(state.task_files(root, st["slug"])[tid])
    problems, evidence = [], []
    if _dirty(wt):
        problems.append("tracked files in the worktree have uncommitted changes: commit everything")
    commits = git(wt, "rev-list", f"{base}..HEAD").split()
    if not commits:
        problems.append("no commits on the task branch")
    changed = [p for p in git(wt, "diff", "--name-only", f"{base}...HEAD").splitlines() if p]
    forbidden = [p for p in changed if p.startswith(".claude/") or p.startswith("docs/factory/")]
    if forbidden:
        problems.append("the task changed files it must not touch: " + ", ".join(forbidden))
    results = []
    if not problems:
        if task["tdd"] == "required":
            ok, msg = tdd_check(root, cfg, wt, base, st["slug"])
            evidence.append("TDD: " + msg)
            if not ok:
                problems.append("TDD: " + msg)
        else:
            evidence.append("TDD: exempt (approved by the user at the tasks gate): " + task["tdd_exemption"])
        with clean_checkout(root, st["slug"], util.head_sha(wt)) as clean:  # exactly what was committed
            results = run_checks(cfg, clean)
            doc_problems, _ = docs.check(clean, _patterns(root), docs.changed_dirs(clean, base, _patterns(root)))
        for r in results:
            if r["rc"] != 0:
                problems.append(f"`{r['cmd']}` failed on a clean checkout of your last commit (rc {r['rc']}):\n"
                                f"```\n{r['output']}\n```")
        problems += ["README: " + p for p in doc_problems]
        left = sorted(_untracked(wt))
        if problems and left:
            problems.append("note: these files exist in your worktree but are not committed (a forgotten "
                            "`git add`, or build leftovers that belong in .gitignore): " + ", ".join(left[:20]))
    sha = util.head_sha(wt)
    rep = util.docs_dir(root, st["slug"]) / "reports" / "tasks" / tid
    util.write_json(rep / f"verify-{entry['attempts'] + 1}.json",
                    {"task": tid, "sha": sha, "ok": not problems, "problems": problems, "evidence": evidence,
                     "checks": [{k: r[k] for k in ("name", "cmd", "rc")} for r in results]})
    if problems:
        return _escalate_or_feedback(root, st, tid, "automatic verification failed", "\n\n".join(f"- {p}" for p in problems))
    rdir = util.run_dir(root, st["slug"]) / "review" / f"{tid}-{state.token()}"
    rdir.mkdir(parents=True)
    out = rdir / "review.md"  # unknown to the implementer, so it cannot be pre-written
    entry.update(status="review", verify={"sha": sha, "ok": True}, review_out=str(out))
    state.save(root, st)
    return {"ok": True, "prompt": f"TASK_FILE: {Path(entry['export']) / 'task.md'}\nWORKTREE: {wt}\nBASE: {base}\nOUT: {out}"}


def task_review(root, tid):
    st = state.load(root)
    entry = st["tasks"].get(tid)
    if not entry or entry["status"] != "review":
        raise FxError(f"{tid} is not in review")
    out = Path(entry["review_out"])
    if not out.exists():
        raise FxError(f"no result recorded yet for the reviewer of {tid} (it is saved automatically when the "
                      f"agent finishes). If the agent has finished without one, run fx task verify {tid} again.")
    verdict = _first_line(out, "VERDICT")
    if verdict not in ("PASS", "FAIL"):
        raise FxError(f"the reviewer of {tid} did not start its final message with 'VERDICT: PASS' or "
                      f"'VERDICT: FAIL': run fx task verify {tid} again and spawn a fresh reviewer")
    if util.head_sha(entry["worktree"]) != entry["verify"]["sha"]:
        raise FxError("the task branch moved after verification: verify again")
    rep = util.docs_dir(root, st["slug"]) / "reports" / "tasks" / tid
    shutil.copyfile(out, rep / f"review-{entry['attempts'] + 1}.md")
    if verdict == "FAIL":
        return _escalate_or_feedback(root, st, tid, "review failed", out.read_text())
    entry.update(status="ready", review={"sha": entry["verify"]["sha"], "verdict": "PASS"})
    state.save(root, st)
    return {"ok": True}


def task_merge(root, tid):
    st = state.load(root)
    cfg = util.load_config(root)
    _on_run_branch(root, st)
    entry = st["tasks"].get(tid)
    if not entry or entry["status"] != "ready":
        raise FxError(f"{tid} is not ready to merge (needs green verification and a PASS review)")
    sha = util.head_sha(entry["worktree"])
    if not (entry["verify"]["sha"] == entry["review"]["sha"] == sha):
        raise FxError("the task branch changed after verification/review")
    commit_docs(root, st, f"task {tid} verified")
    if _dirty(root):
        raise FxError("the main checkout has uncommitted changes")
    title = state.parse_task(state.task_files(root, st["slug"])[tid])["title"]
    merged = util.sh(["git", "merge", "--no-ff", "--no-commit", entry["branch"]], root, check=False)
    if merged.returncode != 0:
        util.sh(["git", "merge", "--abort"], root, check=False)
        return _escalate_or_feedback(root, st, tid, "merge conflict with the feature branch",
                                     f"Merging your branch into `{st['branch']}` conflicts. Run "
                                     f"`git merge {st['branch']}` in your worktree, resolve the conflicts, make "
                                     f"everything green again and commit.\n\n```\n{_tail(merged.stdout + merged.stderr)}\n```")
    results = run_checks_tidy(cfg, root)
    if not checks_ok(results):
        util.sh(["git", "merge", "--abort"], root, check=False)
        bad = "\n\n".join(f"`{r['cmd']}` failed (rc {r['rc']}):\n```\n{r['output']}\n```" for r in results if r["rc"])
        return _escalate_or_feedback(root, st, tid, "checks fail after merging with the feature branch",
                                     f"Your branch is green alone but not together with `{st['branch']}`. Run "
                                     f"`git merge {st['branch']}` in your worktree and fix:\n\n{bad}")
    git(root, "commit", "-q", "-m", f"Merge task {tid}: {title}", "-m", f"Factory-Task: {tid}")
    util.sh(["git", "worktree", "remove", "--force", entry["worktree"]], root, check=False)
    util.sh(["git", "branch", "-D", entry["branch"]], root, check=False)
    entry.update(status="merged", merged_sha=util.head_sha(root))
    state.log(st, "task-merged", task=tid)
    gate_tasks = st["gates"]["tasks"]["tasks"]
    if all(st["tasks"].get(t, {}).get("status") == "merged" for t in gate_tasks):
        st["phase"] = "aggregate"
    state.save(root, st)
    commit_docs(root, st, f"task {tid} merged")
    return {"ok": True, "merged": True, "all_merged": st["phase"] == "aggregate"}


def task_resume(root, tid):
    """After a BLOCKED task file was amended and goldfish-checked again."""
    st = state.load(root)
    entry = st["tasks"].get(tid)
    if not entry or entry["status"] != "blocked":
        raise FxError(f"{tid} is not blocked")
    path = _task_guard(root, st, tid)
    n = len(list(Path(entry["export"]).glob("task*.md")))
    dest = Path(entry["export"]) / f"task-v{n + 1}.md"
    shutil.copyfile(path, dest)
    shutil.copyfile(path, Path(entry["export"]) / "task.md")
    (Path(entry["export"]) / RESULT).unlink(missing_ok=True)
    entry["status"] = "in_progress"
    entry["amended"] = True
    state.log(st, "task-resumed", task=tid)
    state.save(root, st)
    return f"TASK_FILE: {dest}"


def task_restart(root, tid):
    """Give up the current implementer of a task (lost agent, hopeless worktree) and start from scratch."""
    st = state.load(root)
    entry = st["tasks"].get(tid)
    if not entry or entry["status"] not in ("in_progress", "blocked", "verify", "review", "ready"):
        raise FxError(f"{tid} has no implementation in progress")
    _task_guard(root, st, tid)
    if entry.get("worktree"):
        util.sh(["git", "worktree", "remove", "--force", entry["worktree"]], root, check=False)
    if entry.get("branch"):
        util.sh(["git", "branch", "-D", entry["branch"]], root, check=False)
    entry.update(status="pending", export=None, branch=None, worktree=None, verify=None, review=None)
    state.log(st, "task-restarted", task=tid)
    state.save(root, st)
    return task_start(root, tid)


def task_amend_check(root, st):
    """Tasks whose content differs from what the user approved at the tasks gate."""
    approved = (st["gates"].get("tasks") or {}).get("tasks", {})
    files = state.task_files(root, st["slug"])
    return sorted(t for t, h in approved.items() if t in files and state.task_hash(files[t]) != h)


# ---- documentation runs ---------------------------------------------------------------

def _docs_export_dir(root, st, name):
    d = util.run_dir(root, st["slug"]) / "docs" / f"{name}-{state.token()}"
    d.mkdir(parents=True)
    return d


def docs_plan(root):
    """Prompt for the aggregation agent after all tasks are merged (None if nothing to aggregate)."""
    st = state.load(root)
    if st["phase"] != "aggregate":
        raise FxError(f"aggregation happens after all tasks are merged (phase is {st['phase']})")
    dirs = docs.ancestors(docs.changed_dirs(root, st["base_sha"], _patterns(root)))
    tree = docs.tree(root, _patterns(root))
    dirs = [d for d in dirs if d in tree]
    if not dirs:
        st["phase"] = "accept"
        st["verdicts"]["docs"] = {"verdict": "PASS", "sha": util.head_sha(root), "attempts": 0, "skipped": True}
        state.save(root, st)
        return None
    d = _docs_export_dir(root, st, "aggregate")
    (d / "dirs.txt").write_text("\n".join(x or "." for x in dirs) + "\n")
    st["docs_dirs"] = dirs
    state.save(root, st)
    return f"MODE: aggregate\nDIRS_FILE: {d / 'dirs.txt'}"


def docs_audit_plan(root):
    st = state.load(root)
    if st["kind"] != "docs" or st["phase"] != "audit":
        raise FxError("audit planning belongs to the audit phase of a docs run")
    tree = docs.tree(root, _patterns(root))
    tops = sorted({d.split("/")[0] for d in tree if d})
    prompts = []
    for scope in tops + ["."]:
        d = _docs_export_dir(root, st, "audit")
        prompts.append(f"MODE: audit\nSCOPE: {scope}\nOUT: {d / 'audit.md'}")
    structural, _ = docs.check(root, _patterns(root))
    return prompts, structural


def docs_apply_plan(root):
    st = state.load(root)
    if st["kind"] != "docs" or not state.gate_valid(root, st, "docs-report"):
        raise FxError("the user has not approved the audit report (docs-report gate), or it changed afterwards")
    src = util.docs_dir(root, st["slug"])
    d = _docs_export_dir(root, st, "apply")
    text = (src / "report.md").read_text()
    if (src / "answers.md").exists():
        text += "\n\n---\n\n" + (src / "answers.md").read_text()
    (d / "report.md").write_text(text)
    tree = docs.tree(root, _patterns(root))
    tops = sorted({x.split("/")[0] for x in tree if x})
    st["phase"] = "apply"
    state.save(root, st)
    return ([f"MODE: apply\nSCOPE: {t}\nREPORT: {d / 'report.md'}" for t in tops],
            f"MODE: apply\nSCOPE: .\nREPORT: {d / 'report.md'}")


def docs_commit(root):
    st = state.load(root)
    _on_run_branch(root, st)
    if st["phase"] not in ("aggregate", "apply", "accept"):
        raise FxError(f"documentation is not being written in phase {st['phase']}")
    commit_docs(root, st, "save progress")
    bad = [p for p in _dirty(root) if not p.endswith(".md")]
    dirty = [p for p in _dirty(root, untracked=True) if p.endswith(".md")]
    bad += [p for p in dirty if docs.is_excluded(p.rsplit("/", 1)[0] if "/" in p else "")]
    if bad:
        raise FxError("only Markdown outside .claude/, .github/ and docs/factory/ may change here:\n  " + "\n  ".join(bad))
    if dirty:
        git(root, "add", "-A", "--", *dirty)
        git(root, "commit", "-q", "-m", "docs: update README tree", "-m", f"Factory-Docs: {st['slug']}")
    st["phase"] = "accept"
    state.save(root, st)
    return dirty


def docs_verify_export(root):
    st = state.load(root)
    if st["phase"] != "accept":
        raise FxError("commit the documentation first (fx docs commit)")
    d = _docs_export_dir(root, st, "verify")
    out = d / "verdict.md"
    if st["kind"] == "docs":
        prompt = f"MODE: verify\nSCOPE: .\nOUT: {out}"
    else:
        (d / "dirs.txt").write_text("\n".join(x or "." for x in st.get("docs_dirs", [])) + "\n")
        prompt = f"MODE: verify\nDIRS_FILE: {d / 'dirs.txt'}\nOUT: {out}"
    st["verdicts"].setdefault("docs", {"attempts": 0})["out"] = str(out)
    state.save(root, st)
    return prompt


def _verdict_collect(root, st, name):
    v = st["verdicts"].get(name) or {}
    out = Path(v.get("out", ""))
    if not v.get("out") or not out.exists():
        raise FxError(f"no {name} verdict recorded yet (it is saved automatically when the agent finishes); "
                      "if the agent has finished without one, export again and spawn a fresh agent")
    verdict = _first_line(out, "VERDICT")
    if verdict not in ("PASS", "FAIL"):
        raise FxError(f"the {name} agent did not start its final message with 'VERDICT: PASS' or 'VERDICT: FAIL': "
                      "export again and spawn a fresh agent")
    rep = util.docs_dir(root, st["slug"]) / "reports"
    rep.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(out, rep / f"{name}-verdict.md")
    v.update(verdict=verdict, sha=util.head_sha(root))
    result = {"verdict": verdict, "report": str(rep / f"{name}-verdict.md")}
    if verdict == "FAIL":
        v["attempts"] = v.get("attempts", 0) + 1
        if v["attempts"] >= util.MAX_ATTEMPTS:
            result["escalated"] = f"ask the user with a card: fx gate open retry-{name}"
    st["verdicts"][name] = v
    state.save(root, st)
    return result


def docs_verify_collect(root):
    st = state.load(root)
    result = _verdict_collect(root, st, "docs")
    if result["verdict"] == "FAIL":
        st["phase"] = "apply" if st["kind"] == "docs" else "aggregate"
        state.save(root, st)
    return result


def accept_export(root):
    st = state.load(root)
    if st["kind"] not in ("feature", "new"):
        raise FxError("acceptance against a spec applies to feature and new-project runs only")
    if st["phase"] != "accept":
        raise FxError(f"acceptance comes after documentation aggregation (phase is {st['phase']})")
    d = util.run_dir(root, st["slug"]) / f"accept-{state.token()}"
    d.mkdir(parents=True)
    shutil.copyfile(util.docs_dir(root, st["slug"]) / "spec.md", d / "spec.md")
    st["verdicts"].setdefault("accept", {"attempts": 0})["out"] = str(d / "acceptance.md")
    state.save(root, st)
    return f"SPEC_FILE: {d / 'spec.md'}\nBASE: {st['base_sha']}\nOUT: {d / 'acceptance.md'}"


def accept_collect(root):
    st = state.load(root)
    return _verdict_collect(root, st, "accept")


# ---- final verification, PR, merge ------------------------------------------------------

def history_problems(root, st):
    """Every commit on the run branch must come from the process: task merges, factory docs, README commits."""
    problems = []
    revs = git(root, "rev-list", "--first-parent", "--reverse", f"{st['base_sha']}..HEAD").split()
    for rev in revs:
        subject = git(root, "log", "-1", "--format=%s", rev)
        body = git(root, "log", "-1", "--format=%b", rev)
        parents = git(root, "log", "-1", "--format=%P", rev).split()
        files = [p for p in git(root, "diff", "--name-only", f"{rev}^1", rev).splitlines() if p]
        m = re.search(r"^Factory-Task: (\S+)$", body, re.M)
        if len(parents) > 1:
            if not (m and st["tasks"].get(m.group(1), {}).get("merged_sha") == rev):
                problems.append(f"{rev[:8]} '{subject}': merge commit that is not a recorded task merge")
            continue
        extra = util.FACTORY_PATHS if factory_paths_allowed(st) else ()
        factory_only = all(f.startswith("docs/factory/") or any(f == x or f.startswith(x + "/") for x in extra)
                           for f in files)
        md_only = all(f.endswith(".md") for f in files)
        if factory_only or (md_only and re.search(r"^Factory-Docs: ", body, re.M)):
            continue
        problems.append(f"{rev[:8]} '{subject}': changes project files outside any task ({', '.join(files[:4])})")
    return problems


def verify(root):
    st = state.load(root)
    cfg = util.load_config(root)
    _on_run_branch(root, st)
    commit_docs(root, st, "save progress")
    problems = []
    if _dirty(root):
        problems.append("uncommitted changes in the main checkout: " + ", ".join(_dirty(root)[:10]))
    if st["kind"] in ("feature", "change", "new"):
        approved = (st["gates"].get("tasks") or {}).get("tasks")
        if not approved:
            problems.append("the tasks gate was never approved")
        else:
            for tid in approved:
                if st["tasks"].get(tid, {}).get("status") != "merged":
                    problems.append(f"task {tid} is not merged")
        extra = sorted(set(state.task_files(root, st["slug"])) - set(approved or {}))
        if extra:
            problems.append("tasks added after the user's approval: " + ", ".join(extra))
    if st["kind"] == "docs" and not state.gate_valid(root, st, "docs-report"):
        problems.append("the docs-report gate is missing or stale")
    problems += ["history: " + p for p in history_problems(root, st)]
    with clean_checkout(root, st["slug"], "HEAD") as clean:  # like CI: only what is committed counts
        results = run_checks(cfg, clean)
        doc_problems, _ = docs.check(clean, _patterns(root))
    problems += [f"`{r['cmd']}` failed (rc {r['rc']})" for r in results if r["rc"]]
    problems += ["README: " + p for p in doc_problems]
    needed = {"feature": ["docs", "accept"], "new": ["docs", "accept"], "change": ["docs"], "docs": ["docs"], "maint": []}
    for name in needed[st["kind"]]:
        v = st["verdicts"].get(name) or {}
        if v.get("verdict") != "PASS":
            problems.append(f"no PASS verdict from the {name} check")
        elif not _code_unchanged_since(root, v["sha"]):
            problems.append(f"the code changed after the {name} verdict: run that check again")
    sha = util.head_sha(root)
    report = {"ok": not problems, "sha": sha, "at": state.now(), "problems": problems,
              "checks": [{k: r[k] for k in ("name", "cmd", "rc")} for r in results],
              "failed_output": {r["name"]: r["output"] for r in results if r["rc"]},
              "amended_tasks": task_amend_check(root, st)}
    util.write_json(util.docs_dir(root, st["slug"]) / "reports" / "verification.json", report)
    st["verification"] = {"ok": not problems, "sha": sha}
    if not problems:
        st["phase"] = "pr"
    state.save(root, st)
    commit_docs(root, st, "verification " + ("green" if not problems else "red"))
    return report


def _verified(root, st):
    v = st.get("verification")
    if not v or not v["ok"]:
        raise FxError("no green verification: run fx verify")
    if not _code_unchanged_since(root, v["sha"]):
        raise FxError("the code changed after the green verification: run fx verify again")
    if history_problems(root, st):
        raise FxError("the branch history contains commits from outside the process: run fx verify")


def repo_create(root, owner, name, visibility):
    if visibility not in ("private", "public", "internal"):
        raise FxError("visibility must be private, public or internal")
    if util.git_ok(root, "remote", "get-url", "origin"):
        raise FxError("this repository already has an 'origin' remote")
    util.sh(["gh", "repo", "create", f"{owner}/{name}", f"--{visibility}", "--source", ".", "--remote", "origin"], root)
    base = util.default_branch(root)
    util.sh(["git", "push", "-q", "-u", "origin", base], root)
    return f"{owner}/{name}"


def push(root):
    st = state.load(root)
    _on_run_branch(root, st)
    commit_docs(root, st, "save progress")
    util.sh(["git", "push", "-q", "-u", "origin", st["branch"]], root)
    return st["branch"]


def pr_info(root, slug):
    """The pull request of a run. Kept outside git: recording it must not add a commit that restarts CI."""
    return util.read_json(util.run_dir(root, slug) / "pr.json")


def pr_open(root, title, body_file):
    st = state.load(root)
    _verified(root, st)
    push(root)
    info = pr_info(root, st["slug"])
    if info:
        return info
    out = util.sh(["gh", "pr", "create", "--base", st["base_branch"], "--head", st["branch"],
                   "--title", title, "--body-file", str(body_file)], root).stdout.strip()
    info = {"url": out.splitlines()[-1] if out else ""}
    util.write_json(util.run_dir(root, st["slug"]) / "pr.json", info)
    return info


def _pr_checks(root, st):
    """CI checks of the pull request head: (list, error text). 'No checks yet' is an empty list."""
    proc = util.sh(["gh", "pr", "checks", st["branch"], "--json", "name,bucket,state,link"], root, check=False)
    text = proc.stdout.strip()
    if text.startswith("["):
        return json.loads(text), ""
    return [], (proc.stderr or text).strip()


def pr_wait(root, timeout=1800, interval=15, sleep=None):
    import time
    st = state.load(root)
    cfg = util.load_config(root)
    sleep = sleep or time.sleep
    required = (cfg.get("ci") or {}).get("required", True)
    waited, checks, error = 0, [], ""
    while True:
        checks, error = _pr_checks(root, st)
        if checks and all(c["bucket"] != "pending" for c in checks):
            break
        if not checks and not required and waited >= min(60, timeout):
            break
        if waited >= timeout:
            break
        sleep(interval)
        waited += interval
    failed = [c for c in checks if c["bucket"] in ("fail", "cancel")]
    pending = [c for c in checks if c["bucket"] == "pending"]
    ok = (bool(checks) and not failed and not pending) or (not checks and not required)
    return {"ok": ok, "checks": checks, "failed": failed, "pending": pending, "error": error}


def pr_merge(root):
    st = state.load(root)
    cfg = util.load_config(root)
    _on_run_branch(root, st)
    _verified(root, st)
    info = pr_info(root, st["slug"])
    if not info:
        raise FxError("no pull request: run fx pr open")
    if _dirty(root):
        raise FxError("uncommitted changes in the main checkout")
    remote = util.sh(["git", "ls-remote", "origin", "refs/heads/" + st["branch"]], root).stdout.split()
    if not remote or remote[0] != util.head_sha(root):
        raise FxError("the pushed branch differs from the local one: run fx push and wait for CI again")
    status = pr_wait(root, timeout=120, interval=10)  # tolerate GitHub briefly reporting nothing
    if not status["ok"]:
        raise FxError("CI is not green: " + json.dumps(
            status["failed"] or status["pending"] or f"no checks reported ({status['error'] or 'empty answer'})"))
    util.sh(["gh", "pr", "merge", st["branch"], f"--{cfg['merge_method']}", "--delete-branch"], root)
    base = st["base_branch"]
    util.sh(["git", "switch", "-q", base], root, check=False)
    util.sh(["git", "pull", "-q", "--ff-only", "origin", base], root, check=False)
    util.sh(["git", "branch", "-D", st["branch"]], root, check=False)
    util.sh(["git", "worktree", "prune"], root, check=False)
    shutil.rmtree(util.run_dir(root, st["slug"]), ignore_errors=True)
    return {"merged": True, "pr": info, "branch": base}
