---
name: factory-change
description: Make a small change in this project through the software factory's short path - bug fix, typo, small refactor, one task. Use when the user asks for a small, single-purpose change.
argument-hint: "[what should change]"
---

The user wants a small change: $ARGUMENTS

Read these two files completely before doing anything else:

- `.claude/factory/docs/process.md` — your manual; follow the **Short path**.
- `.claude/factory/docs/interview.md` — the interview rules and its short-path section.

Then:

1. Run `.claude/factory/bin/fx status`. If the project is not configured or its documentation audit is not
   merged, tell the user (in Polish) to run `/factory-setup` first, and stop.
2. Follow the Short path. Read the affected code yourself before asking anything, so that you ask only
   what the code cannot tell you.
3. If the change turns out to need more than one task, stop and ask the user with a card whether to
   continue as a full feature (`/factory-feature`).

Short does not mean loose: **do not guess and do not assume — whatever you do not know, ask with an
AskUserQuestion card.** The goldfish check and the user's approval of the task are mandatory.
