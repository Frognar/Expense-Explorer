---
name: factory-status
description: Show the state of the software factory in this project - active run, phase, gates, tasks, what happens next.
---

Run `.claude/factory/bin/fx status` and explain the result to the user in Polish, briefly:

- whether the factory is configured and the documentation tree complete;
- the active run (kind, phase), which gates are approved, the state of each task;
- anything waiting for the user (a pending gate, an escalated task);
- the single next step.

Change nothing.
