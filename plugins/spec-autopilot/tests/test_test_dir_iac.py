"""テストと見なすのはファイル名がテストの形のものだけで、test という名前のディレクトリにあるだけのファイルは見なさない（Issue #293）。
評価役が見た後の変更が、check・ready・merged と lint の大きさの数え方のどれでも同じ判定になる。"""
import subprocess

import pytest

from test_after_done import done_spec as done_spec_after, merged_after, spec_files
from test_autopilot import existing_spec, make_done, repo, run, state  # noqa: F401（repo は fixture）
from test_overnight import GIT, full_spec, gh, git_head, night, wait_for_deploy  # noqa: F401（gh は fixture）
from test_rename_gates import commit

import stages  # noqa: E402（scripts の path は test_overnight が足す）

CODE_PATHS = ["envs/test/main.tf", "envs/test/backend.tfbackend", "tests/conftest.py"]
TEST_PATHS = ["tests/test_a.py", "a_test.go", "x.spec.ts", "x.test.js", "tests/main.tftest.hcl", "tests/main.tftest.json", "docs/a.md"]


def change(root, paths):
    """paths を書いて commit し、(前, 後) を返す。"""
    a = git_head(root)
    for p in paths:
        (root / p).parent.mkdir(parents=True, exist_ok=True)
        (root / p).write_text("changed\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    subprocess.run([*GIT, "commit", "-qm", "later"], cwd=root, check=True)
    return a, git_head(root)


@pytest.fixture
def plain(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "README.txt").write_text("x\n", encoding="utf-8")
    commit(tmp_path, "base")
    return tmp_path


@pytest.mark.parametrize("path", CODE_PATHS)
def test_a_file_in_a_test_named_directory_is_not_a_test(plain, path):
    a, b = change(plain, [path])
    assert stages.only_tests_and_docs(plain, a, b) is False


@pytest.mark.parametrize("path", TEST_PATHS)
def test_a_file_named_like_a_test_or_a_doc_is_still_skipped(plain, path):
    a, b = change(plain, [path])
    assert stages.only_tests_and_docs(plain, a, b) is True


def test_a_test_file_changed_together_with_code_is_not_only_tests(plain):
    a, b = change(plain, ["tests/test_a.py", "envs/test/main.tf"])
    assert stages.only_tests_and_docs(plain, a, b) is False


@pytest.mark.parametrize("path,refused", [("envs/test/main.tf", True), ("tests/main.tftest.hcl", False)])
def test_check_asks_for_a_re_review_only_after_a_non_test_file_changes(repo, path, refused):
    from test_autopilot import approved
    d = approved(repo)
    make_done(repo, d)
    change(repo, [path])
    r = run(repo, "check", str(d))
    assert ("最後のレビューの後に" in r.stdout) is refused


@pytest.mark.parametrize("path,refused", [("envs/test/main.tf", True), ("tests/main.tftest.hcl", False)])
def test_ready_asks_for_a_re_review_only_after_a_non_test_file_changes(repo, gh, path, refused):
    d = full_spec(repo)
    make_done(repo, d)
    wait_for_deploy(d)
    _, head = change(repo, [path])
    gh.answers("pr view", [{"out": {"state": "OPEN", "headRefOid": head}}])
    r = night(repo, "ready", str(d), "--pr", "7")
    assert r.returncode == 1
    assert ("評価役を 1 本だけ回し直して" in r.stdout) is refused


@pytest.mark.parametrize("path,refused", [("envs/test/backend.tfbackend", True), ("x.spec.ts", False)])
def test_merged_refuses_a_new_non_test_file_but_records_a_new_test_file_unmarked(repo, gh, path, refused):
    """done の後に足したファイルを PR の files に含めると、test という名前のディレクトリの tfbackend は code に数えて R1 で断り、
    x.spec.ts はテストに数えて、unreviewed の印を付けずに記録する。"""
    d = done_spec_after(repo)
    _, head = change(repo, [path])
    gh.answers("pr view", [merged_after(repo, d, head=head, files=[*spec_files(repo, d), path])])
    r = night(repo, "merged", str(d), "--pr", "7")
    if refused:
        assert r.returncode == 1 and path in r.stdout and "後に積んだ別の spec の PR でないかを確かめる" in r.stdout, r.stdout + r.stderr
        assert not state(d).get("merges")
    else:
        assert r.returncode == 0, r.stdout + r.stderr
        assert [m["pr"] for m in state(d)["merges"]] == [7] and "unreviewed" not in state(d)["merges"][0]


@pytest.mark.parametrize("name,counted", [("helper.py", "変える 2・"), ("test_a.py", "変える 1・")])
def test_lint_counts_a_helper_in_tests_but_not_a_test_file(repo, name, counted):
    """影響範囲の新規 tests/helper.py は大きさに数え、tests/test_a.py は数えない（src/board.js の 1 つだけ）。"""
    d = existing_spec(repo, size="- 大きさ: M", impact=f"- 新規: tests/{name}\n")
    r = run(repo, "lint", str(d))
    assert counted in r.stdout, r.stdout


def test_merged_marks_a_head_that_changed_a_spec_file_in_a_test_named_directory_after_the_review(repo, gh):
    """この spec が変えた tests/helper.py（test という名前のディレクトリで、テストの形の名前でない code）を評価の後に直した head は、
    unreviewed の印を付けて記録する。"""
    (repo / "tests").mkdir()
    (repo / "tests" / "helper.py").write_text("x = 1\n", encoding="utf-8")
    d = done_spec_after(repo)
    assert "tests/helper.py" in spec_files(repo, d)
    _, head = change(repo, ["tests/helper.py"])
    gh.answers("pr view", [merged_after(repo, d, head=head)])
    r = night(repo, "merged", str(d), "--pr", "7")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(d)["merges"][0]["unreviewed"] is True
