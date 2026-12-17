"""デプロイの実行の選び方（3 本目の PR の評価役の指摘の再現）。PR のブランチで回った実行を数えず、直しのマージを origin から読み、読めなければ理由を出す。"""
import json
import subprocess

import pytest

from test_deploy_recovery import deployed, newer, qa
from test_min_fixtures import git, head, out, repo, state  # repo は fixture
from test_min_qa import gh_dir, qa_repo, ran  # qa_repo は fixture


def runs_of(*rows):
    """rows: (status, conclusion, sha, 足す項目) 。新しい順。"""
    data = [{"workflowName": "deploy", "status": s, "conclusion": c, "headSha": sha, "headBranch": "main", "event": "push", "url": f"https://example.test/runs/{i}", **more}
            for i, (s, c, sha, more) in enumerate(rows)]
    (gh_dir() / "runs.json").write_text(json.dumps(data), encoding="utf-8")


def fixed_by_a_pr(root):
    """直しの PR を merge commit でマージする。(PR の先頭, マージの commit)。"""
    git(root, "switch", "-q", "-c", "fix")
    tip = newer(root)
    git(root, "switch", "-q", "main")
    git(root, "merge", "-q", "--no-ff", "-m", "直しのマージ", "fix")
    return tip, head(root)


@pytest.mark.parametrize("more", [{"headBranch": "fix", "event": "pull_request"}, {"headBranch": "fix", "event": "push"}, {"headBranch": "main", "event": "pull_request"}],
                         ids=["PR の実行", "作業ブランチへの push", "fork の main からの PR"])
@pytest.mark.parametrize("status,conclusion,rc", [("completed", "failure", 1), ("in_progress", "", 3)])
def test_a_success_on_the_pull_request_is_not_a_deploy(qa_repo, tmp_path, more, status, conclusion, rc):
    d, mark, sha = deployed(qa_repo, tmp_path)
    tip, fix = fixed_by_a_pr(qa_repo)
    runs_of((status, conclusion, fix, {}), ("completed", "success", tip, more), ("completed", "failure", sha, {}))
    r = qa(qa_repo, d)
    assert r.returncode == rc and ran(mark) == 0 and state(d)["phase"] == "merged", out(r)


def test_many_runs_on_other_branches_do_not_hide_the_success(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path)
    fixed = newer(qa_repo)
    runs_of(*[("completed", "failure", "e" * 40, {"headBranch": "other"})] * 120, ("completed", "success", fixed, {}), ("completed", "failure", sha, {}))
    r = qa(qa_repo, d)
    assert r.returncode == 0 and ran(mark) == 1, out(r)


def merged_on_the_remote(root, tmp_path):
    """直しを、別の clone から origin の main へ push する（手元は fetch していない）。直しの commit。"""
    bare, other = tmp_path / "origin.git", tmp_path / "other"
    subprocess.run(["git", "clone", "-q", "--bare", str(root), str(bare)], check=True)
    git(root, "remote", "add", "origin", str(bare))
    subprocess.run(["git", "clone", "-q", str(bare), str(other)], check=True)
    fixed = newer(other)
    git(other, "push", "-q", "origin", "HEAD:main")
    return fixed


def test_a_fix_merged_on_the_remote_is_found_without_fetching_by_hand(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path)
    fixed = merged_on_the_remote(qa_repo, tmp_path)
    runs_of(("completed", "success", fixed, {}), ("completed", "failure", sha, {}))
    r = qa(qa_repo, d)
    assert r.returncode == 0 and ran(mark) == 1 and fixed[:8] in out(r), out(r)


def test_a_failed_fetch_is_told(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path)
    fixed = merged_on_the_remote(qa_repo, tmp_path)
    git(qa_repo, "remote", "set-url", "origin", str(tmp_path / "nowhere.git"))
    runs_of(("completed", "success", fixed, {}), ("completed", "failure", sha, {}))
    r = qa(qa_repo, d)
    assert r.returncode == 1 and ran(mark) == 0 and "git fetch" in out(r) and "nowhere.git" in out(r), out(r)


def test_no_fetch_when_the_merge_commit_itself_succeeded(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path)
    merged_on_the_remote(qa_repo, tmp_path)
    runs_of(("completed", "success", sha, {}))
    assert qa(qa_repo, d).returncode == 0
    assert not (qa_repo / ".git" / "FETCH_HEAD").exists()


def test_a_skipped_run_does_not_hide_the_failure(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path)
    runs_of(("completed", "skipped", newer(qa_repo), {}), ("completed", "failure", sha, {}))
    r = qa(qa_repo, d)
    assert r.returncode == 1 and "failure" in out(r) and "https://example.test/runs/1" in out(r), out(r)


NEXT = {"headBranch": "next"}


@pytest.mark.parametrize("rows,rc", [([("completed", "success", NEXT), ("completed", "failure", {})], 1), ([("completed", "success", NEXT), ("in_progress", "", {})], 3),
                                     ([("completed", "failure", {}), ("completed", "success", NEXT)], 1), ([("completed", "success", NEXT)], 3)],
                         ids=["main は失敗", "main は進行中", "main の失敗が新しい", "main の実行はまだ無い"])
def test_a_success_of_a_branch_cut_from_the_merge_commit_is_not_a_deploy(qa_repo, tmp_path, rows, rc):
    d, mark, sha = deployed(qa_repo, tmp_path)
    runs_of(*[(s, c, sha, more) for s, c, more in rows])
    r = qa(qa_repo, d)
    assert r.returncode == rc and ran(mark) == 0 and state(d)["phase"] == "merged", out(r)


@pytest.mark.parametrize("branch", ["v1.2.0", "develop"], ids=["タグ", "既定でないブランチ"])
def test_a_deploy_outside_the_default_branch_is_told_not_to_be_counted(qa_repo, tmp_path, branch):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=11)
    runs_of(("completed", "success", sha, {"headBranch": branch}))
    r = qa(qa_repo, d)
    assert r.returncode == 1 and ran(mark) == 0, out(r)
    assert "main で回った実行" in out(r) and "タグ" in out(r) and "二重" in out(r) and "block" in out(r), out(r)


def test_the_default_branch_is_asked_of_github_not_guessed_from_the_local_refs(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path)
    (gh_dir() / "default_branch").write_text("develop\n", encoding="utf-8")
    runs_of(("completed", "failure", sha, {"headBranch": "develop"}), ("completed", "success", sha, {}))
    r = qa(qa_repo, d)
    assert r.returncode == 1 and ran(mark) == 0 and "failure" in out(r), out(r)
    runs_of(("completed", "success", sha, {"headBranch": "develop"}))
    r = qa(qa_repo, d)
    assert r.returncode == 0 and ran(mark) == 1 and "を含む" not in out(r), out(r)


@pytest.mark.parametrize("file,text", [("repo.rc", "1"), ("default_branch", "")], ids=["失敗", "空"])
def test_a_default_branch_that_cannot_be_read_stops_qa(qa_repo, tmp_path, file, text):
    d, mark, sha = deployed(qa_repo, tmp_path)
    (gh_dir() / file).write_text(text, encoding="utf-8")
    runs_of(("completed", "success", sha, {}))
    r = qa(qa_repo, d)
    assert r.returncode == 1 and ran(mark) == 0 and "gh repo view" in out(r), out(r)


def test_the_command_in_the_message_quotes_a_workflow_name_with_a_space(qa_repo, tmp_path):
    d, mark, sha = deployed(qa_repo, tmp_path, minutes=11, deploy="Deploy Prod.yml")
    runs_of()
    assert "gh run list --workflow 'Deploy Prod.yml'" in out(qa(qa_repo, d))
