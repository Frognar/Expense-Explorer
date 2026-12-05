# README tree convention

Every directory of the project that contains git-tracked files has a `README.md`.
The tree is the map of the project for people and for agents: the deepest directories hold the
most detail, and every level above aggregates what is below it.

Not documented (no README, never aggregated): `.claude/`, `.github/`, `docs/factory/`, ignored or
generated directories, and the patterns listed under `docs.exclude` in `.claude/factory/config.json`.

All README files are written in **English**.

## Fixed structure

Every README has exactly these sections first, in this order. Extra sections may follow them.

```markdown
# <directory name>

[↑ Parent](../README.md)          <!-- every README except the root one -->

## Purpose
What this directory is responsible for, and where its boundary is: what belongs here and what does not.

## Contents
- `file.ext` — one sentence: what it holds or does.
- `*.png` — a pattern may cover a homogeneous group of files.
- [subdir/](subdir/README.md) — one-sentence summary of the subdirectory.

## Public API
What this directory offers to the rest of the project (functions, types, endpoints, commands,
configuration keys), with short usage examples.

## Dependencies and flows
What this directory depends on, who uses it, and how data or control flows through it.

## Decisions, invariants, pitfalls
Why it is built this way; rules that must not be broken; non-obvious behaviour and known limits.
```

Rules that the automatic check (`fx docs check`) enforces:

- The five headings are spelled exactly as above and appear in that order before any other `##` heading.
- No required section is empty. If nothing applies, write `None.`
- `Contents` lists **every** tracked file of the directory (except `README.md` itself) as `` `name` ``
  at the start of a list item, and **every** documented subdirectory as a link to its README.
  Nothing may be listed that does not exist.
- Every README except the root links to `../README.md`.
- Every relative link resolves.

## Leaves, levels above, root

- **Leaf** (no documented subdirectories): full detail. Every public function or type worth knowing,
  every invariant, every pitfall.
- **Level above**: the same sections, filled with the *aggregate* of its children plus its own files.
  `Purpose` states the role of the whole subtree. `Public API` names what the subtree offers as a whole
  and points to the child that has the details. `Dependencies and flows` describes how the children work
  together. `Decisions, invariants, pitfalls` keeps the cross-cutting ones and links down for the rest.
  A parent never says something its children (or its own files) do not support, and never drops a child.
- **Root**: the aggregate of the whole project. Project-level sections (installation, running,
  licence, badges) come **after** the five required sections.

## Truthfulness

- Document only what the code, the git history, the task, or the user actually says.
- If the reason for a decision is unknown, write `Not documented.` Never invent a rationale.
- When code and README disagree, the code is the fact and the README is wrong.

## Who writes what

- A task changes the README of every directory whose files it creates or changes (and creates the
  README of a new directory). It does not touch the README of parent directories.
- After all tasks of a feature are merged, the documentation agent re-aggregates the parents up to the root.
