"""docs/specs/2026-12-18-deploy-qa-loop の R1・R2。マージで起動しなかったデプロイの workflow は、マージより前の既定のブランチの commit での最新の実行（skipped を除く）で決める。
成功なら進んで「起動しなかった」と実行の URL を出し、成功以外で終わっていれば rc 1、終わっていなければ rc 3。マージから 10 分たつまでと、マージの commit のほかの実行が終わるまでは rc 3。実行が 1 つも無い workflow は今までどおり rc 1。
「前の実行」に数えるのは、マージの commit を祖先に持つ commit の実行だけ（別のブランチの commit と、手元に無い commit は数えない）。"""
import json
import time

import pytest

from test_deploy_recovery import deployed, newer  # noqa: F401
from test_min_fixtures import commit, edit_state, git, head, out, repo, run, state, stop_hook  # noqa: F401（repo は fixture）
from test_min_qa import gh_dir, qa_repo, ran  # noqa: F401（qa_repo は fixture）

NOT_STARTED = "起動しなかった"


def set_rows(*rows):
    """rows: (workflow, status, conclusion, sha)。新しい順。実行ごとに別の URL（https://example.test/runs/<workflow>/<番号>）で、その一覧を返す。"""
    data = [{"name": w, "workflowName": w, "displayTitle": "x", "status": s, "conclusion": c, "headSha": sha, "event": "push",
             "url": f"https://example.test/runs/{w}/{i}", "databaseId": 100 + i} for i, (w, s, c, sha) in enumerate(rows)]
    (gh_dir() / "runs.json").write_text(json.dumps(data), encoding="utf-8")
    return [r["url"] for r in data]


def before(root, n):
    """マージの commit（今の main の先頭）より n 個前の commit（祖先）。"""
    return git(root, "rev-parse", f"HEAD~{n}")


def on_another_branch(root):
    """マージの commit を祖先に持たない、別のブランチの commit。main の先頭には戻しておく。"""
    git(root, "switch", "-q", "-c", "other", "HEAD~1")
    commit(root, {"other.txt": "別のブランチ\n"}, "別のブランチの commit")
    sha = head(root)
    git(root, "switch", "-q", "main")
    return sha


def qa(root, d):
    return run(root, "qa", str(d))


def assert_went_on(r, d, mark, *urls):
    assert r.returncode == 0 and ran(mark) == 1 and state(d)["phase"] == "done" and "ERROR" not in out(r), out(r)
    assert NOT_STARTED in out(r), out(r)
    for url in urls:
        assert url in out(r), out(r)


def assert_stopped(r, mark, *words):
    assert r.returncode == 1 and "ERROR" in out(r) and ran(mark) == 0, out(r)
    for w in words:
        assert w in out(r), out(r)


def test_r1_one_of_two_not_started_goes_on_to_qa_with_the_previous_success_named(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=11, deploy="deploy、smoke")
    urls = set_rows(("deploy", "completed", "success", sha), ("build", "completed", "success", sha), ("smoke", "completed", "success", before(qa_repo, 1)))
    assert_went_on(qa(qa_repo, d), d, mark, urls[2])


def test_r1_every_workflow_not_started_goes_on_when_each_previous_run_succeeded(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=11, deploy="deploy、smoke")
    urls = set_rows(("deploy", "completed", "success", before(qa_repo, 1)), ("smoke", "completed", "success", before(qa_repo, 2)))
    assert_went_on(qa(qa_repo, d), d, mark, *urls)


def test_r1_a_single_workflow_not_started_goes_on_with_the_previous_success(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=11)
    urls = set_rows(("deploy", "completed", "success", before(qa_repo, 2)))
    assert_went_on(qa(qa_repo, d), d, mark, urls[0])


@pytest.mark.parametrize("conclusion", ["failure", "cancelled", "timed_out"])
def test_r1_the_latest_previous_run_not_successful_stops_even_with_an_older_success(qa_repo, tmp_path, conclusion):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=11)
    urls = set_rows(("deploy", "completed", conclusion, before(qa_repo, 1)), ("deploy", "completed", "success", before(qa_repo, 2)))
    assert_stopped(qa(qa_repo, d), mark, "deploy", conclusion, urls[0])


def test_r1_one_failed_previous_run_stops_even_when_the_other_workflow_succeeded(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=11, deploy="deploy、smoke")
    urls = set_rows(("deploy", "completed", "success", before(qa_repo, 1)), ("smoke", "completed", "failure", before(qa_repo, 1)))
    assert_stopped(qa(qa_repo, d), mark, "smoke", "failure", urls[1])


@pytest.mark.parametrize("status", ["in_progress", "queued"])
def test_r1_the_latest_previous_run_not_finished_waits_with_rc_3(qa_repo, tmp_path, status):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=11)
    set_rows(("deploy", status, "", before(qa_repo, 1)), ("deploy", "completed", "success", before(qa_repo, 2)))
    r = qa(qa_repo, d)
    assert r.returncode == 3 and "待つ" in out(r) and "ERROR" not in out(r) and ran(mark) == 0, out(r)
    assert stop_hook(qa_repo)[1] is None


def test_r1_a_skipped_previous_run_is_passed_over_to_the_next_one(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=11)
    urls = set_rows(("deploy", "completed", "skipped", before(qa_repo, 1)), ("deploy", "completed", "success", before(qa_repo, 2)))
    assert_went_on(qa(qa_repo, d), d, mark, urls[1])


def test_r1_a_skipped_previous_run_is_passed_over_to_a_failure(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=11)
    urls = set_rows(("deploy", "completed", "skipped", before(qa_repo, 1)), ("deploy", "completed", "failure", before(qa_repo, 2)))
    assert_stopped(qa(qa_repo, d), mark, "failure", urls[1])


def test_r1_a_success_on_another_branch_is_not_a_previous_run(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=11)
    other = on_another_branch(qa_repo)
    urls = set_rows(("deploy", "completed", "success", other), ("deploy", "completed", "failure", before(qa_repo, 1)))
    assert_stopped(qa(qa_repo, d), mark, "failure", urls[1])


def test_r1_a_failure_on_another_branch_does_not_stop_the_previous_success(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=11)
    other = on_another_branch(qa_repo)
    urls = set_rows(("deploy", "completed", "failure", other), ("deploy", "completed", "success", before(qa_repo, 1)))
    assert_went_on(qa(qa_repo, d), d, mark, urls[1])


def test_r1_a_success_only_on_another_branch_is_the_same_as_no_previous_run(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=11)
    set_rows(("deploy", "completed", "success", on_another_branch(qa_repo)))
    assert_stopped(qa(qa_repo, d), mark, "始まっていない")


def test_r1_a_success_on_a_commit_missing_locally_is_not_a_previous_run(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=11)
    set_rows(("deploy", "completed", "success", "f" * 40))
    assert_stopped(qa(qa_repo, d), mark, "始まっていない")


def test_r2_before_ten_minutes_a_workflow_not_started_waits_even_with_a_previous_success(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=9)
    set_rows(("deploy", "completed", "success", before(qa_repo, 1)))
    r = qa(qa_repo, d)
    assert r.returncode == 3 and "待つ" in out(r) and "ERROR" not in out(r) and ran(mark) == 0, out(r)
    assert NOT_STARTED not in out(r)


def test_r2_the_same_rows_go_on_after_ten_minutes(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=9)
    urls = set_rows(("deploy", "completed", "success", before(qa_repo, 1)))
    assert qa(qa_repo, d).returncode == 3
    edit_state(d, merged={**state(d)["merged"], "at": time.time() - 11 * 60})
    assert_went_on(qa(qa_repo, d), d, mark, urls[0])


@pytest.mark.parametrize("status", ["in_progress", "queued"])
def test_r2_another_workflow_of_the_merge_commit_not_finished_waits_until_it_ends(qa_repo, tmp_path, status):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=60)
    set_rows(("build", status, "", sha), ("deploy", "completed", "success", before(qa_repo, 1)))
    r = qa(qa_repo, d)
    assert r.returncode == 3 and "待つ" in out(r) and "ERROR" not in out(r) and ran(mark) == 0, out(r)
    urls = set_rows(("build", "completed", "success", sha), ("deploy", "completed", "success", before(qa_repo, 1)))
    assert_went_on(qa(qa_repo, d), d, mark, urls[1])


def test_r2_a_workflow_with_no_run_at_all_stops_after_eleven_minutes_with_the_reason(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=11)
    set_rows()
    r = qa(qa_repo, d)
    assert_stopped(r, mark, "deploy", "始まっていない", "paths", "block")
    assert NOT_STARTED not in out(r)
    assert "wait" not in state(d)


def test_r2_a_workflow_with_no_run_at_all_waits_before_ten_minutes(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=9)
    set_rows()
    r = qa(qa_repo, d)
    assert r.returncode == 3 and "待つ" in out(r) and "ERROR" not in out(r) and ran(mark) == 0, out(r)
