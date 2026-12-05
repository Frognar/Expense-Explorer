"""Deterministic checks of the README tree (see skills/factory-core/docs-convention.md)."""
import fnmatch
import re
from pathlib import Path, PurePosixPath

from . import util

REQUIRED_SECTIONS = ["Purpose", "Contents", "Public API", "Dependencies and flows",
                     "Decisions, invariants, pitfalls"]
README = "README.md"
LINK = re.compile(r"\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
CODE = re.compile(r"`([^`]+)`")


def is_excluded(reldir, patterns=()):
    """True for directories that get no README (factory internals, CI, configured patterns)."""
    reldir = reldir.strip("/")
    for ex in util.DOC_EXCLUDED:
        if reldir == ex or reldir.startswith(ex + "/"):
            return True
    for pat in patterns:
        pat = pat.rstrip("/")
        base = pat[:-3] if pat.endswith("/**") else pat
        if fnmatch.fnmatch(reldir, base) or fnmatch.fnmatch(reldir, base + "/*") or reldir.startswith(base + "/"):
            return True
    return False


def tree(checkout, patterns=()):
    """Directories that must have a README: {reldir: {"files": set, "subdirs": set}}; '' is the root."""
    out = {}
    for f in util.tracked_files(checkout):
        p = PurePosixPath(f)
        d = "" if str(p.parent) == "." else p.parent.as_posix()
        if is_excluded(d, patterns):
            continue
        out.setdefault(d, {"files": set(), "subdirs": set()})["files"].add(p.name)
        while d:
            parent = "" if "/" not in d else d.rsplit("/", 1)[0]
            out.setdefault(parent, {"files": set(), "subdirs": set()})["subdirs"].add(d.rsplit("/", 1)[-1])
            d = parent
    return out


def strip_fences(text):
    out, fenced = [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```") or line.lstrip().startswith("~~~"):
            fenced = not fenced
            out.append("")
            continue
        out.append("" if fenced else line)
    return out


def split_sections(lines):
    """[(heading, [lines])] for level-2 headings, plus the H1 title (or None)."""
    title, sections, current = None, [], None
    for line in lines:
        if title is None and re.match(r"^#\s+\S", line):
            title = line[2:].strip()
            continue
        m = re.match(r"^##\s+(.*?)\s*#*\s*$", line)
        if m:
            current = (m.group(1), [])
            sections.append(current)
        elif current is not None:
            current[1].append(line)
    return title, sections


def contents_entries(lines):
    """Entries of the Contents section: [(kind, name)] with kind in {'file', 'dir'}."""
    entries = []
    for line in lines:
        m = re.match(r"^[-*+]\s+(.*)$", line)  # top-level list items only
        if not m:
            continue
        item = m.group(1)
        link, code = LINK.search(item), CODE.search(item)
        first_link = link and (not code or link.start() < code.start())
        if first_link:
            target = link.group(2).split("#")[0]
            if re.match(r"^[a-z]+:", target):
                continue
            target = target[2:] if target.startswith("./") else target
            if target.endswith("/" + README) or target.endswith("/"):
                entries.append(("dir", target.split("/")[0]))
            else:
                entries.append(("file", target))
        elif code:
            name = code.group(1).strip()
            if name.endswith("/"):
                entries.append(("dir", name.rstrip("/").split("/")[0]))
            else:
                entries.append(("file", name))
    return entries


def check_readme(checkout, reldir, info):
    """Problems of one directory's README. `info` comes from tree()."""
    label = (reldir or ".") + "/" + README
    path = Path(checkout) / reldir / README
    if not path.is_file():
        return [f"{label}: missing"]
    problems = []
    raw = path.read_text(errors="replace")
    lines = strip_fences(raw)
    title, sections = split_sections(lines)
    if not title:
        problems.append(f"{label}: missing '# <title>' heading")
    names = [name for name, _ in sections]
    if names[:len(REQUIRED_SECTIONS)] != REQUIRED_SECTIONS:
        problems.append(f"{label}: the first sections must be, in this order: "
                        + " | ".join("## " + s for s in REQUIRED_SECTIONS)
                        + f" (found: {' | '.join(names) or 'none'})")
        return problems
    body = dict(sections[:len(REQUIRED_SECTIONS)])
    for name in REQUIRED_SECTIONS:
        if not "\n".join(body[name]).strip():
            problems.append(f"{label}: section '## {name}' is empty (write 'None.' if nothing applies)")
    text = "\n".join(lines)
    if reldir and not any(t.split("#")[0] == "../" + README for _, t in LINK.findall(text)):
        problems.append(f"{label}: missing link to the parent README (../{README})")

    entries = contents_entries(body["Contents"])
    file_entries = [n for k, n in entries if k == "file"]
    dir_entries = {n for k, n in entries if k == "dir"}
    for f in sorted(info["files"] - {README}):
        if not any(f == e or fnmatch.fnmatchcase(f, e) for e in file_entries):
            problems.append(f"{label}: Contents does not list file `{f}`")
    for sub in sorted(info["subdirs"]):
        if sub not in dir_entries:
            problems.append(f"{label}: Contents does not link subdirectory [{sub}/]({sub}/{README})")
    base = Path(checkout) / reldir
    for e in file_entries:
        if any(ch in e for ch in "*?["):
            if not any(fnmatch.fnmatchcase(f, e) for f in info["files"]):
                problems.append(f"{label}: Contents pattern `{e}` matches no tracked file")
        elif not (base / e).exists():
            problems.append(f"{label}: Contents lists `{e}` which does not exist")
    for sub in sorted(dir_entries):
        if not (base / sub).is_dir():
            problems.append(f"{label}: Contents lists directory `{sub}/` which does not exist")

    for _, target in LINK.findall(text):
        target = target.split("#")[0]
        if not target or re.match(r"^[a-z][a-z0-9+.-]*:", target) or target.startswith("/"):
            continue
        if not (base / target).exists():
            problems.append(f"{label}: broken link ({target})")
    return problems


def check(checkout, patterns=(), only_dirs=None):
    """Check the whole README tree, or only the given directories (relative paths, '' = root)."""
    t = tree(checkout, patterns)
    dirs = sorted(t) if only_dirs is None else sorted(d for d in set(only_dirs) if d in t)
    problems = []
    for d in dirs:
        problems += check_readme(checkout, d, t[d])
    return problems, dirs


def changed_dirs(checkout, base, patterns=()):
    """Directories with files changed between `base` and HEAD (excluding README-less zones)."""
    out = util.sh(["git", "diff", "--name-only", "-z", f"{base}...HEAD"], checkout).stdout
    dirs = set()
    for f in (p for p in out.split("\0") if p):
        d = "" if "/" not in f else f.rsplit("/", 1)[0]
        if not is_excluded(d, patterns):
            dirs.add(d)
    return dirs


def ancestors(dirs):
    """Strict ancestors of the given directories, deepest first (root '' last)."""
    out = set()
    for d in dirs:
        while d:
            d = "" if "/" not in d else d.rsplit("/", 1)[0]
            out.add(d)
    return sorted(out, key=lambda d: (-(d.count("/") + 1 if d else 0), d))
