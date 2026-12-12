"""R12: autopilot.py が runs.jsonl に書く done・block の行は、version（plugin.json の版数）と承認からの分数（active_min）を持つ。"""
import time

from test_min_fixtures import approved, commit, edit_state, green, out, plugin_version, repo, run, runs, state  # noqa: F401（repo は fixture）


def ten_minutes_ago(d):
    edit_state(d, approved_at=time.time() - 600)


def test_done_row_has_the_version_and_the_minutes_since_approval(repo):
    d = approved(repo)
    ten_minutes_ago(d)
    assert run(repo, "lock", str(d)).returncode == 0
    commit(repo, {"impl.py": "x = 1\n"})
    assert run(repo, "review", str(d), "--high", "0").returncode == 0
    r = run(repo, "check", str(d))
    assert r.returncode == 0, out(r)
    rows = runs("done")
    assert len(rows) == 1 and rows[0]["version"] == plugin_version() and rows[0]["spec"] == d.name
    assert 9.5 <= rows[0]["active_min"] <= 11


def test_block_row_written_by_the_second_high_review_has_the_version_and_the_minutes(repo):
    d = approved(repo)
    ten_minutes_ago(d)
    run(repo, "review", str(d), "--high", "1")
    run(repo, "review", str(d), "--high", "3")
    rows = runs("block")
    assert len(rows) == 1 and rows[0]["version"] == plugin_version() and 9.5 <= rows[0]["active_min"] <= 11


def test_block_command_records_the_reason_and_writes_a_block_row(repo):
    d = approved(repo)
    ten_minutes_ago(d)
    r = run(repo, "block", str(d), "--reason", "R1 を満たす方法が無い")
    assert r.returncode == 0, out(r)
    assert state(d)["phase"] == "blocked" and "R1" in state(d)["blocked"]["reason"]
    rows = runs("block")
    assert len(rows) == 1 and rows[0]["version"] == plugin_version() and 9.5 <= rows[0]["active_min"] <= 11


def test_a_second_check_after_done_does_not_write_a_second_done_row(repo):
    d = green(repo)
    assert run(repo, "check", str(d)).returncode == 0
    assert len(runs("done")) == 1
