"""#407: 目的の記録 sessions/<id>.goals.json が深い入れ子（RecursionError）のとき、
approve --goal は traceback で落ちず、元の型名を書いた NOTE を出して中身を残し、今の親だけで承認する。Stop hook は元の型名で 1 回止める。"""
import json
import os
import sys
from pathlib import Path

import pytest

from test_autopilot import PLUGIN, repo, run, state  # noqa: F401
from test_goal import goal_approve, large_goal
from test_goal_stop import goal_with_children, human_row, stop
from test_lineup_missing_state import deep  # noqa: F401（深い入れ子の fixture を使い回す）

sys.path.insert(0, str(PLUGIN / "scripts"))


def goals_json():
    return Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "sessions" / "s1.goals.json"


def break_goals(text):
    f = goals_json()
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")
    return f


def test_approve_goal_goes_on_with_a_note_naming_recursion_error_and_keeps_the_deep_record_aside(repo, deep):
    d = large_goal(repo)
    f = break_goals(deep)
    r = goal_approve(repo, d)
    assert r.returncode == 0 and "Traceback" not in r.stderr, r.stdout + r.stderr
    notes = [x for x in r.stdout.splitlines() if x.startswith("NOTE") and "goals.json" in x]
    kept = list(f.parent.glob("s1.goals.json.broken-*"))
    assert len(notes) == 1 and "RecursionError" in notes[0] and len(kept) == 1 and kept[0].name in notes[0], r.stdout
    assert kept[0].read_text(encoding="utf-8") == deep
    assert json.loads(f.read_text(encoding="utf-8")) == [str(d.resolve())]
    assert state(d)["phase"] == "discovery" and "goal" in state(d)


def test_recorded_goals_wraps_a_deeply_nested_record_in_a_value_error_with_the_original_type_and_keeps_json_decode_error(repo, deep):
    from goal import recorded_goals
    break_goals(deep)
    with pytest.raises(ValueError, match="RecursionError"):
        recorded_goals("s1")
    break_goals("{broken")
    with pytest.raises(json.JSONDecodeError):
        recorded_goals("s1")


def test_stop_hook_still_stops_for_the_reason_that_goals_json_cannot_be_read_with_recursion_error(repo, deep, tmp_path):
    goal_with_children(repo, ("c1", "R1", "done"), ("c2", "R2", "discovery"))
    break_goals(deep)
    first = stop(repo, tmp_path, human_row())
    assert first.get("decision") == "block" and "RecursionError" in first["reason"] and "goals.json" in first["reason"], first
