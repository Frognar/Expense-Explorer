---
name: factory-setup
description: Configure the software factory in this project (commands, CI, permissions) and run the mandatory documentation audit; also lands a factory template update. Use after `factory init` or `factory update` in an existing project.
---

Configure the factory in this project. Read `.claude/factory/docs/process.md` and
`.claude/factory/docs/interview.md` first. Talk to the user in Polish and decide nothing for them.

## A. Find out where the project stands

Run `.claude/factory/bin/fx status` and `.claude/factory/bin/fx setup detect`.

- Not configured → do B, C, D.
- Configured, and the working tree has changes only under `.claude/` (a template update) → do E.
- Configured, nothing to land, documentation complete → tell the user everything is ready, and stop.
- If the project has no files of its own, tell the user to use `/factory-new` instead, and stop.

## B. Configuration interview

`fx setup detect` gives hints only. Look at the project yourself (build files, scripts, existing CI) to
find the real commands, then confirm each item with cards:

1. The exact **test** command (required: the factory works test-first), and the **lint**, **build** and
   dependency **setup** commands — each may be "none" if the user says so.
2. The **default branch** — a fact, not a decision: if the repository and its remote agree on one
   branch, use it without asking; ask only when there are several candidates.
3. How pull requests are merged: squash, merge commit or rebase.
4. How many tasks may be implemented **in parallel**.
5. Tracked directories that must **not** get README files (generated or vendored code). List the
   candidates you found; do not exclude anything on your own.
6. The **CI workflow**: propose a GitHub Actions workflow that installs the toolchain and runs the
   confirmed commands on pull requests; write it to `.claude/factory/run/_scratch/factory-ci.yml`,
   show it, and get it confirmed or corrected. If a workflow already runs these commands, ask whether to
   keep it instead (then no `--ci-file`).
7. If there is no `origin` remote: pull requests need one. Ask whether to create a GitHub repository
   (owner, name, visibility) or whether the user will add a remote. Create it only with
   `fx repo create` and only with the user's answers.

Then run the confirmed test, lint and build commands once. If any fails on the current code, show the
user the output and ask how to proceed: the factory cannot verify anything on a red baseline.

## C. Apply

`fx setup apply --test "…" [--lint "…"] [--build "…"] [--setup "…"] --default-branch <b> --merge-method <m> --max-parallel <n> [--docs-exclude "<pattern>" …] [--ci-file .claude/factory/run/_scratch/factory-ci.yml]`

## D. Documentation audit (mandatory)

`fx run start docs setup`, then follow **Documentation run** in `process.md` to the merged pull request.
The same pull request carries the factory installation. Until it is merged, features cannot start.

## E. Landing a template update

`fx run start maint factory-update-<version>` (version from `.claude/factory/MANIFEST.json`, with dots
written as dashes, e.g. `factory-update-0-2-0`), then
`fx verify` → `fx pr open …` → `fx pr wait` → `fx pr merge`.
