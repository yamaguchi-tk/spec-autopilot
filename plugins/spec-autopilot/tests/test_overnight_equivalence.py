"""overnight.py の cmd_await・launch_errors・cmd_handoff・impl_name・cmd_rolled_back が、複雑度を下げる前の実装が返した値
（overnight_equivalence_expected.json）と同じ戻り値・出力・終了・書いたファイル・gh の呼び出しの列を返すことを、入口の関数から確かめる。
gh・時刻・signal は差し替える（実物の gh は打たない）。期待値は、複雑度を下げる前の overnight.py（着手の commit）で `record(module)` を回して書いた。"""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import time as real_time
from argparse import Namespace
from pathlib import Path
from types import SimpleNamespace

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import building  # noqa: E402
import overnight  # noqa: E402

EXPECTED_FILE = Path(__file__).with_name("overnight_equivalence_expected.json")
GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
T0 = 1000.0
IMPL, OPUS = "autopilot-implementer", "autopilot-implementer-opus"
DEFINED = {IMPL: ("claude-sonnet-5-5", "high"), OPUS: ("opus", "medium")}
FLAKE_LOG = "Error acquiring the state lock"
CMD = "./rollback.sh"
REVERT = "revert の PR をマージし、デプロイの完了を確かめる"

SPEC = """# t

## 要件
- R1: a
- R2: b

## 自走の範囲
- 範囲: マージ・デプロイ・QA まで
- デプロイの確かめ: {workflows}
- ロールバック: {rollback}

## 制約
- 予算: 60 分
{model}"""
TASKS = "# タスク\n\n- [x] T1: a [R1]\n- [ ] T2: b [R2]\n- [x] T3: c [R1, R2]\n"
TASKS_ALL_DONE = "# タスク\n\n- [x] T1: a [R1]\n"


class World:
    """tmp の下の git repo と、その中の spec のディレクトリ（spec.md・tasks.md・state.json）。"""

    def __init__(self, tmp):
        self.tmp = tmp
        self.repo = tmp / "repo"
        self.repo.mkdir(parents=True)
        self.d = self.repo / "docs" / "specs" / "x"
        self.d.mkdir(parents=True)
        self.config = tmp / "config"
        self.shas = {}
        self.git("init", "-q")
        self.commit("c0", {"README.md": "r\n"})

    def git(self, *args):
        return subprocess.run([*GIT, *args], cwd=self.repo, check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, label, files):
        for name, text in files.items():
            (self.repo / name).parent.mkdir(parents=True, exist_ok=True)
            (self.repo / name).write_text(text, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", label)
        self.shas[label] = self.git("rev-parse", "HEAD")
        return self.shas[label]

    def spec(self, workflows="Deploy、Smoke", rollback=REVERT, model=""):
        (self.d / "spec.md").write_text(SPEC.format(workflows=workflows, rollback=rollback, model=model), encoding="utf-8")

    def launch(self, agent, model="claude-sonnet-5-5", effort="high", n=1, ts="2026-01-01T00:00:00Z", session="s1", log="ok"):
        sub = self.config / "projects" / "p" / session / "subagents"
        sub.mkdir(parents=True, exist_ok=True)
        (sub / f"agent-a{n}.meta.json").write_text(json.dumps({"agentType": f"spec-autopilot:{agent}"}), encoding="utf-8")
        row = {"type": "assistant", "timestamp": ts, "message": {"model": model}}
        if effort is not None:
            row["effort"] = effort
        rows = {"ok": [{"type": "user", "timestamp": ts, "message": {}}, row],
                "text": None, "no_model": [{"type": "user", "timestamp": ts, "message": {}},
                                           {"type": "assistant", "timestamp": ts, "message": {}}]}[log]
        if rows is not None:
            (sub / f"agent-a{n}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        elif log == "text":
            (sub / f"agent-a{n}.jsonl").write_text("not json\n", encoding="utf-8")


class FakeTime:
    def __init__(self):
        self.now, self.sleeps = T0, []

    def time(self):
        return self.now

    def sleep(self, sec):
        self.sleeps.append(sec)
        self.now += sec

    def __getattr__(self, name):
        return getattr(real_time, name)


def gh_answers(table):
    """{引数を空白でつないだ文字列: [(code, out)]}。out は JSON にする。答えが残り 1 つなら繰り返す。無い引数は失敗。"""
    left = {k: list(v) for k, v in table.items()}
    calls = []

    def gh(*args, timeout=60):
        key = " ".join(args)
        calls.append(key)
        seq = left.get(key)
        if not seq:
            return 1, "", "fake gh: no answer"
        code, out = seq[0] if len(seq) == 1 else seq.pop(0)
        return code, out if isinstance(out, str) else json.dumps(out), ""
    return gh, calls


def ok(out):
    return [(0, out)]


def checks(*buckets, link=True):
    return ok([{"name": f"job{i}", "bucket": b, "link": f"https://github.com/o/r/actions/runs/{100 + i}/job/{9 + i}" if link else None}
               for i, b in enumerate(buckets)])


def runs(*rows):
    return ok([{"databaseId": 7 + i, "workflowName": w, "status": st, "conclusion": c} for i, (w, st, c) in enumerate(rows)])


CI_VIEW = "pr view 5 --json headRefOid,headRefName"
CI_CHECKS = "pr checks 5 --json name,bucket,link"
REVIEW_VIEW = "pr view 5 --json reviewDecision,headRefOid"
DEPLOY_LIST = "run list --commit m1 --limit 1000 --json databaseId,workflowName,workflowDatabaseId,status,conclusion,updatedAt"
ATTEMPT = "run view 100 --json attempt"
LOG_FAILED = "run view 100 --log-failed"


def ci(gh, **kw):
    return {"fn": "await", "args": {"kind": "ci", "pr": 5, "workflow": [], "interval": 1, "timeout_min": 1, **kw},
            "gh": {CI_VIEW: ok({"headRefOid": "h1", "headRefName": "b1"}), **gh}}


def deploy(gh, spec=None, **kw):
    return {"fn": "await", "args": {"kind": "deploy", "pr": None, "workflow": [], "interval": 1, "timeout_min": 1, **kw},
            "gh": gh, "spec": spec or {}, "state": {"merges": [{"sha": "m1", "at": 1}]}}


def awaiting(kind="ci", **kw):
    return {"fn": "await", "args": {"kind": kind, "pr": None, "workflow": [], "interval": 1, "timeout_min": 1, **kw}, "gh": {}}


def review(decision, **kw):
    return {**awaiting("review", pr=5, **kw), "gh": {REVIEW_VIEW: ok({"reviewDecision": decision})}}


def good_world(w, tasks=TASKS, base="c0", reqs=("R1",), launch=(), **extra):
    """最後の dispatch が開いていて、実装役の commit（c1）が 1 つあり、実装役が定義どおりに起動された世界。
    launch は起動の記録の差し替え（None なら起動の記録を書かない）。"""
    w.commit("c1", {"src.py": "x = 1\n"})
    if launch is not None:
        w.launch(IMPL, **dict(launch))
    (w.d / "tasks.md").write_text(tasks, encoding="utf-8")
    disp = {"base": w.shas.get(base, base), "tasks": ["T1"], "reqs": list(reqs), "agent": IMPL, "at": 0, "session": "s1"}
    return {"dispatches": [disp], **extra}


def tweak(setup, **changes):
    """setup の最後の dispatch の項目を差し替える。"""
    def build(w):
        st = setup(w)
        st["dispatches"][-1].update(changes)
        return st
    return build


def handoff(setup, tasks=("T1",)):
    return {"fn": "handoff", "args": {"task": list(tasks)}, "setup": setup}


def closed_world(w, tip="c1", **kw):
    st = good_world(w, **kw)
    st["handoffs"] = [{"tip": w.shas.get(tip, tip), "tasks": ["T1"], "dispatch": 0, "at": 5}]
    return st


def with_commit(setup, label, files):
    def build(w):
        st = setup(w)
        w.commit(label, files)
        return st
    return build


def dirty_last(setup):
    def build(w):
        st = setup(w)
        (w.repo / "dirty.py").write_text("x\n", encoding="utf-8")
        return st
    return build


def second_dispatch(w):
    """最初の dispatch は閉じていて、2 つ目が開いている。"""
    st = good_world(w)
    first = {**st["dispatches"][0], "base": w.shas["c0"]}
    st["dispatches"] = [first, {**first, "base": w.shas["c1"]}]
    st["handoffs"] = [{"tip": "x", "dispatch": 0, "at": 5}]
    w.commit("c2", {"src2.py": "y = 1\n"})
    return st


INPUT_ROWS = "| 入力の種類 | 例 | 期待 | 今の結果 | テスト |\n|---|---|---|---|---|\n| a | b | c | fail | {test} |\n| e | f | g | pass | {test} |\n"


def inputs_world(test, closed=False):
    def build(w):
        w.commit("t0", {"tests/t.py": "def test_a():\n    pass\n"})
        st = (closed_world if closed else good_world)(w, reviews=[{"high": ["R1"], "at": 1}])
        if test is not None:
            (w.d / "inputs").mkdir()
            (w.d / "inputs" / "R1.md").write_text(INPUT_ROWS.format(test=test), encoding="utf-8")
        return st
    return build


def rolled(setup=None, reason="戻した", evidence="ev.txt", **kw):
    return {"fn": "rolled_back", "args": {"reason": reason, "evidence": evidence}, "setup": setup, **kw}


def write_evidence(w, text, mtime=5000.0):
    p = w.tmp / "ev.txt"
    p.write_text(text, encoding="utf-8")
    os.utime(p, (mtime, mtime))
    return str(p)


def rb_world(text=f"$ {CMD}\nreverted\n", mtime=5000.0, recorded=None, **state):
    def build(w):
        w.spec(rollback=f"コマンド: {CMD}")
        path = write_evidence(w, text, mtime)
        done = [{"reason": "r", "evidence": path, "mtime": recorded, "at": 1}] if recorded is not None else []
        return {"merges": [{"at": 100.0, "sha": "m1"}], "rolled_back": done, **state}
    return build


def launched(*launches, env=None, **dispatch):
    """launches は [(agent, w.launch の引数)]。dispatch は launch_errors に渡す記録の差し替え。"""
    args = {"agent": IMPL, "session": "s1", "at": 0, **dispatch}
    return {"fn": "launch_errors", "args": args, "env": env or {},
            "setup": lambda w: [w.launch(a, n=i + 1, **k) for i, (a, k) in enumerate(launches)] and {}}


def impl(tasks, tasks_md=TASKS, model="", **state):
    return {"fn": "impl_name", "args": {"tasks": tasks}, "tasks": tasks_md, "model": model, "state": state}


def raises(req, n):
    return [{"role": "impl", "req": req, "reason": "r", "at": i} for i in range(n)]


def parked(*reqs):
    return [{"kind": "other", "req": q, "merges": 0, "at": 1} for q in reqs]


FABLE = "autopilot-implementer-fable"
FABLE_TRIED = {"dispatches": [{"agent": FABLE, "reqs": ["R1"], "at": 1}], "fails": {"R1": [{"at": 2}]}}
UNCHECKED = "# タスク\n\n- [ ] T1: a [R1]\n"
OPUS_RUN = (OPUS, {"model": "opus", "effort": "medium"})
SUCCESS_DEPLOY = {"kind": "deploy", "sha": "m1", "result": "success", "at": 6000.0}
SMOKE_FAIL = [{"at": 6000.0, "smoke": "fail"}]
CASES = {
    # --- cmd_await ---
    "await_relative_dir": awaiting(dir="rel/path"),
    "await_not_building": {**awaiting(), "state": {"phase": "discovery"}},
    "await_done_phase": {**awaiting(), "state": {"phase": "done"}},
    "await_ci_without_pr": awaiting("ci"),
    "await_review_without_pr": awaiting("review"),
    "await_ci_head_unreadable_raises": {**ci({}), "gh": {}},
    "await_ci_success": ci({CI_CHECKS: checks("pass", "skipping")}),
    "await_ci_pending_then_success": ci({CI_CHECKS: [*checks("pending"), *checks("pass")]}),
    "await_ci_failure_second_attempt": ci({CI_CHECKS: checks("fail"), ATTEMPT: ok({"attempt": 2})}),
    "await_ci_failure_attempt_unreadable": ci({CI_CHECKS: checks("fail")}),
    "await_ci_failure_without_run_id": ci({CI_CHECKS: checks("fail", link=False)}),
    "await_ci_flake": ci({CI_CHECKS: checks("fail"), ATTEMPT: ok({"attempt": 1}), LOG_FAILED: ok(f"x {FLAKE_LOG} y")}),
    "await_ci_first_attempt_but_not_flake": ci({CI_CHECKS: checks("fail"), ATTEMPT: ok({"attempt": 1}), LOG_FAILED: ok("boom")}),
    "await_ci_flake_and_real_failure": ci({CI_CHECKS: checks("fail", "fail"), ATTEMPT: ok({"attempt": 1}), LOG_FAILED: ok(FLAKE_LOG),
                                           "run view 101 --json attempt": ok({"attempt": 2})}),
    "await_ci_timeout_pending": ci({CI_CHECKS: checks("pending", "pass")}, timeout_min=0.01),
    "await_ci_timeout_no_runs": ci({CI_CHECKS: ok([])}, timeout_min=0.01),
    "await_ci_only_skips_is_not_success": ci({CI_CHECKS: checks("skipping")}, timeout_min=0.01),
    "await_ci_checks_unreadable_is_error": ci({CI_CHECKS: ok("not json")}),
    "await_ci_default_timeout": ci({CI_CHECKS: checks("pass")}, timeout_min=None),
    "await_ci_cut_awaits_log_gets_newline": {**ci({CI_CHECKS: checks("pass")}), "awaits": '{"kind": "ci"}'},
    "await_ci_complete_awaits_log_kept": {**ci({CI_CHECKS: checks("pass")}), "awaits": '{"kind": "ci"}\n'},
    "await_review_approved": review("APPROVED"),
    "await_review_changes_requested": review("CHANGES_REQUESTED"),
    "await_review_pending_then_timeout": review("REVIEW_REQUIRED", timeout_min=0.01),
    "await_review_not_required": review(None),
    "await_review_other_decision_not_required": review("DISMISSED"),
    "await_deploy_no_merges": {**awaiting("deploy"), "state": {}},
    "await_deploy_merge_without_sha": {**awaiting("deploy"), "state": {"merges": [{"at": 1}]}},
    "await_deploy_with_workflow": deploy({}, workflow=["Deploy"]),
    "await_deploy_spec_changed": {**deploy({}), "state": {"merges": [{"sha": "m1", "at": 1}], "spec_sha256": "stale"}},
    "await_deploy_no_workflows": deploy({}, spec={"workflows": ""}),
    "await_deploy_success": deploy({DEPLOY_LIST: runs(("Deploy", "completed", "success"), ("Smoke", "completed", "success"), ("Other", "completed", "failure"))}),
    "await_deploy_missing_workflow_times_out": deploy({DEPLOY_LIST: runs(("Deploy", "completed", "success"))}, timeout_min=0.01),
    "await_deploy_failure": deploy({DEPLOY_LIST: runs(("Deploy", "completed", "failure"), ("Smoke", "in_progress", None)),
                                    "run view 7 --json attempt": ok({"attempt": 3})}),
    "await_deploy_flake": deploy({DEPLOY_LIST: runs(("Deploy", "completed", "failure"), ("Smoke", "completed", "success")),
                                  "run view 7 --json attempt": ok({"attempt": 1}), "run view 7 --log-failed": ok(FLAKE_LOG)}),
    "await_deploy_list_fails_is_error": deploy({}),
    # --- launch_errors ---
    "launch_no_name": launched(agent=None),
    "launch_unknown_session": launched(session=None, env={"CLAUDE_CODE_SESSION_ID": None}),
    "launch_session_from_env": launched((IMPL, {}), session=None),
    "launch_bad_session_form": launched(session="-x"),
    "launch_no_record": launched(),
    "launch_other_agent_only_is_ignored": launched(("other", {})),
    "launch_ok": launched((IMPL, {})),
    "launch_wrong_tier": launched(OPUS_RUN),
    "launch_wrong_tier_and_right": launched(OPUS_RUN, (IMPL, {})),
    "launch_model_differs": launched((IMPL, {"model": "claude-opus-5-5"})),
    "launch_effort_differs": launched((IMPL, {"effort": "xhigh"})),
    "launch_effort_missing": launched((IMPL, {"effort": None})),
    "launch_model_and_effort_differ": launched((IMPL, {"model": "claude-haiku-5-1", "effort": "low"})),
    "launch_two_launches_one_bad": launched((IMPL, {}), (IMPL, {"model": "claude-opus-5-5"})),
    "launch_alias_model_matches": launched((OPUS, {"model": "claude-opus-5-5", "effort": "medium"}), agent=OPUS),
    "launch_unreadable_transcript": launched((IMPL, {"log": "text"})),
    "launch_transcript_without_model": launched((IMPL, {"log": "no_model"})),
    "launch_unreadable_and_wrong_tier": launched((IMPL, {"log": "text"}), OPUS_RUN),
    "launch_before_dispatch_is_ignored": launched((IMPL, {}), at=4102444800),
    "launch_missing_at_counts_from_zero": launched((IMPL, {}), at=None),
    # --- cmd_handoff ---
    "handoff_not_building": handoff(lambda w: {"phase": "discovery"}),
    "handoff_no_dispatches": handoff(lambda w: {}),
    "handoff_open_ok": handoff(good_world),
    "handoff_open_ok_last_task_closes": handoff(lambda w: good_world(w, tasks=TASKS_ALL_DONE)),
    "handoff_open_task_not_dispatched": handoff(good_world, tasks=("T1", "T9")),
    "handoff_open_task_not_checked": handoff(lambda w: good_world(w, tasks=UNCHECKED)),
    "handoff_open_base_not_ancestor": handoff(lambda w: good_world(w, base="d" * 40)),
    "handoff_open_base_none": handoff(tweak(good_world, base=None)),
    "handoff_open_no_new_commit": handoff(lambda w: good_world(w, base="c1")),
    "handoff_open_not_launched": handoff(lambda w: good_world(w, launch=None)),
    "handoff_open_model_differs": handoff(lambda w: good_world(w, launch={"model": "claude-opus-5-5"})),
    "handoff_open_dirty_code": handoff(dirty_last(good_world)),
    "handoff_open_no_agent_in_record": handoff(tweak(good_world, agent=None)),
    "handoff_open_inputs_missing_table": handoff(inputs_world(None)),
    "handoff_open_inputs_free_test": handoff(inputs_world("-")),
    "handoff_open_inputs_good_test": handoff(inputs_world("tests/t.py::test_a")),
    "handoff_open_inputs_unknown_test": handoff(inputs_world("tests/t.py::test_zz")),
    "handoff_open_second_dispatch_after_closed": handoff(second_dispatch),
    "handoff_closed_same_tip": handoff(closed_world),
    "handoff_closed_same_tip_last_task": handoff(lambda w: closed_world(w, tasks=TASKS_ALL_DONE)),
    "handoff_closed_same_tip_task_not_dispatched": handoff(closed_world, tasks=("T1", "T9")),
    "handoff_closed_same_tip_unchecked": handoff(lambda w: closed_world(w, tasks=UNCHECKED)),
    "handoff_closed_same_tip_inputs_missing": handoff(inputs_world(None, closed=True)),
    "handoff_closed_head_moved_by_main_code": handoff(with_commit(closed_world, "c2", {"src.py": "x = 2\n"})),
    "handoff_closed_head_moved_spec_only": handoff(with_commit(closed_world, "c2", {"docs/specs/x/notes.md": "n\n"})),
    "handoff_closed_head_moved_empty_commit": handoff(with_commit(closed_world, "c2", {})),
    "handoff_closed_tip_unreadable": handoff(lambda w: closed_world(w, tip="e" * 40)),
    "handoff_closed_head_moved_dirty": handoff(dirty_last(with_commit(closed_world, "c2", {}))),
    "handoff_closed_head_moved_inputs_missing": handoff(with_commit(inputs_world(None, closed=True), "c2", {})),
    "handoff_session_from_env": handoff(tweak(good_world, session=None)),
    # --- cmd_rolled_back ---
    "rolled_not_building": rolled(lambda w: {"phase": "discovery"}),
    "rolled_empty_reason": rolled(rb_world(), reason="  "),
    "rolled_spec_changed": rolled(rb_world(spec_sha256="stale")),
    "rolled_revert_declaration": rolled(lambda w: write_evidence(w, "$ x\ny\n") and {}),
    "rolled_evidence_missing": rolled(rb_world(), evidence="nope.txt"),
    "rolled_evidence_without_command_line": rolled(rb_world(text="$ other\nout\n")),
    "rolled_command_without_output": rolled(rb_world(text=f"$ {CMD}\n\n  \n")),
    "rolled_command_twice_second_has_output": rolled(rb_world(text=f"$ {CMD}\n$ {CMD}\nout\n")),
    "rolled_ok": rolled(rb_world()),
    "rolled_ok_no_merges": rolled(rb_world(merges=[])),
    "rolled_old_evidence_before_merge": rolled(rb_world(mtime=50.0)),
    "rolled_same_mtime_as_merge": rolled(rb_world(mtime=100.0)),
    "rolled_before_deploy": rolled(rb_world(), awaits=json.dumps(SUCCESS_DEPLOY) + "\n"),
    "rolled_after_deploy": rolled(rb_world(mtime=7000.0), awaits=json.dumps(SUCCESS_DEPLOY) + "\n"),
    "rolled_before_smoke_fail": rolled(rb_world(qa_runs=SMOKE_FAIL)),
    "rolled_after_smoke_fail": rolled(rb_world(mtime=7000.0, qa_runs=SMOKE_FAIL)),
    "rolled_smoke_pass_is_not_a_floor": rolled(rb_world(qa_runs=[{"at": 6000.0, "smoke": "pass"}])),
    "rolled_smoke_unknown_floor": rolled(rb_world(qa_runs=[{"at": 6000.0, "smoke": "unknown"}])),
    "rolled_already_recorded": rolled(rb_world(recorded=5000.0)),
    "rolled_same_evidence_new_mtime": rolled(rb_world(recorded=4999.0)),
    "rolled_other_evidence_recorded": rolled(rb_world(rolled_back=[{"reason": "r", "evidence": "/else", "mtime": 5000.0, "at": 1}])),
    # --- impl_name ---
    "impl_task_missing": impl(["T9"]),
    "impl_one_missing_one_present": impl(["T1", "T9"]),
    "impl_no_tasks_md": impl(["T1"], tasks_md=None),
    "impl_default": impl(["T1"]),
    "impl_two_reqs": impl(["T3"]),
    "impl_two_tasks_union": impl(["T1", "T2"]),
    "impl_task_without_reqs": impl(["T5"], tasks_md="# タスク\n\n- [ ] T5: x [ ]\n"),
    **{f"impl_{n}_raises": impl(["T1"], raises=raises("R1", n)) for n in range(1, 8)},
    "impl_past_and_parked": impl(["T1"], raises=raises("R1", 7), parked=parked("R1")),
    "impl_past_parked_other_req_still_waits": impl(["T1"], raises=raises("R1", 7), parked=parked("R2")),
    "impl_one_past_one_left": impl(["T3"], raises=raises("R1", 7)),
    "impl_one_past_one_left_past_parked": impl(["T3"], raises=raises("R1", 7), parked=parked("R1")),
    "impl_both_past_one_parked": impl(["T3"], raises=raises("R1", 7) + raises("R2", 7), parked=parked("R1")),
    "impl_both_past_both_parked": impl(["T3"], raises=raises("R1", 7) + raises("R2", 7), parked=parked("R1", "R2")),
    "impl_raise_of_review_role_ignored": impl(["T1"], raises=[{"role": "review", "req": "R1", "at": 1}]),
    "impl_raise_of_other_req_ignored": impl(["T1"], raises=raises("R2", 2)),
    "impl_fable_tried_and_failed_after": impl(["T1"], **FABLE_TRIED),
    "impl_fable_fail_before_dispatch": impl(["T1"], dispatches=[{"agent": FABLE, "reqs": ["R1"], "at": 5}], fails={"R1": [{"at": 2}]}),
    "impl_fable_tried_no_fails": impl(["T1"], dispatches=[{"agent": FABLE, "reqs": ["R1"], "at": 1}]),
    "impl_other_agent_dispatch_with_fails": impl(["T1"], dispatches=[{"agent": IMPL, "reqs": ["R1"], "at": 1}], fails={"R1": [{"at": 2}]}),
    "impl_fable_dispatch_without_reqs": impl(["T1"], dispatches=[{"agent": FABLE, "at": 1}], fails={"R1": [{"at": 2}]}),
    "impl_fable_tried_one_of_two": impl(["T3"], **FABLE_TRIED),
    "impl_fable_tried_and_parked": impl(["T1"], parked=parked("R1"), **FABLE_TRIED),
    "impl_model_section_starts_at_opus": impl(["T1"], model="\n## モデル\n- 実装: opus-medium\n"),
    "impl_model_section_fable_start": impl(["T1"], model="\n## モデル\n- 実装: fable\n", raises=raises("R1", 1)),
    # spec.md の読みと Fable で試した要件の計算の順（どちらが先に落ちるかで、例外の型が変わる）
    "impl_no_spec_fable_dispatch_without_at_raises": {**impl(["T1"], dispatches=[{"agent": FABLE, "reqs": ["R1"]}], fails={"R1": [{"at": 2}]}), "no_spec": True},
    "impl_spec_fable_dispatch_without_at_raises": impl(["T1"], dispatches=[{"agent": FABLE, "reqs": ["R1"]}], fails={"R1": [{"at": 2}]}),
    "impl_no_spec_no_fable_dispatch_raises": {**impl(["T1"]), "no_spec": True},
}


def normalize(world, value):
    text = json.dumps(value, ensure_ascii=False, sort_keys=True)
    for label, sha in world.shas.items():
        text = text.replace(sha, f"<{label}>").replace(sha[:8], f"<{label}:8>")
    for root in {str(world.tmp), str(world.tmp.resolve())}:
        text = text.replace(root, "<TMP>")
    return json.loads(text)


def execute(mod, name, case, tmp):
    """case を mod の関数で 1 本回し、戻り値・出力・終了・書いたファイル・gh の呼び出しを辞書で返す。"""
    w = World(tmp.resolve())
    d = w.d
    w.spec(**case.get("spec", {}), model=case.get("model", ""))
    if case.get("tasks", TASKS) is not None:
        (d / "tasks.md").write_text(case.get("tasks", TASKS), encoding="utf-8")
    if "awaits" in case:
        (d / "awaits.jsonl").write_text(case["awaits"], encoding="utf-8")
    extra = {**(case.get("state") or {}), **((case["setup"](w) if case.get("setup") else None) or {})}
    state = {"phase": "building", "spec_sha256": building.sha(d), "approved_at": 0, **extra}  # setup が spec を書き換えても、承認した中身として数える
    (d / "state.json").write_text(json.dumps(state), encoding="utf-8")
    if case.get("no_spec"):
        (d / "spec.md").unlink()
    clock = FakeTime()
    gh, calls = gh_answers(case.get("gh", {}))
    snapshot = {}

    def spy(*args, **kw):
        f = d / overnight.AWAIT_FILE  # gh を打つたびに、待ちのファイルの今の中身を控える（最後の控えを残す）
        body = json.loads(f.read_text(encoding="utf-8")) if f.exists() else None
        if body:
            body["pid"] = "PID"
        snapshot["last"] = body
        return gh(*args, **kw)

    env = {"CLAUDE_CONFIG_DIR": str(w.config), "CLAUDE_CODE_SESSION_ID": "s1", **case.get("env", {})}
    out, result = io.StringIO(), {}
    with pytest.MonkeyPatch.context() as mp:
        for k, v in env.items():
            mp.delenv(k, raising=False) if v is None else mp.setenv(k, v)
        mp.setattr(mod, "gh", spy)
        mp.setattr(mod, "time", clock)
        mp.setattr(mod, "signal", SimpleNamespace(SIGTERM=15, signal=lambda *a: None))
        mp.setattr(mod, "defined", lambda n: DEFINED.get(n, (None, None)))
        a = dict(case.get("args", {}))
        a.setdefault("dir", str(d))
        if case["fn"] == "rolled_back":
            a["evidence"] = str(w.tmp / a["evidence"])
        try:
            with contextlib.redirect_stdout(out):
                if case["fn"] == "launch_errors":
                    result["ret"] = mod.launch_errors(a)
                elif case["fn"] == "impl_name":
                    result["ret"] = mod.impl_name(d, json.loads((d / "state.json").read_text(encoding="utf-8")), a["tasks"])
                else:
                    result["ret"] = getattr(mod, "cmd_" + case["fn"])(Namespace(**a))
        except SystemExit as e:
            result["exit"] = e.code
        except Exception as e:
            result["raised"] = f"{type(e).__name__}: {e}".replace(",headRefName", "")
    result["stdout"] = out.getvalue()
    result["gh"] = [c.replace(",headRefName", "") for c in calls]  # R6 で足した引数は、分ける前の呼び出しに戻して比べる
    result["sleeps"] = clock.sleeps
    result["await_file_at_last_gh"] = snapshot.get("last")
    result["await_file_left"] = (d / overnight.AWAIT_FILE).exists()
    saved = json.loads((d / "state.json").read_text(encoding="utf-8"))
    saved.pop("last_active_at", None)
    result["state"] = saved
    log = d / "awaits.jsonl"
    result["awaits"] = log.read_text(encoding="utf-8").replace(', "head_branch": "b1"', "") if log.exists() else None  # R6 で足した鍵は、今までの記録の値ではないので外して比べる
    return normalize(w, result)


def record(mod):
    """複雑度を下げる前の overnight.py（着手の commit）で回して、期待値の辞書を作る。"""
    with tempfile.TemporaryDirectory() as t:
        return {n: execute(mod, n, c, Path(t) / n) for n, c in CASES.items()}


EXPECTED = json.loads(EXPECTED_FILE.read_text(encoding="utf-8")) if EXPECTED_FILE.exists() else {}


@pytest.mark.parametrize("name", list(CASES))
def test_overnight_returns_what_it_returned_before_the_split(tmp_path, name):
    assert execute(overnight, name, CASES[name], tmp_path) == EXPECTED[name]


def test_every_case_has_a_recorded_value():
    assert set(EXPECTED) == set(CASES)
