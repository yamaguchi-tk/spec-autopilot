"""R5: Stop hook は state.json の green の記録だけを読み、今の HEAD の green が無ければ check を打つよう block を返す。"""
import json

from test_min_fixtures import approved, commit, edit_state, green, head, locked, repo, run, spec_text, state, stop_hook, make_spec  # noqa: F401（repo は fixture）


def test_stop_blocks_with_the_check_command_when_the_head_has_no_green(repo):
    d = approved(repo)
    r, answer = stop_hook(repo)
    assert r.returncode == 0
    assert answer["decision"] == "block" and "autopilot.py check" in answer["reason"] and str(d) in answer["reason"]


def test_stop_lets_the_turn_end_when_the_green_is_at_the_head(repo):
    green(repo)
    r, answer = stop_hook(repo)
    assert r.returncode == 0 and answer is None


def test_stop_blocks_again_after_a_new_commit(repo):
    d = green(repo)
    commit(repo, {"more.py": "y = 2\n"})
    _, answer = stop_hook(repo)
    assert answer["decision"] == "block" and "autopilot.py check" in answer["reason"]


def test_stop_does_not_block_a_spec_that_is_not_approved_blocked_or_done(repo):
    d = make_spec(repo)  # 承認の前（state.json が無い）
    assert stop_hook(repo)[1] is None
    (d / "state.json").write_text(json.dumps({"phase": "discovery"}), encoding="utf-8")
    assert stop_hook(repo)[1] is None
    (d / "state.json").write_text(json.dumps({"phase": "blocked", "approved_at": 1.0}), encoding="utf-8")
    assert stop_hook(repo)[1] is None
    (d / "state.json").write_text(json.dumps({"phase": "done", "approved_at": 1.0}), encoding="utf-8")
    assert stop_hook(repo)[1] is None


def test_stop_reads_only_the_green_record_and_never_runs_the_acceptance_test(repo, tmp_path):
    marker = tmp_path / "ran-acceptance"
    d = approved(repo, text=spec_text().replace("python3 tests/accept_r1.py", f'python3 -c "open(\'{marker}\', \'w\')"'))
    assert state(d)["phase"] == "building"
    _, answer = stop_hook(repo)
    assert answer["decision"] == "block"
    assert not marker.exists()
