---
name: factory-resume
description: Resume an unfinished software factory run in this project. Use when the user wants to continue earlier factory work or when a session starts on a factory/<slug> branch.
argument-hint: "[run slug, optional]"
---

Resume a factory run. $ARGUMENTS

1. Read `.claude/factory/docs/process.md` and `.claude/factory/docs/interview.md`.
2. `.claude/factory/bin/fx status`. If no run is active, it lists the other runs: if there are several
   and the user named none, ask with a card which one; then `fx run switch <slug>`.
3. Rebuild your context from `docs/factory/<slug>/`: `interview.md`, `recon.md`, `spec.md`, `coverage.md`,
   `tasks/`, `reports/` (latest goldfish reports, task failures, verdicts).
4. Continue at the step of `process.md` that matches the phase and the task statuses in `fx status`:

   | Phase | Continue with |
   |---|---|
   | recon, interview | reconnaissance / interview (finish the coverage table first) |
   | tasks, goldfish | writing tasks, goldfish loop |
   | implement | implementation loop; `fx task restart <id>` for tasks whose agent no longer exists |
   | aggregate | documentation aggregation |
   | audit, apply | documentation run |
   | accept | documentation verdict, acceptance, `fx verify` |
   | pr | pull request, CI, merge |

5. If a gate card was pending, open the gate again and ask again; an unanswered card approves nothing.

Do not re-ask what `interview.md` already answers. Do not guess what it does not.
