"""lock の打ち直しから戻れること。履歴をまとめ直して最初の lock の commit が git から消えた場合と、断る文が次にすることを 1 通りに示すこと（PR 489 の評価役の指摘の再現）。"""
import os
import subprocess
import time

from test_escape_start import NOQA, advisor_says, assert_stopped_by_noqa, check_after_review, relock
from test_min_fixtures import commit, locked, out, repo, run, state  # noqa: F401（repo は fixture）


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True).stdout.strip()


def squash_and_drop_the_lock_commit(root, d, files):
    """既定のブランチからの commit を 1 本にまとめ直し、最初の lock の commit を git から消す。"""
    git(root, "update-ref", "refs/remotes/origin/main", git(root, "rev-list", "--max-parents=0", "HEAD").splitlines()[0])
    commit(root, files, "実装")
    git(root, "reset", "-q", "--soft", "origin/main")
    git(root, "commit", "-q", "-m", "まとめ直した")
    git(root, "reflog", "expire", "--expire=now", "--all")
    git(root, "gc", "-q", "--prune=now")
    gone = subprocess.run(["git", "cat-file", "-e", state(d)["ruler"]["escape_start"]], cwd=root, capture_output=True)
    assert gone.returncode != 0


def test_check_says_how_to_recover_when_the_first_lock_commit_is_gone(repo):
    d = locked(repo)
    squash_and_drop_the_lock_commit(repo, d, {"impl.py": "x = 2\n"})
    r = check_after_review(repo, d)
    assert r.returncode == 1 and "打ち直す" in out(r) and "bad object" not in out(r), out(r)


def test_relock_restarts_from_the_default_branch_when_the_first_lock_commit_is_gone(repo):
    d = locked(repo)
    squash_and_drop_the_lock_commit(repo, d, {"impl.py": "x = 2\n"})
    assert relock(repo, d).returncode == 0
    assert state(d)["ruler"]["escape_start"] == git(repo, "rev-parse", "origin/main")
    r = check_after_review(repo, d)
    assert "読めない" not in out(r) and "が無い" not in out(r), out(r)


def test_relock_after_the_lock_commit_is_gone_still_finds_the_escape(repo):
    d = locked(repo)
    squash_and_drop_the_lock_commit(repo, d, {"impl.py": NOQA})
    assert relock(repo, d).returncode == 0
    assert_stopped_by_noqa(check_after_review(repo, d))


def test_an_old_ask_a_human_verdict_points_to_showing_the_diff_again(repo):
    d = locked(repo)
    advisor_says(d, "# fable-advisor\n承認: 不可（人に聞く）\n", -100)
    os.utime(d / "spec.md", (time.time() - 50, time.time() - 50))
    r = run(repo, "lock", str(d))
    assert r.returncode == 1 and "差分を見せ" in out(r) and "人に戻る条件" not in out(r), out(r)


def test_an_unreadable_advisor_md_gets_one_next_step(repo):
    d = locked(repo)
    advisor_says(d, b"\xff\xfe\x80", 100)
    r = run(repo, "lock", str(d))
    assert r.returncode == 1 and "書き直させる" in out(r) and "無い・古いとき" not in out(r), out(r)


def test_relock_refuses_when_the_branch_point_is_head_itself(repo):
    d = locked(repo)
    squash_and_drop_the_lock_commit(repo, d, {"impl.py": NOQA})
    git(repo, "update-ref", "-d", "refs/remotes/origin/main")  # 手元の main の上で直に作業している
    before = state(d)["ruler"]
    r = relock(repo, d)
    assert r.returncode == 1 and "分岐点" in out(r) and "ブランチを切" in out(r), out(r)
    assert state(d)["ruler"] == before
