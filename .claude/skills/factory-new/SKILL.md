---
name: factory-new
description: Create a new project from scratch through the software factory - full interview including technology and repository, specification, tasks, test-first implementation, pull request. Use in an empty project directory where `factory init` was run.
argument-hint: "[what the project is]"
---

The user wants to build a new project from scratch: $ARGUMENTS

Read these two files completely before doing anything else:

- `.claude/factory/docs/process.md` — your manual; follow the **Full path** with the additions below.
- `.claude/factory/docs/interview.md` — including the areas for a new project.

Additions for a new project:

1. `.claude/factory/bin/fx status`, then `fx run start new <slug> --title "…"`. This works only in a project
   with no files of its own; it makes the initial commit with the factory files.
2. There is no reconnaissance. The interview covers the standard areas **and** the new-project areas.
   Never choose technology, repository name, visibility or licence yourself.
3. After the user approves the specification:
   - if the user chose to create a GitHub repository:
     `fx repo create --owner <owner> --name <name> --visibility <private|public>` with exactly the answers
     from the interview. If they chose to add a remote themselves, ask them to do it and wait;
   - write the confirmed CI workflow to `.claude/factory/run/_scratch/factory-ci.yml`, then
     `fx setup apply --test "…" [--lint "…"] [--build "…"] [--setup "…"] --merge-method <…> --max-parallel <n> --ci-file .claude/factory/run/_scratch/factory-ci.yml`
     with the commands, merge method and parallelism the user confirmed;
   - `fx commit-docs -m "configure project"`.
4. Task `T01` creates the project skeleton so that every configured command runs, and writes the root
   `README.md`. All other tasks depend on it directly or indirectly.
5. Continue with the Full path: tasks, goldfish, tasks gate, implementation, documentation, acceptance,
   verification, pull request.

**Do not guess and do not assume — whatever you do not know, ask with an AskUserQuestion card.**
