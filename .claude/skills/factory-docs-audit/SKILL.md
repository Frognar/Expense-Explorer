---
name: factory-docs-audit
description: Audit and repair the project's whole documentation (README tree and other Markdown documents) through the software factory. Use when the user asks to check or refresh the documentation.
---

Run a full documentation audit. Read `.claude/factory/docs/process.md` and
`.claude/factory/docs/docs-convention.md` first.

1. `.claude/factory/bin/fx status`. The project must be configured (`/factory-setup`) and no other run active.
2. `fx run start docs docs-audit-<yyyymmdd>`.
3. Follow **Documentation run** in `process.md` to the merged pull request.

Every question the audit raises goes to the user as a card, grouped by directory. Never answer for the user,
and never let an agent invent a rationale.
