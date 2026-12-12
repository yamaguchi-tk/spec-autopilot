"""R7: 範囲が「マージまで」の spec で check が通った後、`autopilot.py merge` は gh pr merge を打ち、マージの記録を runs.jsonl に版数つきで書く。"""
from test_min_fixtures import commit, gh_log, green, make_spec, out, plugin_version, repo, run, runs, spec_text, state  # noqa: F401（repo は fixture）


def merges():
    return [x for x in gh_log() if x.startswith("pr merge")]


def test_merge_runs_gh_pr_merge_and_records_the_merge_with_the_version(repo):
    d = green(repo)
    r = run(repo, "merge", str(d))
    assert r.returncode == 0, out(r)
    assert len(merges()) == 1
    row = runs("merged")[-1]
    assert row["version"] == plugin_version() and row["spec"] == d.name


def test_merge_refuses_a_spec_whose_scope_is_pr_only_and_does_not_merge(repo):
    d = green(repo, text=spec_text(scope="PR まで"))
    r = run(repo, "merge", str(d))
    assert r.returncode == 1 and "ERROR" in out(r) and "PR まで" in out(r)
    assert not merges() and not runs("merged")


def test_merge_refuses_when_the_green_is_not_at_the_head_and_does_not_merge(repo):
    d = green(repo)
    commit(repo, {"more.py": "y = 1\n"})
    r = run(repo, "merge", str(d))
    assert r.returncode == 1 and "check" in out(r)
    assert not merges() and not runs("merged")


def test_merge_refuses_when_check_has_never_passed(repo):
    d = make_spec(repo)
    assert run(repo, "merge", str(d)).returncode == 1
    assert not merges()


def test_merge_records_nothing_when_gh_pr_merge_fails(repo, tmp_path):
    import os
    d = green(repo)
    (tmp_path / "gh" / "merge.rc").write_text("1", encoding="utf-8")
    r = run(repo, "merge", str(d))
    assert r.returncode == 1 and "ERROR" in out(r)
    assert len(merges()) == 1 and not runs("merged")
