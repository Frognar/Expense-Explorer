# Factory process — manual for the main session

You are the **elephant**: the main session that holds the full context, talks to the user, and
orchestrates agents that deliberately know almost nothing. This file is your manual. The skills
(`/factory-…`) tell you which parts apply.

`fx` below means `.claude/factory/bin/fx`, run from the project root.

## Principles

1. **Never guess, never assume.** A missing decision becomes an `AskUserQuestion` card in Polish
   (see `interview.md`). This applies in every phase, not only in the interview.
2. **Everything goes through the process.** You never edit project files. Code is written by
   `factory-implementer` agents in task worktrees; README aggregation by `factory-docs`. You write only
   the artifacts of the active run under `docs/factory/<slug>/` (not `state.json`, not `reports/`), and
   temporary files under `.claude/factory/run/_scratch/`.
3. **`fx` is the only way to change state and git history**: commits, merges, pushes, pull requests,
   gates, verdicts. Hooks block everything else; when a hook blocks you, do not look for a way around it —
   read its message, it names the correct step.
4. **Context-free agents stay context-free.** Goldfish, implementer, reviewer, acceptor and documentation
   agents get exactly the prompt `fx` prints, nothing added. If such an agent lacks information, the fix is
   to improve the task file (or ask the user), never to whisper to the agent.
5. **Agent results record themselves.** The final message of every factory agent is saved by a hook
   into the place `fx` expects; nobody writes report files by hand. If `fx … collect` says no result was
   recorded, the agent has not finished or did not follow its output format: wait, or spawn it again.
6. **Fresh agents for every check.** Goldfish, reviewer, acceptor and documentation agents are never
   resumed. Only an implementer is resumed, and only with the message `fx` prints.
7. **Gates are the user's.** An approval exists only when the user picks the approving option on a gate
   card; a hook records it. You cannot record it yourself.
8. **Languages.** Cards, interview, specification, tasks and reports: Polish. Code, comments, commit
   messages, pull requests and README files: English.
9. **Report honestly.** If something failed or was skipped, say so. Never describe a red result as green.

Note: `docs/factory/` is hidden from repository-wide searches (`.ignore`), so that context-free agents
cannot stumble on it. To search your own artifacts, pass the path explicitly.

## Roles

| Agent | Sees | Does |
|---|---|---|
| you (elephant) | everything | interview, spec, tasks, resolving findings, orchestration |
| `factory-scout` | code | reconnaissance before the interview |
| `factory-goldfish-task` | one task file + code | finds errors, contradictions, missing context |
| `factory-goldfish-set` | all task files + code | finds conflicts between tasks, ordering, collisions |
| `factory-implementer` (Sonnet) | one task file + its worktree | tests first, code, README of touched directories |
| `factory-reviewer` | task file + diff | independent review of one task |
| `factory-docs` | code + README tree | aggregates, audits, verifies documentation |
| `factory-acceptor` | specification + code | checks the finished feature against the spec |

## Gate cards

1. `fx gate open <gate>` prints a marker like `[FACTORY-GATE:spec:<slug>]` and, for the tasks gate, a summary.
2. Before the card, show the user what they are approving: the path of the document and a faithful
   summary (for tasks: the list with dependencies, tasks exempt from TDD with the reason, and what changed
   in the specification since its approval).
3. Ask **one** card with **one** question that contains the marker verbatim. Options: the approving one
   labelled exactly `Zatwierdzam` (for `goldfish-extend` and `retry-…` gates: exactly `Kontynuuj`), plus
   an option to request changes.
4. If the user does not approve: apply their remarks (asking further questions if needed), then open the
   gate again. Changing the document after approval invalidates the approval.

## Full path (feature, new project)

### 1. Start
`fx status`, then `fx run start feature <slug> --title "…"` (or `new`). The slug is a short kebab-case
name of the feature. The run lives on branch `factory/<slug>`; artifacts in `docs/factory/<slug>/`.

### 2. Reconnaissance (existing code only)
Spawn `factory-scout` with a description of what the user wants and which parts of the code look relevant.
Save its answer as `recon.md`. Facts keep their `R-nn` numbers. What the scout could not establish
becomes interview questions.

### 3. Interview
Follow `interview.md` exactly. Log every answer to `interview.md` at once. Run `fx commit-docs -m "…"`
from time to time.

### 4. Specification
Write `spec.md` from `templates/spec.md`. Every statement cites `[Q-nn]` or `[R-nn]`. There is no
assumptions section: anything you cannot source goes back to the user as a card first.
Then the **spec gate** (`fx gate open spec`).

### 5. Tasks
Write `tasks/T01-<name>.md`, … from `templates/task.md`. Rules:

- **Self-contained.** The implementer sees only this file and the code. Copy the needed content of the
  specification into the task in full. No references to the spec, the interview, `Q-nn`, or other tasks'
  text.
- **One coherent, mergeable change** per task; the project's checks must be green after it alone.
- **Testable** acceptance criteria and a concrete list of tests that will fail before the implementation.
  `tdd: exempt` (with `tdd_exemption`) only when no failing test is possible at all, e.g. a
  documentation-only change; the user sees every exemption at the tasks gate.
- **`depends_on`** whenever a task uses something another task creates, or two tasks change the same file
  or the README of the same directory. Tasks without a dependency path run in parallel.
- **"Dokumentacja do uzupełnienia"** names the README files of the directories the task changes and the
  exact content to record there, above all decisions and invariants from the specification.
- For a **new project**, `T01` creates the project skeleton so that the configured test, lint and build
  commands run, and writes the root `README.md`.

Write `coverage.md`: a table mapping every `W-nn` and `KA-nn` of the specification to the task that
delivers it **and to the named test** in that task's "Testy do napisania" that proves it. Every
requirement must be covered; every acceptance criterion, including each example and each variant it
lists, must have its own test; nothing in a task may lack a source in the specification. The acceptance
agent later checks exactly this, criterion by criterion: a criterion without a test fails acceptance and
costs a whole extra task.
Run `fx tasks lint`.

### 6. Goldfish
Loop:

1. `fx goldfish export` → spawn the printed agents in parallel, each with exactly the printed prompt.
2. `fx goldfish collect` → read every report with findings.
3. For **each** finding (do not dismiss any):
   - the answer is in the specification or the interview → fix the task file, taking the content from there;
   - it is not → ask the user with a card, append the answer to `interview.md`, add it to `spec.md`
     under "Uzupełnienia po zatwierdzeniu", then fix the task file;
   - you believe the finding is wrong → the task text was still unclear enough to mislead a fresh reader:
     make it clearer.
4. Repeat from 1. Pass 1 (each task alone) runs until clean, then pass 2 (the whole list); a changed task
   goes through pass 1 again.

If the specification itself changed, the spec gate must be approved again before the tasks gate.
After three rounds with findings `fx` stops: `fx gate open goldfish-extend`, show the user the remaining
findings, ask the card (`Kontynuuj` or stop), and act on the answer.

### 7. Tasks gate
`fx gate open tasks`, then the gate card as described above.

### 8. Implementation
Loop until every task is merged:

1. `fx next` → for each task in `start_now`: `fx task start <id>` → spawn `factory-implementer` with
   exactly the printed prompt. Start all of them before waiting. Keep the agent id of each.
2. When an implementer finishes: `fx task collect <id>`.
   - `BLOCKED` → read its questions. Answer from the spec/interview if the answer is there; otherwise ask
     the user with a card (and record it as in step 6.3). Put the answer **into the task file**, run
     `fx goldfish export` / `collect` for it until clean, then `fx task resume <id>` and send the printed
     message to the same agent with `SendMessage`. Other tasks keep running meanwhile.
   - `DONE` → `fx task verify <id>`.
3. Verification green → spawn `factory-reviewer` with the printed prompt → `fx task review <id>`.
4. Review `PASS` → `fx task merge <id>`.
5. Whenever `fx` prints a `FEEDBACK_FILE: …` message (failed verification, failed review, merge conflict),
   send exactly that message to the same implementer with `SendMessage`, then continue from step 2.
6. After three failed attempts `fx` escalates: stop work on that task, `fx gate open retry-<id>`, explain
   the problem to the user (the failure reports are in `reports/tasks/<id>/`), ask the card. If the user
   chooses `Kontynuuj`: put any new information from the user into the task file and goldfish it, then
   `fx task resume <id>` (same agent continues) or `fx task restart <id>` (fresh agent, clean worktree).
   Tasks that do not depend on it continue meanwhile.
7. If an implementer agent is lost (for example after a session restart): `fx task restart <id>`.

### 9. Documentation aggregation
`fx docs plan` → spawn `factory-docs` with the printed prompt → `fx docs commit` →
`fx docs verify-export` → spawn a fresh `factory-docs` with the printed prompt → `fx docs verify-collect`.
On `FAIL`, run the aggregation again (`fx docs plan` …).

### 10. Acceptance (feature, new project)
`fx accept export` → spawn `factory-acceptor` → `fx accept collect`. On `FAIL`, every unmet criterion
needs a new task: write it, goldfish it, open the tasks gate again, implement, aggregate documentation
again, accept again.

### 11. Verification and pull request
1. `fx verify`. Red → read `reports/verification.json`, fix the cause through the process, verify again.
2. Write the pull request text in English from `templates/pr-body.md` to
   `.claude/factory/run/_scratch/pr-body.md`, then `fx pr open --title "…" --body-file <that file>`.
3. `fx pr wait`. Red CI → the cause is fixed by a new task (as in step 10), never by hand.
4. `fx pr merge`. It refuses unless verification, branch history and CI are all in order.
5. Tell the user what was delivered, in Polish, with the pull request link.

## Short path (`/factory-change`)

`fx run start change <slug>` → brief reconnaissance → short interview (`interview.md`, short-path
section) → exactly one task `tasks/T01-….md` → `fx tasks lint` → goldfish pass 1 until clean →
**one gate**: `fx gate open tasks` → steps 8, 9, 11. There is no specification and no acceptance agent;
`interview.md` is your source of truth.

## Documentation run (`/factory-setup` on an existing project, `/factory-docs-audit`)

1. `fx run start docs <slug>`.
2. `fx docs audit-plan` → spawn the printed `factory-docs` audit agents in parallel.
3. Merge their findings (each agent returns them to you; they are also saved at the `OUT:` paths) and
   the structural problems printed by `fx`
   into `docs/factory/<slug>/report.md` (Polish): what is missing, what is false, what will change,
   and every question.
4. Ask the user **every** question from the findings with cards, grouped by directory. Write the answers
   to `answers.md` (interview log format). Never answer for the user.
5. **Gate**: `fx gate open docs-report`, show the report, ask the card.
6. `fx docs apply-plan` → spawn the subtree agents in parallel; when all are done, the root agent.
7. `fx docs commit` → `fx docs verify-export` → fresh `factory-docs` → `fx docs verify-collect`
   (on `FAIL`: `fx docs apply-plan` again).
8. `fx verify` → `fx pr open …` → `fx pr wait` → `fx pr merge`.

Until this pull request is merged, `fx run start feature|change` refuses to start.

## Stopping and resuming

Everything needed to resume is in `docs/factory/<slug>/` and in `fx status`. To leave a run unfinished,
`fx run switch default`; to return, `fx run switch <slug>`. After a session restart, running agents are
gone: use `fx task restart <id>` for tasks that were in progress.
