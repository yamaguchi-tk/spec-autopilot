"""目的の spec の残りの子を Stop hook が求めること（cna-3 の R2）を、入口（Stop hook の CLI・approve --goal・watch.py）から確かめる。
求めの本文は hook が出した reason をそのまま transcript に写す（Stop hook の押し返しの行の形）。"""
import json
import sys
import time

import pytest

from test_advisor_approval import subagent_ran
from test_autopilot import PLUGIN, init_spec, repo, run, state, stop_hook, user_says  # noqa: F401
from test_goal_child import child_spec, parent_goal
from test_watch import home

sys.path.insert(0, str(PLUGIN / "scripts"))


def set_phase(d, phase):
    s = state(d)
    s["phase"] = phase
    if phase == "blocked":
        s["blocked"] = {"req": "R1", "reason": "x", "evidence": "y", "at": time.time()}
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")


def goal_with_children(repo, *children):
    """親（R1・R2 の目的の spec）と、子の [(slug, 親の要件, phase)]。子のディレクトリの並びを返す。"""
    parent = parent_goal(repo)
    kids = []
    for slug, reqs, phase in children:
        c = child_spec(repo, parent, slug, reqs=reqs)
        set_phase(c, phase)
        kids.append(c)
    return parent, kids


def human_row():
    return {"type": "user", "origin": {"kind": "human"}, "message": {"role": "user", "content": "目的 OK"}}


def feedback_row(reason):
    return {"type": "user", "isMeta": True, "message": {"role": "user", "content": "Stop hook feedback:\n" + reason}}


def write_transcript(tmp_path, *rows):
    path = tmp_path / "main.jsonl"
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return path


def stop(repo, tmp_path, *rows, session="s1", active=False, transcript=None):
    """transcript に rows を置いて Stop hook を 1 回回し、出力の JSON（出なければ {}）を返す。"""
    path = transcript or write_transcript(tmp_path, *rows)
    r = stop_hook(repo, {"session_id": session, "transcript_path": str(path), "stop_hook_active": active})
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout) if r.stdout.strip() else {}


def demand(repo, tmp_path):
    """feedback の無い turn の最初の停止で出る求めの reason。"""
    out = stop(repo, tmp_path, human_row())
    assert out.get("decision") == "block", out
    return out["reason"]


def test_stop_demands_the_remaining_child_and_the_next_step_for_a_goal_of_this_session(repo, tmp_path):
    parent, (c1, c2) = goal_with_children(repo, ("c1", "R1", "done"), ("c2", "R2", "discovery"))
    reason = demand(repo, tmp_path)
    assert c2.name in reason and c1.name not in reason and "lineup.py next" in reason and "--by-advisor" in reason
    other = stop(repo, tmp_path, human_row(), session="s2")  # 目的を承認していない別のセッションは求められない
    assert other.get("decision") != "block"


def test_stop_demands_a_requirement_of_the_parent_that_has_no_child(repo, tmp_path):
    goal_with_children(repo, ("c1", "R1", "done"))
    assert "R2" in demand(repo, tmp_path)


@pytest.mark.parametrize("pushed, blocks", [(0, True), (1, True), (2, False), (3, False)])
def test_stop_lets_go_after_the_same_demand_was_pushed_twice_in_a_row(repo, tmp_path, pushed, blocks):
    goal_with_children(repo, ("c1", "R1", "done"), ("c2", "R2", "discovery"))
    reason = demand(repo, tmp_path)
    out = stop(repo, tmp_path, human_row(), *[feedback_row(reason)] * pushed, active=bool(pushed))
    assert (out.get("decision") == "block") == blocks, out


def test_stop_demands_again_when_a_child_moved_and_the_demand_text_changed(repo, tmp_path):
    parent, (c1, c2, c3) = goal_with_children(repo, ("c1", "R1", "done"), ("c2", "R2", "discovery"), ("c3", "R2", "discovery"))
    old = demand(repo, tmp_path)
    assert stop(repo, tmp_path, human_row(), feedback_row(old), feedback_row(old), active=True).get("decision") != "block"
    set_phase(c2, "done")
    new = stop(repo, tmp_path, human_row(), feedback_row(old), feedback_row(old), active=True)
    assert new.get("decision") == "block" and c3.name in new["reason"] and c2.name not in new["reason"]


def test_stop_counts_the_pushes_after_the_last_human_utterance_only(repo, tmp_path):
    goal_with_children(repo, ("c1", "R1", "done"), ("c2", "R2", "discovery"))
    reason = demand(repo, tmp_path)
    rows = [human_row(), feedback_row(reason), feedback_row(reason), human_row()]  # 人の発言の後は 0 回
    assert stop(repo, tmp_path, *rows).get("decision") == "block"


def test_stop_does_not_count_a_push_that_is_a_different_text_among_the_same_ones(repo, tmp_path):
    goal_with_children(repo, ("c1", "R1", "done"), ("c2", "R2", "discovery"))
    reason = demand(repo, tmp_path)
    rows = [human_row(), feedback_row(reason), feedback_row(reason), feedback_row("別の止める理由")]  # 後ろから読んで、含まない行で止める
    assert stop(repo, tmp_path, *rows, active=True).get("decision") == "block"


def test_stop_lets_go_when_the_transcript_cannot_be_read(repo, tmp_path):
    goal_with_children(repo, ("c1", "R1", "done"), ("c2", "R2", "discovery"))
    demand(repo, tmp_path)
    out = stop(repo, tmp_path, transcript=tmp_path / "missing.jsonl")
    assert out.get("decision") != "block"


@pytest.mark.parametrize("phase", ["done", "blocked"])
def test_stop_does_not_demand_when_every_requirement_has_a_done_or_blocked_child(repo, tmp_path, phase):
    goal_with_children(repo, ("c1", "R1", "done"), ("c2", "R2", phase))
    assert stop(repo, tmp_path, human_row()).get("decision") != "block"


def test_stop_does_not_demand_a_child_that_the_advisor_refused(repo, tmp_path):
    parent, (c1, c2) = goal_with_children(repo, ("c1", "R1", "done"), ("c2", "R2", "discovery"))
    assert stop(repo, tmp_path, human_row()).get("decision") == "block"
    subagent_ran("fable-advisor", "承認: 否\n", asked=c2)
    assert stop(repo, tmp_path, human_row()).get("decision") != "block"


def test_stop_blocks_once_when_goals_json_is_broken_and_lets_go_on_the_retry(repo, tmp_path):
    goal_with_children(repo, ("c1", "R1", "done"), ("c2", "R2", "discovery"))
    (home() / "sessions" / "s1.goals.json").write_text("{", encoding="utf-8")
    first = stop(repo, tmp_path, human_row())
    assert first.get("decision") == "block" and "goals.json" in first["reason"]
    assert stop(repo, tmp_path, human_row(), active=True).get("decision") != "block"

