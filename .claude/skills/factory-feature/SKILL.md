---
name: factory-feature
description: Start a new feature in this project through the software factory - full interview, specification, context-free task analysis, test-first implementation by agents, pull request. Use when the user wants new functionality or any change that is more than a small fix.
argument-hint: "[what the user wants]"
---

The user wants a new feature: $ARGUMENTS

Read these two files completely before doing anything else:

- `.claude/factory/docs/process.md` — your manual; follow the **Full path**.
- `.claude/factory/docs/interview.md` — how to run the interview.

Then:

1. Run `.claude/factory/bin/fx status`. If the project is not configured or its documentation audit is not
   merged, tell the user (in Polish) to run `/factory-setup` first, and stop. If another run is active,
   ask the user with a card whether to resume it or park it.
2. Follow the Full path from step 1 to step 11 without skipping anything.

The user's standing instruction for this factory: **do not guess and do not assume — whatever you do not
know, ask with an AskUserQuestion card.** A long interview is expected and wanted.
