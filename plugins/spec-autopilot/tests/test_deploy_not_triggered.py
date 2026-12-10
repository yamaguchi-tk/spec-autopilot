"""デプロイの workflow がその commit で起動しなかったとき、待ち続けずに「起動しなかった」と記録する（spec 2026-12-10-deploy-not-triggered）。"""
import json
import time
from datetime import datetime, timedelta, timezone

import pytest

from test_autopilot import init_spec, make_done, repo, run, user_says  # noqa: F401（repo は fixture）
from test_deploy_failure import prod_line
from test_overnight import FULL, awaits, gh, git_head, merged_pr, night, scoped  # noqa: F401（gh は fixture）

NOT_STARTED = "起動しなかった"


def two_workflow_spec(repo, **rows):
    """`- デプロイの確かめ: deploy、other` の、デプロイ後の要件が無い spec（done にしてある）。"""
    d = init_spec(repo)
    (d / "spec.md").write_text(scoped(FULL, **{"デプロイの確かめ": "deploy、other", **rows}), encoding="utf-8")
    user_says(repo)
    assert run(repo, "approve", str(d), "--by", "OK").returncode == 0
    make_done(repo, d)
    return d


def merge(repo, gh, d, pr=7, sha="m1", minutes_ago=11):
    """PR をマージした記録を足し、その時刻を minutes_ago 分前に書き換える。"""
    gh.answers("pr view", [merged_pr(git_head(repo), sha)])
    assert night(repo, "merged", str(d), "--pr", str(pr)).returncode == 0
    f = d / "state.json"
    s = json.loads(f.read_text(encoding="utf-8"))
    s["merges"][-1]["at"] = time.time() - minutes_ago * 60
    f.write_text(json.dumps(s), encoding="utf-8")


def gh_run(name, status="completed", conclusion="success", ended_min_ago=6, **extra):
    updated = (datetime.now(timezone.utc) - timedelta(minutes=ended_min_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"databaseId": abs(hash(name)) % 1000, "workflowName": name, "status": status,
            "conclusion": conclusion if status == "completed" else None, "updatedAt": updated, **extra}


def await_deploy(repo, gh, d, runs, timeout_min="0"):
    gh.answers("run list", [{"out": runs}])
    gh.answers("run view", [{"out": {"attempt": 2}}])
    return night(repo, "await", str(d), "--kind", "deploy", "--interval", "0", "--timeout-min", timeout_min)


def test_a_workflow_with_no_run_is_not_started_and_the_others_passing_is_a_success(repo, gh):
    d = two_workflow_spec(repo)
    merge(repo, gh, d)
    r = await_deploy(repo, gh, d, [gh_run("deploy", ended_min_ago=6)])
    assert r.returncode == 0, r.stdout + r.stderr
    assert f"other: {NOT_STARTED}" in r.stdout
    last = awaits(d)[-1]
    assert last["result"] == "success" and last["not_started"] == ["other"], last


def test_every_workflow_not_started_is_a_success_and_the_report_says_so(repo, gh):
    d = two_workflow_spec(repo)
    merge(repo, gh, d)
    r = await_deploy(repo, gh, d, [])  # その commit の run が 0 本なら、5 分の条件は無く 10 分だけで決まる
    assert r.returncode == 0, r.stdout + r.stderr
    assert f"deploy: {NOT_STARTED}" in r.stdout and f"other: {NOT_STARTED}" in r.stdout
    assert awaits(d)[-1]["not_started"] == ["deploy", "other"]
    assert "デプロイは起動しなかった（この commit の run が無い）" in prod_line(night(repo, "report", str(d)).stdout)


@pytest.mark.parametrize("merged_min_ago, runs", [
    (9, []),  # マージから 10 分たたない
    (11, [gh_run("ci", "in_progress")]),  # ほかの workflow の run が走っている
    (11, [gh_run("ci", ended_min_ago=1)]),  # ほかの workflow の run が 1 分前に終わった（5 分たたない）
    (11, [{**gh_run("ci"), "updatedAt": None}]),  # 終わりの時刻が読めない run
    (11, [gh_run("deploy", "in_progress")]),  # 並べた workflow が走っている
], ids=["merge-under-10-min", "other-run-in-progress", "other-run-ended-1-min-ago", "end-time-unreadable", "listed-run-in-progress"])
def test_a_workflow_with_no_run_is_still_waited_for_before_the_condition_holds(repo, gh, merged_min_ago, runs):
    d = two_workflow_spec(repo)
    merge(repo, gh, d, minutes_ago=merged_min_ago)
    r = await_deploy(repo, gh, d, runs + [gh_run("deploy", ended_min_ago=6)] if not any(x["workflowName"] == "deploy" for x in runs) else runs)
    assert r.returncode == 2, r.stdout + r.stderr
    assert awaits(d)[-1]["result"] == "timeout"


def test_a_failed_run_still_fails_while_another_workflow_has_no_run(repo, gh):
    d = two_workflow_spec(repo)
    merge(repo, gh, d)
    r = await_deploy(repo, gh, d, [gh_run("deploy", conclusion="failure")])
    assert r.returncode == 1, r.stdout + r.stderr
    last = awaits(d)[-1]
    assert last["result"] == "failure" and last["failed"] == ["deploy"], last


def test_a_deploy_started_by_a_command_waits_for_a_workflow_with_no_run(repo, gh):
    d = two_workflow_spec(repo, **{"デプロイの起動": "コマンド: make deploy"})
    merge(repo, gh, d)
    r = await_deploy(repo, gh, d, [gh_run("deploy")])
    assert r.returncode == 2, r.stdout + r.stderr


@pytest.mark.parametrize("failed_field, expected", [
    (["other"], 2),  # 前のマージで other が落ちたまま
    (None, 2),  # 欄の無い古い記録は failure のままとみなす
    (["deploy"], 0),  # 前のマージで落ちたのは deploy だけで、今は通った。other は落ちていない
], ids=["other-failed-before", "old-record-without-field", "other-did-not-fail-before"])
def test_a_workflow_that_failed_in_an_earlier_merge_is_waited_for_not_counted_as_not_started(repo, gh, failed_field, expected):
    d = two_workflow_spec(repo)
    merge(repo, gh, d, 7, "m1", minutes_ago=30)
    assert await_deploy(repo, gh, d, [gh_run("deploy", conclusion="failure")]).returncode == 1
    f = d / "awaits.jsonl"
    rec = json.loads(f.read_text(encoding="utf-8").splitlines()[-1])
    if failed_field is None:
        rec.pop("failed")
    else:
        rec["failed"] = failed_field
    f.write_text(json.dumps(rec) + "\n", encoding="utf-8")
    merge(repo, gh, d, 8, "m2")
    r = await_deploy(repo, gh, d, [gh_run("deploy")])
    assert r.returncode == expected, r.stdout + r.stderr


def test_a_workflow_that_failed_then_passed_in_later_merges_is_not_started_when_it_has_no_run_in_the_latest_merge(repo, gh):
    d = two_workflow_spec(repo)
    merge(repo, gh, d, 7, "m1", minutes_ago=30)
    r1 = await_deploy(repo, gh, d, [gh_run("deploy"), gh_run("other", conclusion="failure")])
    assert r1.returncode == 1, r1.stdout + r1.stderr
    merge(repo, gh, d, 8, "m2", minutes_ago=20)
    r2 = await_deploy(repo, gh, d, [gh_run("deploy"), gh_run("other")])
    assert r2.returncode == 0, r2.stdout + r2.stderr
    merge(repo, gh, d, 9, "m3", minutes_ago=11)
    r3 = await_deploy(repo, gh, d, [gh_run("deploy")])
    assert r3.returncode == 0, r3.stdout + r3.stderr
    assert f"other: {NOT_STARTED}" in r3.stdout
    last = awaits(d)[-1]
    assert last["result"] == "success" and last["not_started"] == ["other"], last


@pytest.mark.parametrize("bad", ["{broken", "[1, 2]", '{"result": "success"}'], ids=["cut-off-json", "not-an-object", "no-at-field"])
def test_an_unreadable_awaits_line_stops_the_await_naming_the_line_instead_of_waiting_silently(repo, gh, bad):
    d = two_workflow_spec(repo)
    merge(repo, gh, d, 7, "m1", minutes_ago=30)
    assert await_deploy(repo, gh, d, [gh_run("deploy"), gh_run("other")]).returncode == 0
    with (d / "awaits.jsonl").open("a", encoding="utf-8") as f:
        f.write(bad + "\n")
    merge(repo, gh, d, 8, "m2")
    r = await_deploy(repo, gh, d, [gh_run("deploy")])
    assert r.returncode not in (0, 2), r.stdout + r.stderr
    assert "awaits.jsonl:2" in r.stdout + r.stderr, r.stdout + r.stderr


def test_an_unreadable_awaits_line_names_the_line_but_does_not_stop_the_await_of_a_rollback_merge(repo, gh):
    d = two_workflow_spec(repo)
    merge(repo, gh, d, 7, "m1", minutes_ago=30)
    assert await_deploy(repo, gh, d, [gh_run("deploy"), gh_run("other")]).returncode == 0
    with (d / "awaits.jsonl").open("a", encoding="utf-8") as f:
        f.write("{broken\n")
    merge(repo, gh, d, 8, "m2")
    f = d / "state.json"
    s = json.loads(f.read_text(encoding="utf-8"))
    s["merges"][-1]["rollback"] = True
    f.write_text(json.dumps(s), encoding="utf-8")
    r = await_deploy(repo, gh, d, [gh_run("deploy")])
    assert r.returncode == 2, r.stdout + r.stderr  # 全部を待つ（other は起動しなかったとしない）
    assert "awaits.jsonl:2" in r.stderr, r.stderr


def test_an_unreadable_awaits_line_does_not_stop_the_await_of_a_deploy_started_by_a_command(repo, gh):
    """起動がコマンドの spec は「起動しなかった」の判定を使わないので、待ちの記録の読めない行で止めず、今までどおり待つ（exit 2）。"""
    d = two_workflow_spec(repo, **{"デプロイの起動": "コマンド: make deploy"})
    merge(repo, gh, d, 7, "m1", minutes_ago=30)
    assert await_deploy(repo, gh, d, [gh_run("deploy"), gh_run("other")]).returncode == 0
    with (d / "awaits.jsonl").open("a", encoding="utf-8") as f:
        f.write("{broken\n")
    merge(repo, gh, d, 8, "m2", minutes_ago=9)
    r = await_deploy(repo, gh, d, [gh_run("deploy")])
    assert r.returncode == 2, r.stdout + r.stderr
