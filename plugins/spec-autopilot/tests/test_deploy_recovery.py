"""docs/specs/2026-12-16-finish-without-nudges の 3 本目の PR の R1〜R4。デプロイが失敗しても、マージの commit を含む既定のブランチの commit での成功で QA へ進む。実行が始まらないまま 10 分を過ぎたら、待たずに理由と次にすることを出す。"""
import time

import pytest

from test_min_fixtures import commit, edit_state, git, head, out, repo, run, state, stop_hook  # repo は fixture
from test_min_qa import gh_dir, merged, qa_repo, ran, set_runs  # qa_repo は fixture


def deployed(qa_repo, tmp_path, minutes=0, **kw):
    """マージの commit が、手元の既定のブランチ（main）の先頭にある spec。(dir, 印, マージの commit)。minutes 分前にマージした記録にする。"""
    d, mark = merged(qa_repo, tmp_path, **kw)
    sha = head(qa_repo)
    (gh_dir() / "merge_oid").write_text(sha, encoding="utf-8")
    edit_state(d, merged={**state(d)["merged"], "at": time.time() - minutes * 60})
    return d, mark, sha


def newer(root, name="fix.txt"):
    commit(root, {name: "直した\n"}, "デプロイの直し")
    return head(root)


def qa(root, d):
    return run(root, "qa", str(d))


@pytest.mark.parametrize("conclusion", ["failure", "cancelled", "timed_out"])
def test_r1_a_success_on_a_newer_commit_that_contains_the_merge_goes_on_to_qa(qa_repo, tmp_path, conclusion):
    d, mark, sha = deployed(qa_repo, tmp_path)
    fixed = newer(qa_repo)
    set_runs(("deploy", "completed", "success", fixed), ("deploy", "completed", conclusion, sha))
    r = qa(qa_repo, d)
    assert r.returncode == 0 and ran(mark) == 1 and state(d)["phase"] == "done", out(r)
    assert fixed[:8] in out(r)


def test_r1_a_success_counts_even_when_the_merge_commit_has_no_run_or_a_later_deploy_failed(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=60)
    fixed = newer(qa_repo)
    later = newer(qa_repo, "other.txt")
    set_runs(("deploy", "completed", "failure", later), ("deploy", "completed", "success", fixed))
    r = qa(qa_repo, d)
    assert r.returncode == 0 and ran(mark) == 1, out(r)


def test_r1_every_workflow_needs_its_own_success(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, deploy="deploy、smoke")
    fixed = newer(qa_repo)
    set_runs(("deploy", "completed", "success", fixed), ("deploy", "completed", "failure", sha), ("smoke", "completed", "failure", sha))
    r = qa(qa_repo, d)
    assert r.returncode == 1 and "smoke" in out(r) and ran(mark) == 0, out(r)


def test_r2_a_success_on_an_older_commit_does_not_count(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path)
    set_runs(("deploy", "completed", "failure", sha), ("deploy", "completed", "success", git(qa_repo, "rev-parse", "HEAD~1")))
    r = qa(qa_repo, d)
    assert r.returncode == 1 and "deploy" in out(r) and "https://example.test/runs/deploy" in out(r) and ran(mark) == 0, out(r)


def test_r2_a_success_on_a_branch_not_merged_into_the_default_branch_does_not_count(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path)
    git(qa_repo, "switch", "-q", "-c", "hotfix")
    set_runs(("deploy", "completed", "success", newer(qa_repo)), ("deploy", "completed", "failure", sha))
    r = qa(qa_repo, d)
    assert r.returncode == 1 and ran(mark) == 0, out(r)


def test_r2_a_success_on_an_unknown_commit_does_not_count(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path)
    set_runs(("deploy", "completed", "success", "f" * 40), ("deploy", "completed", "failure", sha))
    r = qa(qa_repo, d)
    assert r.returncode == 1 and ran(mark) == 0, out(r)


@pytest.mark.parametrize("status", ["in_progress", "queued"])
def test_r3_a_running_deploy_of_the_fix_is_waited_for(qa_repo, tmp_path, status):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=60)
    fixed = newer(qa_repo)
    set_runs(("deploy", status, "", fixed), ("deploy", "completed", "failure", sha))
    r = qa(qa_repo, d)
    assert r.returncode == 3 and "待つ" in out(r) and ran(mark) == 0, out(r)
    assert stop_hook(qa_repo)[1] is None


def test_r3_the_failure_of_the_fix_is_named_when_both_failed(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path)
    fixed = newer(qa_repo)
    set_runs(("deploy", "completed", "failure", fixed), ("deploy", "completed", "cancelled", sha))
    r = qa(qa_repo, d)
    assert r.returncode == 1 and "failure" in out(r) and ran(mark) == 0, out(r)


def test_r4_no_run_is_waited_for_at_first(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=9)
    set_runs()
    r = qa(qa_repo, d)
    assert r.returncode == 3 and "待つ" in out(r) and ran(mark) == 0, out(r)


def test_r4_no_run_after_ten_minutes_tells_why_and_what_to_do_instead_of_waiting(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=11)
    set_runs()
    r = qa(qa_repo, d)
    assert r.returncode == 1 and "ERROR" in out(r) and ran(mark) == 0, out(r)
    assert "deploy" in out(r) and "始まっていない" in out(r) and "paths" in out(r) and "block" in out(r), out(r)
    assert "wait" not in state(d)
