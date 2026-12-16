"""進めている会話の記録が壊れている・書けないとき。"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from test_driving_session import OTHER, by, hook, start_text, stopped
from test_min_fixtures import AUTOPILOT, SESSION, approved, commit, edit_state, green, locked, make_spec, out, repo, run, say, state  # repo は fixture


@pytest.mark.parametrize("session", [5, ["s1"], {"id": "s1"}, "", "../../etc"])
def test_a_broken_record_stops_every_session(repo, session):
    edit_state(approved(repo), session=session)
    assert stopped(repo, OTHER) and stopped(repo, SESSION)


def test_a_command_on_a_spec_that_is_not_approved_makes_no_state(repo):
    d = make_spec(repo)
    run(repo, "check", str(d))
    assert not (d / "state.json").exists()


def test_a_broken_state_is_not_overwritten(repo):
    d = approved(repo)
    (d / "state.json").write_text("{broken", encoding="utf-8")
    r = by(repo, OTHER, "check", str(d))
    assert r.returncode == 1 and "Traceback" not in out(r) and (d / "state.json").read_text(encoding="utf-8") == "{broken"


def test_a_record_that_cannot_be_written_keeps_the_result_of_the_command(repo):
    d = green(repo)
    (d / ".state.json.lock").unlink()
    (d / ".state.json.lock").mkdir()
    r = by(repo, OTHER, "lock", str(d))
    assert r.returncode == 1 and "Traceback" not in out(r) and out(r).count("進めている会話を state.json に書けなかった") == 1


def test_the_session_is_recorded_when_the_command_starts(repo):
    """命令の終わりではなく、始めに残す。"""
    d = approved(repo)
    seen = repo / "seen.json"
    accept = f"import shutil\nshutil.copy({str(d / 'state.json')!r}, {str(seen)!r})\nraise SystemExit(1)\n"
    commit(repo, {"tests/accept_r1.py": accept}, "state.json を写すテスト")
    by(repo, OTHER, "lock", str(d))
    assert json.loads(seen.read_text(encoding="utf-8"))["session"] == OTHER


@pytest.mark.parametrize("args", [("approve", "--by", "human"), ("block", "--reason", "x")], ids=lambda a: a[0])
def test_every_writing_command_takes_over(repo, args):
    d = locked(repo)
    say(d, session=OTHER)
    r = by(repo, OTHER, args[0], str(d), *args[1:])
    assert r.returncode == 0, out(r)
    assert state(d)["session"] == OTHER


def test_the_session_that_resumes_takes_over(repo):
    d = locked(repo)
    assert run(repo, "block", str(d), "--reason", "x").returncode == 0
    say(d, offset=60, session=OTHER)
    edit_state(d, blocked={"reason": "x", "at": (d / "spec.md").stat().st_mtime + 30})
    r = by(repo, OTHER, "resume", str(d))
    assert r.returncode == 0, out(r)
    assert stopped(repo, OTHER) and hook(repo, "stop.py", SESSION) is None


def test_the_session_that_reopens_a_done_spec_takes_over(repo):
    d = locked(repo)
    edit_state(d, phase="done")
    say(d, session=OTHER)
    r = by(repo, OTHER, "approve", str(d), "--by", "human")
    assert (state(d)["phase"], state(d)["session"]) == ("building", OTHER), out(r)


def test_a_refused_command_does_not_rewrite_a_done_spec(repo):
    d = locked(repo)
    edit_state(d, phase="done")
    before = (d / "state.json").read_bytes()
    assert by(repo, OTHER, "qa", str(d)).returncode == 1
    assert (d / "state.json").read_bytes() == before


def test_another_session_sees_how_far_the_spec_went(repo):
    d = green(repo)
    text = start_text(repo, OTHER)
    assert "別の会話が進めている" in text and "lock=済、評価=済、check=通った" in text
    assert run(repo, "merge", str(d)).returncode == 0
    text = start_text(repo, OTHER)
    assert "別の会話が進めている" in text and "マージ済み" in text
    assert "別の会話が進めている" not in start_text(repo, SESSION)


def test_the_spec_of_this_session_is_shown_first(repo):
    for i in range(9):
        edit_state(approved(repo, name=f"2026-01-01-other-{i}"), session=OTHER)
    approved(repo, name="2026-02-02-mine")
    text = start_text(repo, SESSION)
    assert "2026-02-02-mine" in text and text.index("2026-02-02-mine") < text.index("2026-01-01-other-0")


def test_the_session_is_told_to_finish_only_when_it_will_be_stopped(repo):
    d = approved(repo)
    assert "通るまで終えない" not in start_text(repo, OTHER)
    assert "通るまで終えない" in start_text(repo, SESSION)
    edit_state(d, session=None)
    assert "通るまで終えない" in start_text(repo, OTHER)


def test_the_session_that_merges_a_done_spec_again_takes_over(repo):
    d = green(repo)
    edit_state(d, phase="done")
    r = by(repo, OTHER, "merge", str(d))
    assert (state(d)["phase"], state(d)["session"]) == ("merged", OTHER), out(r)


def test_a_spec_whose_progress_cannot_be_read_is_still_shown_as_another_sessions(repo):
    edit_state(approved(repo), green=[])
    edit_state(approved(repo, name="2026-01-02-broken"), green=["x"])
    text = start_text(repo, OTHER)
    assert "状態を読めなかった" in text and text.count("別の会話が進めている") == 2


@pytest.mark.parametrize("phase", ["building", "done"])
def test_a_long_command_does_not_take_the_spec_back(repo, phase):
    """命令の間に、もう片方の会話が承認し直して引き継いだら、命令が終わっても戻さない（終わった spec に打った merge の途中で試す）。"""
    d = green(repo)
    say(d, session=OTHER)
    edit_state(d, phase=phase)
    gh = Path(shutil.which("gh"))
    takeover = f"CLAUDE_CODE_SESSION_ID={OTHER} '{sys.executable}' '{AUTOPILOT}' approve '{d}' --by human"
    gh.write_text(gh.read_text(encoding="utf-8").replace('"pr merge") exit', f'"pr merge") {takeover}; exit'), encoding="utf-8")
    r = run(repo, "merge", str(d))
    assert state(d)["session"] == OTHER, out(r)


def test_a_long_check_of_a_done_spec_does_not_take_it_from_the_session_that_approves_it_again(repo):
    """終わった spec に別の会話が check を打つ間に、元の会話が承認し直しても、check を打っただけの会話に替わらない。"""
    d = locked(repo)
    say(d)
    edit_state(d, phase="done")
    script = "import sys; sys.path.insert(0, sys.argv[1]); import os, subprocess, autopilot\n" \
             "def slow(a):\n    subprocess.run([sys.executable, sys.argv[2], 'approve', sys.argv[3], '--by', 'human'], env={**os.environ, 'CLAUDE_CODE_SESSION_ID': 's1'}, check=True)\n    return 1\n" \
             "autopilot.cmd_check = slow\nsys.exit(autopilot.main(['check', sys.argv[3]]))\n"
    r = subprocess.run([sys.executable, "-c", script, str(AUTOPILOT.parent), str(AUTOPILOT), str(d)], cwd=repo, capture_output=True, text=True, env={**os.environ, "CLAUDE_CODE_SESSION_ID": OTHER})
    assert (state(d)["phase"], state(d)["session"]) == ("building", SESSION), out(r)


def test_the_session_that_blocks_a_done_spec_takes_over(repo):
    d = locked(repo)
    edit_state(d, phase="done")
    assert by(repo, OTHER, "block", str(d), "--reason", "x").returncode == 0
    assert (state(d)["phase"], state(d)["session"]) == ("blocked", OTHER)
