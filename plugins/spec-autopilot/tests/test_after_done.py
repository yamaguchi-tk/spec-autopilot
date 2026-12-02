"""範囲が「PR まで」の spec で、done の後にマージと apply の時刻を記録する。"""
import json

from test_autopilot import approved, make_done, repo, run, state  # noqa: F401
from test_overnight import gh, merged_pr, night  # noqa: F401
from test_runlog import rows


def done_spec(repo):
    d = approved(repo)
    make_done(repo, d)
    assert run(repo, "done", str(d)).returncode == 0
    return d


def test_merged_records_the_merge_on_a_done_spec(repo, gh):
    d = done_spec(repo)
    gh.answers("pr view", [merged_pr("h1")])
    r = night(repo, "merged", str(d), "--pr", "7")
    assert r.returncode == 0, r.stdout + r.stderr
    s = state(d)
    assert s["phase"] == "done" and [m["pr"] for m in s["merges"]] == [7] and s["merged_at"]


def test_applied_records_the_time_and_logs_done_and_apply_minutes(repo):
    d = done_spec(repo)
    s = state(d)
    s.update(created_at=s["done_at"] - 60 * 60)
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")
    r = night(repo, "applied", str(d))
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(d)["applied_at"] >= s["done_at"]
    row = rows()[-1]
    assert row["kind"] == "applied" and row["done_min"] == 60.0 and row["applied_min"] >= 60.0
    assert "done まで 60.0 分" in r.stdout and "apply まで" in r.stdout


def test_applied_is_idempotent(repo):
    d = done_spec(repo)
    night(repo, "applied", str(d))
    at = state(d)["applied_at"]
    assert night(repo, "applied", str(d)).returncode == 0
    assert state(d)["applied_at"] == at and [x["kind"] for x in rows()].count("applied") == 1


def test_applied_refuses_a_spec_that_is_not_done(repo):
    d = approved(repo)
    assert night(repo, "applied", str(d)).returncode != 0
    assert "applied_at" not in state(d)


def test_merged_after_done_records_the_merge_time_from_github(repo, gh):
    from datetime import datetime
    d = done_spec(repo)
    gh.answers("pr view", [merged_pr("h1")])
    assert night(repo, "merged", str(d), "--pr", "7").returncode == 0
    want = datetime.fromisoformat("2026-11-22T00:00:00+00:00").timestamp()
    s = state(d)
    assert s["merged_at"] == want and s["merges"][0]["at"] == want


def test_applied_takes_the_time_the_apply_finished(repo):
    from datetime import datetime
    d = done_spec(repo)
    s = state(d)
    at = s["done_at"] + 30 * 60
    r = night(repo, "applied", str(d), "--at", datetime.fromtimestamp(at).astimezone().isoformat())
    assert r.returncode == 0, r.stdout + r.stderr
    assert abs(state(d)["applied_at"] - at) < 1


def test_applied_refuses_a_time_before_done(repo):
    from datetime import datetime
    d = done_spec(repo)
    early = datetime.fromtimestamp(state(d)["done_at"] - 60).astimezone().isoformat()
    assert night(repo, "applied", str(d), "--at", early).returncode != 0
    assert "applied_at" not in state(d)
