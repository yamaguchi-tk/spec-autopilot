"""R4: `autopilot.py check` は受入テストを HEAD で回し、守るファイル・逃げ道・CI・評価の記録を見て、満たさなければ ERROR、全部満たせば green を記録する。
spec.md が承認の後に変わったら止めること（0.1.x から持ち越す挙動）もここで確かめる。"""
import os
import time

from test_min_fixtures import (ACCEPT, approve, commit, edit_state, git, green, head, implemented, locked, out, repo, reviewed, run, set_ci, spec_text,  # noqa: F401（repo は fixture）
                               state)


def ready(repo, **kw):
    """lock・実装・評価 high 0 の後、check の前まで。"""
    d = locked(repo, **kw)
    implemented(repo, d)
    reviewed(repo, d)
    return d


def test_check_records_green_with_the_head_sha_and_returns_0_when_everything_holds(repo):
    d = ready(repo)
    r = run(repo, "check", str(d))
    assert r.returncode == 0, out(r)
    assert state(d)["green"]["sha"] == head(repo)


def test_check_names_the_requirement_the_exit_code_and_the_last_20_lines_of_a_failing_command(repo):
    script = "import sys\nfor i in range(1, 31):\n    print('line', i)\nsys.exit(3)\n"
    d = locked(repo, accept="import pathlib, sys\nif not pathlib.Path('impl.py').exists():\n    sys.exit(1)\n" + script)
    implemented(repo, d)
    reviewed(repo, d)
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "R1" in out(r) and "終了コード 3" in out(r)
    assert "line 30" in out(r) and "line 11" in out(r) and "line 10\n" not in out(r)
    assert "green" not in state(d)


def test_check_removes_an_older_green_when_it_fails_now(repo):
    d = green(repo)
    assert "green" in state(d)
    commit(repo, {"impl.py": "x = 2\n"})
    reviewed(repo, d)
    (repo / "tests" / "accept_r1.py").write_text("import sys\nsys.exit(1)\n", encoding="utf-8")
    commit(repo, {})
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "green" not in state(d)


def test_check_refuses_a_changed_guarded_file_with_the_path_and_does_not_run_the_tests(repo, tmp_path):
    d = locked(repo)
    marker = tmp_path / "ran"
    commit(repo, {"impl.py": "x = 1\n", "tests/accept_r1.py": f"open('{marker}', 'w')\n"})  # 期待値の書き換え
    reviewed(repo, d)
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "tests/accept_r1.py" in out(r) and "lock" in out(r)
    assert not marker.exists()


def test_check_refuses_an_added_and_a_removed_guarded_file(repo):
    d = locked(repo)
    commit(repo, {"impl.py": "x = 1\n", "tests/accept_r9.py": "pass\n"})
    reviewed(repo, d)
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "tests/accept_r9.py" in out(r)
    git(repo, "rm", "-q", "tests/accept_r9.py", "tests/accept_r1.py")
    git(repo, "commit", "-q", "-m", "rm")
    reviewed(repo, d)
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "tests/accept_r1.py" in out(r)


def test_check_refuses_an_added_escape_string_with_the_file_and_line(repo):
    d = locked(repo)
    commit(repo, {"impl.py": "x = 1\ny = 2  # noqa: E501\n"})
    reviewed(repo, d)
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "impl.py:2" in out(r) and "# noqa" in out(r)


def test_check_allows_an_escape_string_in_a_file_the_spec_permits(repo):
    d = locked(repo, text=spec_text(escape="impl.py（長い行を許す）"))
    commit(repo, {"impl.py": "x = 1\ny = 2  # noqa: E501\n"})
    reviewed(repo, d)
    r = run(repo, "check", str(d))
    assert r.returncode == 0, out(r)


def test_check_does_not_count_an_escape_string_that_was_already_there(repo):
    commit(repo, {"old.py": "x = 1  # noqa: E501\n"})
    d = locked(repo)
    implemented(repo, d)
    reviewed(repo, d)
    assert run(repo, "check", str(d)).returncode == 0


def test_check_names_the_failing_ci_checks(repo):
    d = ready(repo)
    set_ci(1, "build\tfail\t1m\thttps://example.test/1\nlint\tpass\t1m\thttps://example.test/2\n")
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "build" in out(r) and "CI" in out(r)
    assert "green" not in state(d)


def test_check_waits_with_rc_3_for_a_pending_ci_and_does_not_record_green(repo):
    d = ready(repo)
    set_ci(8, "build\tpending\t0\thttps://example.test/1\n")
    r = run(repo, "check", str(d))
    assert r.returncode == 3 and "CI を待つ" in out(r)
    assert "green" not in state(d)


def test_check_refuses_a_missing_pull_request(repo):
    d = ready(repo)
    set_ci(1, "no pull requests found for branch\n")
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "ERROR" in out(r)
    assert "green" not in state(d)


def test_check_refuses_a_spec_changed_after_approval(repo):
    d = ready(repo)
    (d / "spec.md").write_text(spec_text(scope="PR まで"), encoding="utf-8")
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "承認の後に変わった" in out(r)
    assert "green" not in state(d)


def test_check_requires_a_lock_when_the_spec_has_commands(repo):
    d = approved_without_lock(repo)
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "lock" in out(r)


def approved_without_lock(repo):
    from test_min_fixtures import approved
    d = approved(repo)
    implemented(repo, d)
    reviewed(repo, d)
    return d


def test_check_refuses_uncommitted_changes_and_untracked_files_without_running_the_tests(repo):
    d = ready(repo)
    (repo / "impl.py").write_text("x = 5\n", encoding="utf-8")
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "impl.py" in out(r) and "commit" in out(r)
    git(repo, "checkout", "--", "impl.py")
    (repo / "extra.py").write_text("z = 1\n", encoding="utf-8")
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "extra.py" in out(r)
