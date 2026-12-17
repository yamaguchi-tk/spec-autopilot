"""docs/specs/2026-12-18-deploy-qa-loop の R1・R2 の評価役の指摘。受入テスト（test_deploy_not_started.py）が見ない形で、起動しなかったと決めてよいかを確かめる。
マージの commit のタグ・別のブランチの実行、CI の直後の workflow_run、fetch の失敗、待つときの文、git の呼び出しの数。確かめ行（lint）の区切りの間違いは最後の 2 本。"""
import json
import os
import stat
import subprocess
from datetime import datetime, timedelta, timezone

import pytest

from test_deploy_lines import VERIFY, approve_by, assert_told, make, text_with
from test_deploy_recovery import deployed, newer  # noqa: F401
from test_min_fixtures import git, out, repo, run, state  # noqa: F401（repo は fixture）
from test_min_qa import gh_dir, qa_repo, ran  # noqa: F401（qa_repo は fixture）
from test_deploy_not_started import NOT_STARTED, assert_went_on, before, qa, set_rows


def patch(i, **fields):
    """set_rows で書いた i 番目の実行の項目を書き換える。"""
    f = gh_dir() / "runs.json"
    rows = json.loads(f.read_text(encoding="utf-8"))
    rows[i].update(fields)
    f.write_text(json.dumps(rows), encoding="utf-8")


def ago(minutes):
    return (datetime.now(timezone.utc) - timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")


def waited(r, mark, *words):
    assert r.returncode == 3 and "待つ" in out(r) and "ERROR" not in out(r) and ran(mark) == 0, out(r)
    assert NOT_STARTED not in out(r)
    for w in words:
        assert w in out(r), out(r)


def not_started(r, mark):
    assert r.returncode == 1 and "ERROR" in out(r) and ran(mark) == 0 and "始まっていない" in out(r) and "block" in out(r), out(r)
    assert NOT_STARTED not in out(r)


@pytest.mark.parametrize("branch", ["v1.0.0", "release"])
def test_another_workflow_running_on_a_tag_or_branch_of_the_merge_commit_waits(qa_repo, tmp_path, branch):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=30)
    urls = set_rows(("release", "in_progress", "", sha), ("deploy", "completed", "success", before(qa_repo, 1)))
    patch(0, headBranch=branch)
    waited(qa(qa_repo, d), mark, urls[0])


def test_another_workflow_finished_on_a_tag_of_the_merge_commit_does_not_stop_it(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=30)
    urls = set_rows(("release", "completed", "success", sha), ("deploy", "completed", "success", before(qa_repo, 1)))
    patch(0, headBranch="v1.0.0")
    assert_went_on(qa(qa_repo, d), d, mark, urls[1])


@pytest.mark.parametrize("status", ["in_progress", "queued"])
def test_the_deploy_itself_running_on_a_tag_of_the_merge_commit_waits(qa_repo, tmp_path, status):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=30)
    urls = set_rows(("deploy", status, "", sha), ("deploy", "completed", "success", before(qa_repo, 1)))
    patch(0, headBranch="v1.0.0")
    waited(qa(qa_repo, d), mark, urls[0])


@pytest.mark.parametrize("conclusion", ["success", "failure"])
def test_the_deploy_itself_finished_on_a_tag_of_the_merge_commit_is_not_called_not_started(qa_repo, tmp_path, conclusion):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=30)
    set_rows(("deploy", "completed", conclusion, sha), ("deploy", "completed", "success", before(qa_repo, 1)))
    patch(0, headBranch="v1.0.0")
    not_started(qa(qa_repo, d), mark)


def test_a_pull_request_run_of_the_merge_commit_is_still_not_counted(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=30)
    urls = set_rows(("build", "in_progress", "", sha), ("deploy", "completed", "success", before(qa_repo, 1)))
    patch(0, event="pull_request", headBranch="feature")
    assert_went_on(qa(qa_repo, d), d, mark, urls[1])


def test_a_run_that_just_ended_on_the_merge_commit_waits_for_a_workflow_run_deploy_to_register(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=30)
    set_rows(("ci", "completed", "success", sha), ("deploy", "completed", "success", before(qa_repo, 1)))
    patch(0, updatedAt=ago(1))
    waited(qa(qa_repo, d), mark, "分")


def test_the_same_rows_go_on_five_minutes_after_the_other_run_ended(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=30)
    urls = set_rows(("ci", "completed", "success", sha), ("deploy", "completed", "success", before(qa_repo, 1)))
    patch(0, updatedAt=ago(6))
    assert_went_on(qa(qa_repo, d), d, mark, urls[1])


def test_a_run_without_updated_at_counts_as_ended_long_ago(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=30)
    urls = set_rows(("ci", "completed", "success", sha), ("deploy", "completed", "success", before(qa_repo, 1)))
    assert_went_on(qa(qa_repo, d), d, mark, urls[1])


@pytest.mark.parametrize("event", ["schedule", "issue_comment"])
def test_a_run_unrelated_to_the_push_that_just_ended_does_not_restart_the_wait(qa_repo, tmp_path, event):
    """5 分ごとの schedule がある repo で、待ちが終わらなくなる。"""
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=600)
    urls = set_rows(("watch", "completed", "success", sha), ("deploy", "completed", "success", before(qa_repo, 1)))
    patch(0, updatedAt=ago(2), event=event)
    assert_went_on(qa(qa_repo, d), d, mark, urls[1])


def test_the_wait_for_a_deploy_on_a_tag_names_the_running_one(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=30)
    urls = set_rows(("deploy", "completed", "failure", sha), ("deploy", "in_progress", "", sha), ("deploy", "completed", "success", before(qa_repo, 1)))
    patch(0, headBranch="v1.0.1")
    patch(1, headBranch="v1.0.0")
    waited(qa(qa_repo, d), mark, urls[1])


def test_a_remote_not_named_origin_does_not_go_on_without_seeing_later_commits(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=30)
    git(qa_repo, "remote", "add", "github", str(tmp_path / "missing.git"))
    set_rows(("deploy", "completed", "failure", "f" * 40), ("deploy", "completed", "success", before(qa_repo, 1)))
    r = qa(qa_repo, d)
    assert r.returncode == 1 and "git fetch origin" in out(r) and ran(mark) == 0 and NOT_STARTED not in out(r), out(r)


def with_origin(root, url):
    git(root, "remote", "add", "origin", url)


def test_a_failed_fetch_with_an_origin_does_not_go_on_without_seeing_later_commits(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=30)
    with_origin(qa_repo, str(tmp_path / "missing.git"))
    set_rows(("deploy", "completed", "failure", "f" * 40), ("deploy", "completed", "success", before(qa_repo, 1)))
    r = qa(qa_repo, d)
    assert r.returncode == 1 and "ERROR" in out(r) and "git fetch origin" in out(r) and ran(mark) == 0, out(r)
    assert NOT_STARTED not in out(r)


def test_a_working_origin_goes_on_with_the_previous_success(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=30)
    bare = tmp_path / "origin.git"
    subprocess.run(["git", "clone", "-q", "--bare", str(qa_repo), str(bare)], check=True)
    with_origin(qa_repo, str(bare))
    urls = set_rows(("deploy", "completed", "success", before(qa_repo, 1)))
    assert_went_on(qa(qa_repo, d), d, mark, urls[0])


def test_the_wait_for_the_previous_run_names_that_run_not_the_merge_commit(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=30)
    urls = set_rows(("deploy", "in_progress", "", before(qa_repo, 1)))
    r = qa(qa_repo, d)
    waited(r, mark, urls[0], "前の実行")


def test_the_wait_for_another_run_names_that_run(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=30)
    urls = set_rows(("ci", "in_progress", "", sha), ("deploy", "completed", "success", before(qa_repo, 1)))
    waited(qa(qa_repo, d), mark, urls[0], "ci")


def test_a_later_commit_run_costs_two_ancestor_checks_not_three(qa_repo, tmp_path, monkeypatch):
    """古い方の一覧は、マージの commit とその後に実行が無いときだけ作る。git の呼び出しを数える（merge-base は 1 行の実行に 2 回）。"""
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=30)
    fixed = newer(qa_repo)
    set_rows(("deploy", "completed", "success", fixed))
    shim = tmp_path / "shim"
    shim.mkdir()
    log = tmp_path / "git.log"
    real = subprocess.run(["which", "git"], capture_output=True, text=True, check=True).stdout.strip()
    (shim / "git").write_text(f'#!/bin/sh\necho "$*" >> "{log}"\nexec "{real}" "$@"\n', encoding="utf-8")
    (shim / "git").chmod(stat.S_IRWXU)
    monkeypatch.setenv("PATH", f"{shim}{os.pathsep}{os.environ['PATH']}")
    r = qa(qa_repo, d)
    assert r.returncode == 0 and ran(mark) == 1, out(r)
    assert sum(1 for x in log.read_text(encoding="utf-8").splitlines() if "merge-base" in x) == 2


@pytest.mark.parametrize("verify", ["deploy.yml, smoke.yml", "deploy.yml，smoke.yml", "deploy.yml,smoke.yml", "deploy.yml smoke.yml", "deploy.yml　smoke.yaml", "deploy.yml、smoke.yml smoke2.yml", "deploy.yml・smoke.yml", "deploy.yml/smoke.yml"])
def test_a_verify_line_separated_by_something_other_than_the_japanese_comma_is_refused(repo, verify):
    assert_told(run(repo, "lint", str(make(repo, text_with(verify=verify)))), VERIFY)


@pytest.mark.parametrize("by", ["--by", "--by-advisor"])
def test_a_wrongly_separated_verify_line_is_not_approved_and_a_name_with_a_space_is(repo, by):
    d = make(repo, text_with(verify="deploy.yml, smoke.yml"))
    assert_told(approve_by(repo, d, by), VERIFY)
    d = make(repo, text_with(verify="Deploy Prod.yml、smoke.yaml"))
    r = approve_by(repo, d, by)
    assert r.returncode == 0 and state(d)["phase"] == "building", out(r)
