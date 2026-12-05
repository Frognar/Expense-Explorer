"""Run state (docs/factory/<slug>/state.json) and task files."""
import re
import secrets
from datetime import datetime, timezone
from pathlib import Path

from . import util
from .util import FxError

TASK_SECTIONS = ["Cel", "Kontekst", "Zakres zmian", "Kryteria akceptacji", "Testy do napisania",
                 "Dokumentacja do uzupełnienia", "Poza zakresem"]
TASK_NAME = re.compile(r"^(T\d{2,})-[a-z0-9][a-z0-9-]*\.md$")
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{1,60}$")


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def state_path(root, slug):
    return util.docs_dir(root, slug) / "state.json"


def load(root, slug=None):
    slug = slug or util.active_slug(root)
    if not slug:
        raise FxError("no active factory run: the main checkout is not on a factory/<slug> branch. "
                      "Start one with /factory-feature, /factory-change, /factory-new or /factory-docs-audit.")
    st = util.read_json(state_path(root, slug))
    if st is None:
        raise FxError(f"branch factory/{slug} has no state file ({state_path(root, slug)})")
    return st


def load_or_none(root, slug=None):
    try:
        return load(root, slug)
    except FxError:
        return None


def save(root, st):
    util.write_json(state_path(root, st["slug"]), st)


def new(slug, kind, base_branch, base_sha, title=""):
    first = {"feature": "recon", "change": "recon", "new": "interview", "docs": "audit", "maint": "accept"}[kind]
    return {"version": 1, "slug": slug, "kind": kind, "title": title, "branch": util.BRANCH_PREFIX + slug,
            "base_branch": base_branch, "base_sha": base_sha, "created": now(), "phase": first,
            "gates": {}, "pending_gate": None, "goldfish": {"round": 0, "tasks": {}, "set": None},
            "tasks": {}, "verdicts": {}, "verification": None, "log": []}


def log(st, event, **data):
    st["log"].append({"at": now(), "event": event, **data})


def token():
    return secrets.token_hex(4)


# ---- task files -----------------------------------------------------------------

def tasks_dir(root, slug):
    return util.docs_dir(root, slug) / "tasks"


def task_files(root, slug):
    d = tasks_dir(root, slug)
    out = {}
    if d.is_dir():
        for p in sorted(d.iterdir()):
            m = TASK_NAME.match(p.name)
            if m:
                out[m.group(1)] = p
    return out


def parse_frontmatter(text):
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---", 4)
    if end < 0:
        return {}, text
    meta = {}
    for line in text[4:end].splitlines():
        if not line.strip() or line.lstrip().startswith("#") or ":" not in line:
            continue
        key, value = line.split(":", 1)
        value = value.strip()
        if value.startswith("[") and value.endswith("]"):
            value = [v.strip().strip("\"'") for v in value[1:-1].split(",") if v.strip()]
        else:
            value = value.strip("\"'")
        meta[key.strip()] = value
    return meta, text[end + 4:].lstrip("\n")


def sections(body):
    """Map of '## Heading' -> text below it."""
    out, name, buf = {}, None, []
    for line in body.splitlines():
        m = re.match(r"^##\s+(.*?)\s*$", line)
        if m:
            if name is not None:
                out[name] = "\n".join(buf).strip()
            name, buf = m.group(1), []
        elif name is not None:
            buf.append(line)
    if name is not None:
        out[name] = "\n".join(buf).strip()
    return out


def parse_task(path):
    meta, body = parse_frontmatter(Path(path).read_text())
    deps = meta.get("depends_on", [])
    if isinstance(deps, str):
        deps = [deps] if deps else []
    return {"id": meta.get("id", ""), "title": meta.get("title", ""), "depends_on": deps,
            "tdd": meta.get("tdd", "required"), "tdd_exemption": meta.get("tdd_exemption", ""),
            "sections": sections(body), "path": str(path)}


def lint_tasks(root, slug):
    """Deterministic structural check of the task set. Returns a list of problems."""
    files = task_files(root, slug)
    problems = []
    d = tasks_dir(root, slug)
    if d.is_dir():
        for p in d.iterdir():
            if p.suffix == ".md" and not TASK_NAME.match(p.name):
                problems.append(f"{p.name}: file name must look like T01-short-name.md")
    if not files:
        return problems + ["no task files in " + str(d)]
    parsed = {tid: parse_task(p) for tid, p in files.items()}
    for tid, t in parsed.items():
        name = Path(t["path"]).name
        if t["id"] != tid:
            problems.append(f"{name}: frontmatter id '{t['id']}' does not match the file name ({tid})")
        if not t["title"]:
            problems.append(f"{name}: missing title in frontmatter")
        if t["tdd"] not in ("required", "exempt"):
            problems.append(f"{name}: tdd must be 'required' or 'exempt'")
        if t["tdd"] == "exempt" and not t["tdd_exemption"]:
            problems.append(f"{name}: tdd: exempt requires tdd_exemption with the reason")
        for sec in TASK_SECTIONS:
            if sec not in t["sections"]:
                problems.append(f"{name}: missing section '## {sec}'")
            elif not t["sections"][sec]:
                problems.append(f"{name}: section '## {sec}' is empty (write 'Brak' with a reason if it truly does not apply)")
        for dep in t["depends_on"]:
            if dep not in parsed:
                problems.append(f"{name}: depends_on references unknown task {dep}")
            if dep == tid:
                problems.append(f"{name}: task depends on itself")
    seen, done = set(), set()

    def visit(tid, chain):
        if tid in done or tid not in parsed:
            return
        if tid in seen:
            problems.append("dependency cycle: " + " -> ".join(chain + [tid]))
            return
        seen.add(tid)
        for dep in parsed[tid]["depends_on"]:
            visit(dep, chain + [tid])
        done.add(tid)

    for tid in parsed:
        visit(tid, [])
    return problems


def task_hash(path):
    return util.sha256_file(path)


def tasks_set_hash(root, slug):
    files = task_files(root, slug)
    return util.sha256_text("\n".join(f"{tid}:{task_hash(p)}" for tid, p in sorted(files.items())))


def task_entry(st, tid):
    return st["tasks"].setdefault(tid, {"status": "pending", "attempts": 0, "export": None,
                                        "branch": None, "worktree": None, "verify": None, "review": None})


def gate_subject_hash(root, st, gate):
    """Hash of the document(s) a gate approves."""
    d = util.docs_dir(root, st["slug"])
    if gate == "spec":
        f = d / "spec.md"
        if not f.exists():
            raise FxError(f"{f} does not exist")
        return util.sha256_file(f)
    if gate == "tasks":
        problems = lint_tasks(root, st["slug"])
        if problems:
            raise FxError("task files are not valid:\n- " + "\n- ".join(problems))
        return tasks_set_hash(root, st["slug"])
    if gate == "docs-report":
        parts = []
        for name in ("report.md", "answers.md"):
            f = d / name
            if name == "report.md" and not f.exists():
                raise FxError(f"{f} does not exist")
            parts.append(util.sha256_file(f) if f.exists() else "-")
        return util.sha256_text(":".join(parts))
    raise FxError(f"unknown gate '{gate}'")


GATES_BY_KIND = {"feature": ["spec", "tasks"], "new": ["spec", "tasks"], "change": ["tasks"],
                 "docs": ["docs-report"], "maint": []}


def gate_valid(root, st, gate):
    g = st["gates"].get(gate)
    if not g:
        return False
    if gate == "tasks":
        return True  # per-task hashes are re-checked through goldfish verdicts (amendments after the gate)
    return g["hash"] == gate_subject_hash(root, st, gate)
