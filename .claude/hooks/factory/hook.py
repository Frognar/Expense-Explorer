#!/usr/bin/env python3
"""Claude Code hook entry point of the software factory. Usage: hook.py pre|post|subagent-start (payload on stdin)."""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "factory" / "lib"))
FAIL_OPEN_TOOLS = {"Read", "Grep", "Glob"}


def main():
    event = sys.argv[1] if len(sys.argv) > 1 else "pre"
    payload = {}
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
        from factory import guards
        decision, text = guards.dispatch(event, payload)
    except Exception as e:  # a broken guard must not silently open the gate for writes
        if event != "pre" or payload.get("tool_name") in FAIL_OPEN_TOOLS:
            return 0
        print(f"[factory] the guard hook failed ({type(e).__name__}: {e}). The action is blocked to be safe; "
              "fix the factory installation (`factory update <project>`).", file=sys.stderr)
        return 2
    if decision == "deny":
        print(f"[factory] {text}", file=sys.stderr)
        return 2
    if text and event == "post":
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": f"[factory] {text}"}}))
    return 0


sys.exit(main())
