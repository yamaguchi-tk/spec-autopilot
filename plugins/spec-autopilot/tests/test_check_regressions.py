"""評価役の指摘の再現（R4）。逃げ道を数える範囲は spec の commit だけが変えたファイルで、CI の結果は PR の head が今の HEAD のときだけ使う。
守る glob（test_min_*.py）の外のファイル。"""
import os
from pathlib import Path

from test_min_fixtures import FAKE_GH, GIT, approved, commit, git, head, implemented, locked, out, repo, reviewed, run, state, spec_text  # noqa: F401（repo は fixture）

FAKE_GH_WITH_VIEW = FAKE_GH.replace('  "pr merge")', '  "pr view") cat "$FAKE_GH_DIR/pr_head.txt"; exit "$(cat "$FAKE_GH_DIR/view.rc")" ;;\n  "pr merge")')


def set_pr_head(sha, rc=0):
    gh = Path(os.environ["FAKE_GH_DIR"])
    (gh / "pr_head.txt").write_text(sha + "\n", encoding="utf-8")
    (gh / "view.rc").write_text(str(rc), encoding="utf-8")
    bin_gh = Path(os.environ["PATH"].split(os.pathsep)[0]) / "gh"
    bin_gh.write_text(FAKE_GH_WITH_VIEW, encoding="utf-8")


def test_check_ignores_a_noqa_that_only_the_merged_in_default_branch_added(repo):
    git(repo, "checkout", "-q", "-b", "work")
    d = locked(repo)
    git(repo, "checkout", "-q", "main")
    commit(repo, {"other.py": "x = 1  # noqa\n"}, "main だけが noqa を足す")
    git(repo, "checkout", "-q", "work")
    git(repo, "merge", "-q", "--no-ff", "-m", "main を取り込む", "main")
    implemented(repo, d)
    reviewed(repo, d)
    r = run(repo, "check", str(d))
    assert r.returncode == 0, out(r)


def test_check_still_refuses_a_noqa_the_spec_itself_added(repo):
    git(repo, "checkout", "-q", "-b", "work")
    d = locked(repo)
    git(repo, "checkout", "-q", "main")
    commit(repo, {"other.py": "x = 1\n"}, "main の変更")
    git(repo, "checkout", "-q", "work")
    git(repo, "merge", "-q", "--no-ff", "-m", "main を取り込む", "main")
    commit(repo, {"impl.py": "x = 1  # noqa\n"}, "実装")
    reviewed(repo, d)
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "impl.py" in out(r) and "# noqa" in out(r)


def test_check_refuses_a_noqa_added_on_a_side_branch_merged_with_no_ff(repo):
    git(repo, "checkout", "-q", "-b", "work")
    d = locked(repo)
    git(repo, "checkout", "-q", "-b", "side")
    commit(repo, {"sneaky.py": "x = 1  # noqa\n"}, "横のブランチで noqa を足す")
    git(repo, "checkout", "-q", "work")
    git(repo, "merge", "-q", "--no-ff", "-m", "side を取り込む", "side")
    reviewed(repo, d)
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "sneaky.py" in out(r) and "# noqa" in out(r)


def test_check_passes_after_rebasing_onto_a_default_branch_that_added_a_noqa(repo):
    git(repo, "checkout", "-q", "-b", "work")
    d = locked(repo)
    implemented(repo, d)
    git(repo, "checkout", "-q", "main")
    commit(repo, {"other.py": "x = 1  # noqa\n"}, "main だけが noqa を足す")
    git(repo, "checkout", "-q", "work")
    git(repo, "rebase", "-q", "main")
    reviewed(repo, d)
    r = run(repo, "check", str(d))
    assert r.returncode == 0, out(r)


def test_check_refuses_a_noqa_added_while_resolving_a_merge_of_the_default_branch(repo):
    git(repo, "checkout", "-q", "-b", "work")
    d = locked(repo)
    git(repo, "checkout", "-q", "main")
    commit(repo, {"other.py": "x = 1\n"}, "main だけが other.py を足す")
    git(repo, "checkout", "-q", "work")
    git(repo, "merge", "-q", "--no-ff", "--no-commit", "main")
    (repo / "other.py").write_text("x = 1  # noqa\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "main を取り込む（解決で noqa を足す）")
    implemented(repo, d)
    reviewed(repo, d)
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "other.py" in out(r) and "# noqa" in out(r)


def test_check_refuses_when_the_pr_head_is_behind_the_local_head_and_passes_once_pushed(repo):
    d = locked(repo)
    implemented(repo, d)
    pushed = head(repo)
    commit(repo, {"more.py": "y = 2\n"}, "まだ push していない commit")
    reviewed(repo, d)
    set_pr_head(pushed)
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "push" in out(r)
    assert "green" not in state(d)
    set_pr_head(head(repo))
    r = run(repo, "check", str(d))
    assert r.returncode == 0, out(r)
    assert state(d)["green"]["sha"] == head(repo)


def test_check_refuses_when_the_pr_head_cannot_be_read(repo):
    d = locked(repo)
    implemented(repo, d)
    reviewed(repo, d)
    set_pr_head("", rc=1)
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "gh pr view" in out(r)
    assert "green" not in state(d)
