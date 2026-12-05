"""`fx`: command line of the factory runtime. Run it from the project root: .claude/factory/bin/fx <command>."""
import argparse
import json
import os
import sys

from . import docs, ops, state, util
from .util import FxError


def out(*lines):
    print("\n".join(str(l) for l in lines))


def show(data):
    print(json.dumps(data, indent=2, ensure_ascii=False))


def spawn(agent, prompt):
    out(f"--- spawn a FRESH agent, subagent_type: {agent}, prompt exactly:", prompt, "---")


def cmd_status(root, a):
    cfg = util.load_config(root, required=False)
    st = state.load_or_none(root)
    info = {"configured": bool(cfg), "branch": util.current_branch(root), "active_run": None}
    if st:
        ready, slots = (ops.ready_tasks(root, st) if st["gates"].get("tasks") and cfg else ([], 0))
        info["active_run"] = {
            "slug": st["slug"], "kind": st["kind"], "phase": st["phase"], "gates": sorted(st["gates"]),
            "pending_gate": (st.get("pending_gate") or {}).get("gate"),
            "goldfish": {"round": st["goldfish"]["round"], "failed_rounds": st["goldfish"].get("failed_rounds", 0),
                         "clean": ops.goldfish_clean(root, st)[0] if state.task_files(root, st["slug"]) else None},
            "tasks": {t: {"status": e["status"], "attempts": e["attempts"]} for t, e in sorted(st["tasks"].items())},
            "ready": ready, "free_slots": slots, "verdicts": {k: v.get("verdict") for k, v in st["verdicts"].items()},
            "verification": st.get("verification"), "pr": ops.pr_info(root, st["slug"]),
            "amended_tasks": ops.task_amend_check(root, st)}
    else:
        runs = [b.strip().lstrip("* ") for b in util.git(root, "branch", "--list", util.BRANCH_PREFIX + "*").splitlines()]
        info["other_runs"] = runs
        if cfg and util.has_commits(root):
            problems, _ = docs.check(root, ops._patterns(root))
            info["docs_tree_complete"] = not problems
    show(info)


def cmd_setup(root, a):
    if a.action == "detect":
        show(ops.setup_detect(root))
    else:
        cfg = ops.setup_apply(root, a.test, a.lint, a.build, a.setup, a.merge_method, a.max_parallel,
                              a.default_branch or util.default_branch(root), a.docs_exclude, a.ci_file,
                              ci_required=not a.ci_optional)
        show(cfg)


def cmd_run(root, a):
    if a.action == "start":
        st = ops.run_start(root, a.kind, a.slug, a.title or "")
        out(f"run started: {st['kind']} {st['slug']} on {st['branch']}",
            f"artifacts: docs/factory/{st['slug']}/")
    else:
        out("now on " + ops.run_switch(root, a.target))


def cmd_commit(root, a):
    st = state.load(root)
    out("committed" if ops.commit_docs(root, st, a.message) else "nothing to commit")


def cmd_gate(root, a):
    mark, summary = ops.gate_open(root, a.gate)
    label = "Kontynuuj" if (a.gate == "goldfish-extend" or a.gate.startswith("retry-")) else "Zatwierdzam"
    out("Gate prepared. Ask the user with ONE AskUserQuestion card:",
        f"  - the question text must contain this marker verbatim: {mark}",
        f"  - the approving option must be labelled exactly: {label}",
        "  - any other answer means no approval; then apply the user's remarks and open the gate again",
        "The approval is recorded by a hook from the user's answer, never by you.")
    if summary:
        out("", "Show this in the card or just before it:", *("  " + s for s in summary))


def cmd_tasks(root, a):
    st = state.load(root)
    problems = state.lint_tasks(root, st["slug"])
    if problems:
        raise FxError("task files are not valid:\n- " + "\n- ".join(problems))
    out("task files are structurally valid: " + ", ".join(state.task_files(root, st["slug"])))


def cmd_goldfish(root, a):
    if a.action == "export":
        prompts = ops.goldfish_export(root)
        if not prompts:
            out("goldfish: everything is clean at the current content. Next: fx gate open tasks")
            return
        out(f"goldfish: spawn {len(prompts)} agent(s) in parallel, then run: fx goldfish collect")
        for agent, prompt in prompts:
            spawn(agent, prompt)
    else:
        results, clean, failed = ops.goldfish_collect(root)
        for name, verdict, report in results:
            out(f"{name}: {verdict}  ({report})")
        if clean:
            out("ALL CLEAN. Next: fx gate open tasks")
        elif all(v == "CLEAN" for _, v, _ in results):
            out("this pass is clean. Next: fx goldfish export (next pass)")
        else:
            out(f"findings remain (rounds with findings: {failed}/{util.MAX_GOLDFISH_ROUNDS}). Resolve every finding: "
                "answer from the spec/interview if it is there, otherwise ask the user with a card; then fx goldfish export")


def cmd_next(root, a):
    st = state.load(root)
    ready, slots = ops.ready_tasks(root, st)
    show({"ready": ready, "free_slots": slots, "start_now": ready[:slots],
          "statuses": {t: e["status"] for t, e in sorted(st["tasks"].items())}})


def cmd_task(root, a):
    tid = a.task
    if a.action == "start":
        spawn("factory-implementer", ops.task_start(root, tid))
        out(f"when the agent finishes: fx task collect {tid}")
    elif a.action == "collect":
        r = ops.task_collect(root, tid)
        show(r)
        if r["status"] == "BLOCKED":
            out(f"{tid} is BLOCKED. Read the questions in the report. Answer from the spec/interview if the answer is "
                "there, otherwise ask the user with a card. Then amend the task file, goldfish it again "
                f"(fx goldfish export/collect) and run: fx task resume {tid}")
        else:
            out(f"next: fx task verify {tid}")
    elif a.action == "verify":
        r = ops.task_verify(root, tid)
        if r.get("ok"):
            out("automatic verification is green.")
            spawn("factory-reviewer", r["prompt"])
            out(f"when the reviewer finishes: fx task review {tid}")
        else:
            _failed(tid, r)
    elif a.action == "review":
        r = ops.task_review(root, tid)
        if r.get("ok"):
            out(f"review PASS. next: fx task merge {tid}")
        else:
            _failed(tid, r)
    elif a.action == "merge":
        r = ops.task_merge(root, tid)
        if r.get("merged"):
            out(f"{tid} merged into the feature branch.",
                "all tasks merged. Next: fx docs plan" if r["all_merged"] else "next: fx next")
        else:
            _failed(tid, r)
    elif a.action == "restart":
        spawn("factory-implementer", ops.task_restart(root, tid))
        out(f"the previous worktree was discarded. when the new agent finishes: fx task collect {tid}")
    elif a.action == "resume":
        msg = ops.task_resume(root, tid)
        out(f"resume the SAME implementer agent of {tid} with SendMessage, message exactly:", msg,
            f"when it finishes: fx task collect {tid}")


def _failed(tid, r):
    if r.get("escalated"):
        out(f"{tid}: {util.MAX_ATTEMPTS} attempts failed. STOP working on this task.", f"report: {r['report']}", r["next"])
    else:
        out(f"{tid} did not pass. Resume the SAME implementer agent with SendMessage, message exactly:",
            r["message"], f"when it finishes: fx task collect {tid}")


def cmd_docs(root, a):
    if a.action == "check":
        problems, dirs = docs.check(root, ops._patterns(root))
        if problems:
            raise FxError(f"README tree: {len(problems)} problem(s) in {len(dirs)} directories:\n- " + "\n- ".join(problems))
        out(f"README tree is complete and consistent ({len(dirs)} directories)")
    elif a.action == "plan":
        prompt = ops.docs_plan(root)
        if prompt is None:
            out("no higher-level README needs aggregation. Next: fx accept export (feature/new) or fx verify")
        else:
            spawn("factory-docs", prompt)
            out("when it finishes: fx docs commit")
    elif a.action == "audit-plan":
        prompts, structural = ops.docs_audit_plan(root)
        out(f"structural problems found by the script: {len(structural)}", *("  - " + p for p in structural[:200]))
        out("", "spawn these audit agents in parallel:")
        for p in prompts:
            spawn("factory-docs", p)
    elif a.action == "apply-plan":
        subtrees, root_prompt = ops.docs_apply_plan(root)
        out("spawn these in parallel:")
        for p in subtrees:
            spawn("factory-docs", p)
        out("", "and AFTER all of them finished, this one (the root aggregates the subtrees):")
        spawn("factory-docs", root_prompt)
        out("then: fx docs commit")
    elif a.action == "commit":
        changed = ops.docs_commit(root)
        out(f"documentation committed ({len(changed)} file(s)). Next: fx docs verify-export")
    elif a.action == "verify-export":
        spawn("factory-docs", ops.docs_verify_export(root))
        out("when it finishes: fx docs verify-collect")
    elif a.action == "verify-collect":
        r = ops.docs_verify_collect(root)
        show(r)
        if r["verdict"] == "PASS":
            out("next: fx accept export (feature/new) or fx verify")
        elif r.get("escalated"):
            out("STOP. " + r["escalated"])
        else:
            out("documentation check FAILED: spawn the writing agent(s) again (fx docs plan / fx docs apply-plan), "
                "then fx docs commit and verify again")


def cmd_accept(root, a):
    if a.action == "export":
        spawn("factory-acceptor", ops.accept_export(root))
        out("when it finishes: fx accept collect")
    else:
        r = ops.accept_collect(root)
        show(r)
        if r["verdict"] == "PASS":
            out("next: fx verify")
        elif r.get("escalated"):
            out("STOP. " + r["escalated"])
        else:
            out("acceptance FAILED: every unmet criterion needs a new task (new task file -> goldfish -> tasks gate "
                "-> implement), then aggregate documentation and accept again")


def cmd_verify(root, a):
    r = ops.verify(root)
    show({k: r[k] for k in ("ok", "sha", "problems", "amended_tasks")})
    if not r["ok"]:
        raise FxError("verification is RED (details: docs/factory/<slug>/reports/verification.json)")
    out("verification is GREEN. Next: fx pr open --title … --body-file …")


def cmd_repo(root, a):
    out("created and pushed: " + ops.repo_create(root, a.owner, a.name, a.visibility))


def cmd_push(root, a):
    out("pushed " + ops.push(root))


def cmd_pr(root, a):
    if a.action == "open":
        if not a.title or not a.body_file:
            raise FxError("fx pr open needs --title and --body-file")
        show(ops.pr_open(root, a.title, a.body_file))
        out("next: fx pr wait")
    elif a.action == "wait":
        r = ops.pr_wait(root, timeout=a.timeout)
        show({"ok": r["ok"], "failed": r["failed"], "pending": r["pending"], "error": r["error"]})
        if not r["ok"]:
            raise FxError("CI is not green. A red CI is fixed through a new task (task file -> goldfish -> tasks gate).")
        out("CI is green. Next: fx pr merge")
    else:
        show(ops.pr_merge(root))
        out("merged. The run is finished.")


def build_parser():
    p = argparse.ArgumentParser(prog="fx", description="Software factory runtime")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status").set_defaults(fn=cmd_status)

    s = sub.add_parser("setup")
    s.add_argument("action", choices=["detect", "apply"])
    for name in ("test", "lint", "build", "setup", "default-branch", "ci-file"):
        s.add_argument("--" + name)
    s.add_argument("--merge-method", default="squash")
    s.add_argument("--max-parallel", type=int, default=2)
    s.add_argument("--docs-exclude", action="append", default=[])
    s.add_argument("--ci-optional", action="store_true")
    s.set_defaults(fn=cmd_setup)

    s = sub.add_parser("run")
    rs = s.add_subparsers(dest="action", required=True)
    x = rs.add_parser("start")
    x.add_argument("kind")
    x.add_argument("slug")
    x.add_argument("--title")
    x = rs.add_parser("switch")
    x.add_argument("target", help="'default' or a run slug")
    s.set_defaults(fn=cmd_run)

    s = sub.add_parser("commit-docs")
    s.add_argument("-m", "--message", required=True)
    s.set_defaults(fn=cmd_commit)

    s = sub.add_parser("gate")
    s.add_argument("action", choices=["open"])
    s.add_argument("gate")
    s.set_defaults(fn=cmd_gate)

    s = sub.add_parser("tasks")
    s.add_argument("action", choices=["lint"])
    s.set_defaults(fn=cmd_tasks)

    s = sub.add_parser("goldfish")
    s.add_argument("action", choices=["export", "collect"])
    s.set_defaults(fn=cmd_goldfish)

    sub.add_parser("next").set_defaults(fn=cmd_next)

    s = sub.add_parser("task")
    s.add_argument("action", choices=["start", "collect", "verify", "review", "merge", "resume", "restart"])
    s.add_argument("task")
    s.set_defaults(fn=cmd_task)

    s = sub.add_parser("docs")
    s.add_argument("action", choices=["check", "plan", "audit-plan", "apply-plan", "commit", "verify-export", "verify-collect"])
    s.set_defaults(fn=cmd_docs)

    s = sub.add_parser("accept")
    s.add_argument("action", choices=["export", "collect"])
    s.set_defaults(fn=cmd_accept)

    sub.add_parser("verify").set_defaults(fn=cmd_verify)

    s = sub.add_parser("repo")
    s.add_argument("action", choices=["create"])
    s.add_argument("--owner", required=True)
    s.add_argument("--name", required=True)
    s.add_argument("--visibility", required=True)
    s.set_defaults(fn=cmd_repo)

    sub.add_parser("push").set_defaults(fn=cmd_push)

    s = sub.add_parser("pr")
    s.add_argument("action", choices=["open", "wait", "merge"])
    s.add_argument("--title")
    s.add_argument("--body-file")
    s.add_argument("--timeout", type=int, default=1800)
    s.set_defaults(fn=cmd_pr)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if util.in_linked_worktree(os.getcwd()):
            raise FxError("fx runs only in the main checkout, never inside a task worktree")
        root = util.project_root(os.getcwd())
        args.fn(root, args)
    except FxError as e:
        print(f"fx: {e}", file=sys.stderr)
        return 1
    return 0
