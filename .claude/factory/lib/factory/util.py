"""Shared helpers: paths, git, hashing, config."""
import hashlib
import json
import os
import subprocess
from pathlib import Path

MAX_ATTEMPTS = 3          # fix attempts per task before the user is asked
MAX_GOLDFISH_ROUNDS = 3   # goldfish rounds before the user is asked
BRANCH_PREFIX = "factory/"
# Directories that never get a README and are never aggregated.
DOC_EXCLUDED = (".claude", ".github", "docs/factory")
# Files `fx` itself may add to a commit outside docs/factory (factory installation).
FACTORY_PATHS = (".claude", ".github/workflows/factory-ci.yml", ".ignore", ".gitignore")
KINDS = ("feature", "change", "new", "docs")


class FxError(Exception):
    """A rule of the factory process was violated or a precondition is missing."""


def sh(cmd, cwd, check=True, timeout=None, shell=False, env=None):
    proc = subprocess.run(cmd, cwd=str(cwd), text=True, capture_output=True,
                          timeout=timeout, shell=shell, env=env)
    if check and proc.returncode != 0:
        shown = cmd if isinstance(cmd, str) else " ".join(cmd)
        raise FxError(f"command failed ({proc.returncode}): {shown}\n{proc.stdout}{proc.stderr}".rstrip())
    return proc


def git(root, *args, check=True):
    return sh(["git", *args], root, check=check).stdout.strip()


def git_ok(root, *args):
    return sh(["git", *args], root, check=False).returncode == 0


def project_root(start=None):
    """Root of the MAIN checkout, also when called from inside a linked worktree."""
    start = Path(start or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    proc = sh(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], start, check=False)
    if proc.returncode != 0:
        raise FxError(f"not a git repository: {start}")
    return Path(proc.stdout.strip()).parent


def in_linked_worktree(path):
    a = sh(["git", "rev-parse", "--path-format=absolute", "--git-dir"], path, check=False).stdout.strip()
    b = sh(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], path, check=False).stdout.strip()
    return bool(a) and a != b


def current_branch(root):
    return sh(["git", "symbolic-ref", "--quiet", "--short", "HEAD"], root, check=False).stdout.strip()


def head_sha(root, ref="HEAD"):
    return sh(["git", "rev-parse", "--verify", "--quiet", ref], root, check=False).stdout.strip()


def has_commits(root):
    return bool(head_sha(root))


def active_slug(root):
    branch = current_branch(root)
    return branch[len(BRANCH_PREFIX):] if branch.startswith(BRANCH_PREFIX) else None


def factory_dir(root):
    return Path(root) / ".claude" / "factory"


def run_dir(root, slug=None):
    base = factory_dir(root) / "run"
    return base / slug if slug else base


def docs_dir(root, slug):
    return Path(root) / "docs" / "factory" / slug


def config_path(root):
    return factory_dir(root) / "config.json"


def load_config(root, required=True):
    path = config_path(root)
    if not path.exists():
        if required:
            raise FxError("the factory is not configured in this project: run /factory-setup "
                          "(or /factory-new for a project created from scratch)")
        return None
    return json.loads(path.read_text())


def default_branch(root):
    cfg = load_config(root, required=False)
    if cfg and cfg.get("default_branch"):
        return cfg["default_branch"]
    name = sh(["git", "config", "init.defaultBranch"], root, check=False).stdout.strip()
    return name or "main"


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_json(path, default=None):
    path = Path(path)
    if not path.exists():
        return default
    return json.loads(path.read_text())


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n")
    tmp.replace(path)


def is_under(path, parent):
    try:
        Path(path).resolve().relative_to(Path(parent).resolve())
        return True
    except ValueError:
        return False


def rel(path, root):
    return Path(path).resolve().relative_to(Path(root).resolve()).as_posix()


def tracked_files(root, cwd=None):
    out = sh(["git", "ls-files", "-z"], cwd or root).stdout
    return [p for p in out.split("\0") if p]
