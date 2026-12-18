"""範囲が「PR まで」で done_at を記録した spec は、Stop hook と起動の hook の対象から外れる（R1〜R4）。
spec は docs/specs/2026-12-18-pr-only-done-release/spec.md。fixture は test_min_fixtures.py（green・stop_hook・edit_state）。
"""
import json
import os
import subprocess
import sys
import time

from test_min_fixtures import PLUGIN, approve, approved, commit, edit_state, green, head, heard, out, repo, run, spec_text, state, stop_hook  # noqa: F401（repo は fixture）

SESSION_START = PLUGIN / "hooks" / "session_start.py"
PR_ONLY = spec_text(scope="PR まで")


def session_start(root):
    r = subprocess.run([sys.executable, str(SESSION_START)], input=json.dumps({"cwd": str(root)}), cwd=root, capture_output=True, text=True, env=dict(os.environ))
    assert r.returncode == 0
    return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]


def done_pr_only(root, name="2026-01-01-demo"):
    """「PR まで」の spec を check の green まで進め（done_at が入る）、別の commit を積んで HEAD から green を外す。"""
    d = green(root, text=PR_ONLY, name=name)
    assert state(d)["phase"] == "building" and state(d).get("done_at")
    commit(root, {"after.py": "y = 2\n"}, "done の後の直し")
    assert state(d)["green"]["sha"] != head(root)
    return d


def test_r1_stop_does_not_block_a_pr_only_spec_that_has_done_at_after_a_new_commit(repo):
    done_pr_only(repo)
    r, answer = stop_hook(repo)
    assert r.returncode == 0 and answer is None


def test_r1_stop_blocks_only_for_the_other_spec_when_a_pr_only_spec_is_done(repo):
    done = done_pr_only(repo)
    other = approved(repo, text=spec_text(scope="マージまで"), name="2026-01-02-other")
    _, answer = stop_hook(repo)
    assert answer["decision"] == "block" and str(other) in answer["reason"] and str(done) not in answer["reason"]


def test_r2_session_start_does_not_list_a_pr_only_spec_that_has_done_at(repo):
    d = done_pr_only(repo)
    assert d.name not in session_start(repo)


def test_r2_session_start_lists_the_other_spec_but_not_the_done_pr_only_spec(repo):
    done = done_pr_only(repo)
    other = approved(repo, text=spec_text(scope="マージまで"), name="2026-01-02-other")
    text = session_start(repo)
    assert other.name in text and done.name not in text


def test_r3_stop_and_session_start_still_cover_a_pr_only_building_spec_without_done_at(repo):
    d = approved(repo, text=PR_ONLY)
    assert "done_at" not in state(d)
    commit(repo, {"more.py": "y = 2\n"})
    _, answer = stop_hook(repo)
    assert answer["decision"] == "block" and "autopilot.py check" in answer["reason"] and str(d) in answer["reason"]
    assert d.name in session_start(repo)


def test_r3_stop_and_session_start_still_cover_a_merge_scope_building_spec(repo):
    d = green(repo)  # 「マージまで」の green は done_at を記録しない
    assert "done_at" not in state(d)
    commit(repo, {"more.py": "y = 2\n"})
    _, answer = stop_hook(repo)
    assert answer["decision"] == "block" and str(d) in answer["reason"]
    assert d.name in session_start(repo)


def test_r3_stop_and_session_start_still_cover_a_merged_spec(repo):
    d = green(repo)
    edit_state(d, phase="merged", merged={"at": time.time(), "sha": "abc"})
    _, answer = stop_hook(repo)
    assert answer["decision"] == "block" and "autopilot.py qa" in answer["reason"] and str(d) in answer["reason"]
    assert d.name in session_start(repo)


def test_r4_reapproval_removes_done_at_and_the_spec_is_covered_again(repo):
    d = done_pr_only(repo)
    r = approve(repo, d)
    assert r.returncode == 0, out(r)
    assert "done_at" not in state(d)
    commit(repo, {"again.py": "z = 3\n"})
    _, answer = stop_hook(repo)
    assert answer["decision"] == "block" and str(d) in answer["reason"]
    assert d.name in session_start(repo)


def test_r4_resume_removes_done_at_left_by_a_block_and_the_spec_is_covered_again(repo):
    d = done_pr_only(repo)
    at = time.time()
    edit_state(d, phase="blocked", blocked={"reason": "前の版が done_at を残した block", "at": at})  # done_at は残したまま
    assert state(d).get("done_at")
    heard(at + 5)
    r = run(repo, "resume", str(d))
    assert r.returncode == 0, out(r)
    assert state(d)["phase"] == "building" and "done_at" not in state(d)
    _, answer = stop_hook(repo)
    assert answer["decision"] == "block" and str(d) in answer["reason"]
    assert d.name in session_start(repo)
