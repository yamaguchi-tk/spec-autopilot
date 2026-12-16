"""R3: 承認の後の `autopilot.py lock` は、受入テストが HEAD で落ちることを確かめて、守るファイルとコマンドを記録するか、ERROR で rc 1。"""
import hashlib
import os
import time

from test_min_fixtures import ACCEPT, approve, approved, commit, edit_state, head, make_spec, out, repo, run, spec_text, state  # noqa: F401（repo は fixture）


def test_lock_records_the_head_the_guarded_file_hashes_and_the_commands(repo):
    d = approved(repo)
    r = run(repo, "lock", str(d))
    rec = state(d)["ruler"]
    assert r.returncode == 0, out(r)
    assert rec["sha"] == head(repo) and rec["commands"] == {"R1": "python3 tests/accept_r1.py"}
    assert rec["files"] == {"tests/accept_r1.py": hashlib.sha256(ACCEPT.encode()).hexdigest()} and len(rec["section_sha256"]) == 64


def test_lock_refuses_a_command_that_already_passes_at_head(repo):
    d = approved(repo)
    commit(repo, {"impl.py": "x = 1\n"})
    r = run(repo, "lock", str(d))
    assert r.returncode == 1 and "R1" in out(r) and "python3 tests/accept_r1.py" in out(r) and "終了コード 0" in out(r)
    assert "ruler" not in state(d)


def test_lock_skips_a_command_marked_as_passing_already(repo):
    text = spec_text().replace("- R1: `python3 tests/accept_r1.py`", "- R1: `python3 tests/accept_r1.py`（前から通る）")
    d = approved(repo, text=text)
    commit(repo, {"impl.py": "x = 1\n"})
    assert run(repo, "lock", str(d)).returncode == 0


def test_lock_refuses_a_command_that_cannot_start(repo):
    d = approved(repo, text=spec_text().replace("python3 tests/accept_r1.py", "no-such-command-for-lock"))
    r = run(repo, "lock", str(d))
    assert r.returncode == 1 and "R1" in out(r) and "no-such-command-for-lock" in out(r) and "起動できない" in out(r)
    assert "ruler" not in state(d)


def test_lock_refuses_a_command_that_does_not_finish_in_time(repo):
    d = approved(repo, text=spec_text().replace("python3 tests/accept_r1.py", 'python3 -c "import time; time.sleep(30)"'))
    r = run(repo, "lock", str(d), env={"SPEC_AUTOPILOT_RUN_SEC": "1"})
    assert r.returncode == 1 and "R1" in out(r) and "終わらない" in out(r)
    assert "ruler" not in state(d)


def test_lock_refuses_a_guard_glob_that_matches_no_file(repo):
    d = approved(repo, text=spec_text().replace("tests/accept_r*.py", "nothing-here/**"))
    r = run(repo, "lock", str(d))
    assert r.returncode == 1 and "nothing-here/**" in out(r) and "1 つも無い" in out(r)
    assert "ruler" not in state(d)


def test_lock_refuses_an_uncommitted_change_in_a_guarded_file(repo):
    d = approved(repo)
    (repo / "tests" / "accept_r1.py").write_text("import sys\nsys.exit(1)\n", encoding="utf-8")
    r = run(repo, "lock", str(d))
    assert r.returncode == 1 and "tests/accept_r1.py" in out(r) and "commit していない" in out(r)
    assert "ruler" not in state(d)


def test_lock_refuses_before_approval(repo):
    d = make_spec(repo)
    r = run(repo, "lock", str(d))
    assert r.returncode == 1 and "ERROR" in out(r)


def test_lock_refuses_a_spec_changed_after_approval(repo):
    d = approved(repo)
    (d / "spec.md").write_text(spec_text(scope="PR まで"), encoding="utf-8")
    r = run(repo, "lock", str(d))
    assert r.returncode == 1 and "承認の後に変わった" in out(r)
    assert "ruler" not in state(d)


def test_second_lock_without_an_advisor_ok_is_refused_and_keeps_the_record(repo):
    d = approved(repo)
    assert run(repo, "lock", str(d)).returncode == 0
    before = state(d)["ruler"]
    r = run(repo, "lock", str(d))
    assert r.returncode == 1 and "fable-advisor" in out(r)
    assert state(d)["ruler"] == before


def test_lock_after_an_advisor_ok_checks_only_the_new_commands(repo):
    d = approved(repo)
    assert run(repo, "lock", str(d)).returncode == 0
    commit(repo, {"impl.py": "x = 1\n", "tests/accept_r2.py": "import sys\nsys.exit(1)\n"})  # R1 は通るが、前の lock にあるので回し直さない
    (d / "spec.md").write_text(spec_text().replace("- R2: なし（目で見る）", "- R2: `python3 tests/accept_r2.py`"), encoding="utf-8")
    (d / "advisor.md").write_text("承認: 可\n", encoding="utf-8")
    later = time.time() + 100
    os.utime(d / "advisor.md", (later, later))
    r = run(repo, "lock", str(d))
    assert r.returncode == 0, out(r)
    assert set(state(d)["ruler"]["commands"]) == {"R1", "R2"} and "tests/accept_r2.py" in state(d)["ruler"]["files"]
