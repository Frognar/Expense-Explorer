"""Merging factory-managed entries into a project's .claude/settings.json."""
from pathlib import Path

from . import util

HOOK_MARK = ".claude/hooks/factory/hook.py"
PRE_MATCHER = "Edit|Write|NotebookEdit|Bash|Agent|Read|Grep|Glob|AskUserQuestion|SendMessage"


def _handler(event, timeout=30):
    return {"type": "command", "timeout": timeout,
            "command": f'python3 "${{CLAUDE_PROJECT_DIR}}/{HOOK_MARK}" {event}'}


def hooks_block():
    return {
        "PreToolUse": [{"matcher": PRE_MATCHER, "hooks": [_handler("pre")]}],
        "PostToolUse": [{"matcher": "AskUserQuestion", "hooks": [_handler("post")]}],
        "SubagentStart": [{"hooks": [_handler("subagent-start")]}],
        "SubagentStop": [{"hooks": [_handler("subagent-stop")]}],
    }


def base_allow_rules():
    """Permission rules every factory project needs (the hooks still guard what these may do)."""
    return [
        "Bash(.claude/factory/bin/fx *)", "Bash(.claude/factory/bin/fx)",
        "Bash(git status *)", "Bash(git status)", "Bash(git diff *)", "Bash(git diff)",
        "Bash(git log *)", "Bash(git log)", "Bash(git show *)", "Bash(git branch --show-current)",
        "Bash(git rev-parse *)", "Bash(git ls-files *)", "Bash(git ls-files)",
        "Bash(git add *)", "Bash(git commit *)", "Bash(git merge *)",
        "Bash(gh pr view *)", "Bash(gh pr checks *)", "Bash(gh run view *)", "Bash(gh run list *)",
    ]


def command_allow_rules(commands):
    rules = []
    for cmd in commands:
        if cmd:
            rules += [f"Bash({cmd})", f"Bash({cmd} *)"]
    return rules


def merge(settings, allow_rules, previously_managed=()):
    """Return settings with factory hooks, worktree base and managed allow rules applied."""
    settings = dict(settings or {})
    hooks = {k: list(v) for k, v in (settings.get("hooks") or {}).items()}
    for event, groups in list(hooks.items()):
        kept = []
        for group in groups:
            handlers = [h for h in group.get("hooks", []) if HOOK_MARK not in str(h.get("command", ""))]
            if handlers:
                kept.append({**group, "hooks": handlers})
        hooks[event] = kept
    for event, groups in hooks_block().items():
        hooks[event] = hooks.get(event, []) + groups
    settings["hooks"] = {k: v for k, v in hooks.items() if v}

    worktree = dict(settings.get("worktree") or {})
    worktree["baseRef"] = "head"  # task worktrees must branch from the feature branch
    settings["worktree"] = worktree

    perms = dict(settings.get("permissions") or {})
    allow = [r for r in perms.get("allow", []) if r not in set(previously_managed)]
    for rule in allow_rules:
        if rule not in allow:
            allow.append(rule)
    perms["allow"] = allow
    settings["permissions"] = perms
    return settings


def apply(root, extra_commands=()):
    """Write merged settings into <root>/.claude/settings.json and remember what we manage."""
    path = Path(root) / ".claude" / "settings.json"
    managed_path = util.factory_dir(root) / "managed.json"
    managed = util.read_json(managed_path, {"allow": []})
    rules = base_allow_rules() + command_allow_rules(extra_commands)
    util.write_json(path, merge(util.read_json(path, {}), rules, managed.get("allow", [])))
    util.write_json(managed_path, {"allow": rules})
    return rules


def ensure_lines(path, lines):
    path = Path(path)
    existing = path.read_text().splitlines() if path.exists() else []
    missing = [l for l in lines if l not in existing]
    if missing:
        path.write_text("\n".join(existing + missing) + "\n")
    return missing


def ensure_ignores(root):
    ensure_lines(Path(root) / ".gitignore", [".claude/factory/run/", ".claude/worktrees/", ".claude/**/__pycache__/"])
    # .ignore hides factory artifacts from Grep/Glob so a context-free agent cannot stumble on the spec
    ensure_lines(Path(root) / ".ignore", ["docs/factory/"])
