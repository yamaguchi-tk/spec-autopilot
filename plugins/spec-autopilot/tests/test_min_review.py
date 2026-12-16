"""R6: `autopilot.py review <dir> --high <件数>` は評価役の 1 回の結果を記録する。high が 1 以上の記録が 2 回目でも blocked にしない（fable-advisor に相談する案内。test_goal_loop.py の r6_）。check は最後の commit より後の high 0 を求める。"""
from test_min_fixtures import approved, commit, head, implemented, locked, make_spec, out, repo, reviewed, run, state  # noqa: F401（repo は fixture）


def test_review_with_high_0_records_a_finished_review_at_the_head(repo):
    d = approved(repo)
    r = run(repo, "review", str(d), "--high", "0")
    assert r.returncode == 0, out(r)
    s = state(d)
    assert s["phase"] == "building" and [(x["high"], x["head"]) for x in s["reviews"]] == [(0, head(repo))]


def test_review_with_high_records_every_review_and_keeps_the_phase_building(repo):
    d = approved(repo)
    r = run(repo, "review", str(d), "--high", "2")
    assert r.returncode == 0 and state(d)["phase"] == "building" and len(state(d)["reviews"]) == 1
    commit(repo, {"impl.py": "x = 1\n"})
    r = run(repo, "review", str(d), "--high", "1")
    assert r.returncode == 0, out(r)
    s = state(d)
    assert s["phase"] == "building" and len(s["reviews"]) == 2 and "blocked" not in s


def test_review_counts_high_records_only_not_the_clean_ones(repo):
    d = approved(repo)
    assert run(repo, "review", str(d), "--high", "1").returncode == 0
    assert run(repo, "review", str(d), "--high", "0").returncode == 0
    assert state(d)["phase"] == "building"


def test_review_refuses_a_count_that_is_not_a_non_negative_integer_and_an_unapproved_spec(repo):
    d = make_spec(repo)
    assert run(repo, "review", str(d), "--high", "0").returncode == 1  # 承認の前
    d = approved(repo, name="2026-01-02-other")
    assert run(repo, "review", str(d), "--high", "-1").returncode != 0
    assert run(repo, "review", str(d), "--high", "x").returncode != 0
    assert not state(d).get("reviews")


def test_check_refuses_when_no_review_with_high_0_exists(repo):
    d = locked(repo)
    implemented(repo, d)
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "評価" in out(r)
    run(repo, "review", str(d), "--high", "1")
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "評価" in out(r)


def test_check_refuses_a_review_made_before_the_last_commit(repo):
    d = locked(repo)
    implemented(repo, d)
    reviewed(repo, d)
    assert run(repo, "check", str(d)).returncode == 0
    commit(repo, {"impl.py": "x = 2\n"})
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "評価" in out(r)
    reviewed(repo, d)
    assert run(repo, "check", str(d)).returncode == 0
