"""PR #331・#332 で持ち越した low（goal.at が読めない親の子の数え方・goal.record の書き込みの順・問いの種類の値の写し）を確かめる。"""
import fcntl
import json
import os
import sys
import threading
import time
from pathlib import Path

import pytest

from test_advisor_approval import both_ran, out, subagent_ran, touch_spec
from test_autopilot import PLUGIN, init_spec, repo, run, state, user_says  # noqa: F401
from test_goal_child import child_spec, parent_goal, queue_by_advisor
from test_goal_done import family, rows
from test_goal_satisfied import set_goal_at
from test_goal_stop import demand

for sub in ("hooks", "scripts"):
    sys.path.insert(0, str(PLUGIN / sub))
import goal  # noqa: E402
import session_start  # noqa: E402
import stop  # noqa: E402

NOT_READABLE = [(), (float("nan"),), (float("inf"),)]
IDS = ["missing", "nan", "inf"]


def advisor_said_no_about(repo, slug="child"):
    parent = parent_goal(repo)
    d = child_spec(repo, parent, slug, reqs="R2")
    subagent_ran("fable-advisor", "承認: 否\n", asked=d)
    return parent, d


@pytest.mark.parametrize("at", NOT_READABLE, ids=IDS)
def test_remaining_does_not_count_a_child_with_a_no_when_the_parent_goal_at_is_unreadable(repo, at):
    """R1: 読めない at は 0 時から数える（child_errors と同じ）ので、否の記録のある子は残る子に入らない。"""
    parent, d = advisor_said_no_about(repo)
    set_goal_at(parent, *at)
    children, _ = goal.remaining(parent, "s1")
    assert d.name not in children


@pytest.mark.parametrize("at", NOT_READABLE, ids=IDS)
def test_stop_hook_does_not_demand_a_child_with_a_no_when_the_parent_goal_at_is_unreadable(repo, tmp_path, at):
    """R1 の入口: Stop hook の求めの reason に、否の記録のある子の名前は出ず、残る子だけが出る。"""
    parent, no_child = advisor_said_no_about(repo, "c1")
    open_child = child_spec(repo, parent, "c2", reqs="R1")
    set_goal_at(parent, *at)
    reason = demand(repo, tmp_path)
    assert open_child.name in reason and no_child.name not in reason, reason


def test_remaining_still_counts_a_child_whose_no_is_before_the_parent_goal_at(repo):
    parent = init_spec(repo, "parent")
    d = child_spec(repo, parent, "child", reqs="R2")
    subagent_ran("fable-advisor", "承認: 否\n", asked=d)
    user_says(repo, prompt="目的 OK")
    assert run(repo, "approve", str(parent), "--by", "目的 OK", "--goal").returncode == 0
    children, _ = goal.remaining(parent, "s1")
    assert children == [d.name]


def write_state(d, **changes):
    s = state(d)
    s.update(changes)
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")


def test_goal_record_waits_for_the_lock_of_the_spec_directory_and_keeps_what_the_lock_holder_wrote(repo):
    """R1: goal --satisfied が親のロックを持つ間、record は書かず、外れた後に読み直した state.json に goal だけを当てる（別のキーは残る）。"""
    parent = parent_goal(repo)
    fd = os.open(parent, os.O_RDONLY)
    fcntl.flock(fd, fcntl.LOCK_EX)
    t = threading.Thread(target=goal.record, args=(parent, "再承認", "sha-new"))
    try:
        t.start()
        time.sleep(0.3)
        assert state(parent)["goal"]["by"] == "目的 OK" and t.is_alive()  # ロックが外れるまで書かない
        write_state(parent, other_key={"kept": True})  # ロックを持つ側が書く分
    finally:
        os.close(fd)
    t.join(5)
    s = state(parent)
    assert not t.is_alive() and s["goal"]["by"] == "再承認" and s["goal"]["scope_sha256"] == "sha-new"
    assert s["phase"] == "discovery" and s["other_key"] == {"kept": True}


def test_goal_record_does_not_write_the_goal_when_the_phase_read_inside_the_lock_is_done(repo):
    """R1: ロックの中で読み直した phase が discovery でなければ、record は goal を書き直さず False を返す。"""
    parent = parent_goal(repo)
    write_state(parent, phase="done", satisfied_elsewhere=[{"req": "R2", "by": "PR 1", "at": 1.0}])
    assert goal.record(parent, "再承認", "sha-new") is False
    s = state(parent)
    assert s["goal"]["by"] == "目的 OK" and s["phase"] == "done" and s["satisfied_elsewhere"][0]["by"] == "PR 1"


def test_approve_goal_cli_waits_for_the_lock_of_the_spec_directory_and_keeps_the_done_the_lock_holder_wrote(repo):
    """R1 の入口: ロックを持つ間に approve --goal を打つと、phase を読んだ後 record のロック待ちに入る。ロックの中で done になったら rc 1 で断り、goal を書き直さず done と satisfied_elsewhere を残す。"""
    parent = parent_goal(repo)
    user_says(repo, prompt="再承認")
    goals = goal.goals_file("s1")
    before = goals.stat().st_mtime_ns
    result = []
    t = threading.Thread(target=lambda: result.append(run(repo, "approve", str(parent), "--by", "再承認", "--goal")))
    fd = os.open(parent, os.O_RDONLY)
    fcntl.flock(fd, fcntl.LOCK_EX)
    try:
        t.start()
        deadline = time.time() + 15
        while goals.stat().st_mtime_ns == before and time.time() < deadline:  # CLI が phase を読み goals.json を書き直した（次が record のロック待ち）
            time.sleep(0.02)
        assert goals.stat().st_mtime_ns != before, "CLI が record の手前まで進まなかった"
        time.sleep(0.3)
        assert t.is_alive() and state(parent)["goal"]["by"] == "目的 OK"  # ロックが外れるまで書かない
        write_state(parent, phase="done", satisfied_elsewhere=[{"req": "R2", "by": "PR 1", "at": 1.0}])
    finally:
        os.close(fd)
    t.join(15)
    (r,) = result
    s = state(parent)
    assert r.returncode == 1 and "discovery" in out(r) and "phase=done" in out(r), out(r)
    assert s["phase"] == "done" and s["satisfied_elsewhere"][0]["by"] == "PR 1" and s["goal"]["by"] == "目的 OK"


@pytest.mark.parametrize("at", NOT_READABLE, ids=IDS)
def test_child_is_refused_for_a_no_from_before_the_approval_when_the_parent_goal_at_is_unreadable(repo, at):
    """R3: goal.at が読めない親の子は、承認の前の否も 0 時から全部数えて断る（読める at なら通る否）。"""
    parent = init_spec(repo, "parent")
    d = child_spec(repo, parent, "child")
    subagent_ran("fable-advisor", "承認: 否\n", asked=d)
    user_says(repo, prompt="目的 OK")
    assert run(repo, "approve", str(parent), "--by", "目的 OK", "--goal").returncode == 0
    set_goal_at(parent, *at)
    touch_spec(d)
    both_ran(asked=d)
    r = queue_by_advisor(repo, d)
    assert r.returncode == 1 and "否を返している" in r.stdout and state(d)["phase"] == "discovery", out(r)


@pytest.mark.parametrize("ago, want", [(600, (9.9, 10.5)), (None, None)], ids=["readable", "nan"])
def test_goal_done_row_counts_active_min_from_the_goal_at_and_leaves_it_empty_when_unreadable(repo, ago, want):
    """R3: 親を done にする行の active_min は goal.at から数える。読めなければ数えない（None）。"""
    parent, _ = family(repo, [("done", "R1"), ("done", "R2")])
    set_goal_at(parent, time.time() - ago if ago else float("nan"))
    assert run(repo, "goal", str(parent)).returncode == 0
    (row,) = rows()
    assert (row["active_min"] is None) if want is None else (want[0] <= row["active_min"] <= want[1])


def kinds_match(kinds, text):
    """問いの種類の値が、「・」で並べた形か「」で括って並べた形で、この順に写されているか。"""
    return "・".join(kinds) in text or "「" + "」「".join(kinds) + "」" in text


def kind_copies():
    ret = (PLUGIN / "references" / "stages" / "return.md").read_text(encoding="utf-8")
    spec = (PLUGIN / "commands" / "spec.md").read_text(encoding="utf-8")
    item7 = next(x for x in spec.splitlines() if x.startswith("7. 問う文は"))
    return {"return.md": ret, "commands/spec.md 問いの書き方の 7": item7, "session_start.py ADVISE": session_start.ADVISE}


@pytest.mark.parametrize("name", ["return.md", "commands/spec.md 問いの書き方の 7", "session_start.py ADVISE"])
def test_question_kinds_written_in_the_docs_match_stop_question_kinds_in_order(name):
    """R6: 問いの種類の値の写しは、stop.QUESTION_KINDS と同じ値・同じ順（値は文書に写さず stop.py から読む）。"""
    assert kinds_match(stop.QUESTION_KINDS, kind_copies()[name])


def test_question_kinds_check_fails_for_a_swapped_or_added_kind():
    text = kind_copies()["return.md"]
    assert not kinds_match(tuple(reversed(stop.QUESTION_KINDS)), text)
    assert not kinds_match((*stop.QUESTION_KINDS, "新しい種類"), text)


def test_stop_pushback_writes_the_question_kinds_from_stop_question_kinds(repo, tmp_path, monkeypatch):
    """R2: 問いの形の不足で押し返す文の値は stop.QUESTION_KINDS から組む（差し替えると文の値も変わり、元の値は出ない）。"""
    from types import SimpleNamespace

    from test_goal_stop import human_row, write_transcript
    from test_question_shape import ASK, reply

    record_file = tmp_path / "s1.json"
    record_file.write_text("[]", encoding="utf-8")
    autopilot = SimpleNamespace(session_file=lambda sid: record_file)
    payload = {"session_id": "s1", "transcript_path": str(write_transcript(tmp_path, human_row(), reply(ASK)))}
    monkeypatch.setattr(stop, "QUESTION_KINDS", ("甲の種類", "乙の種類", "丙の種類"))
    text = stop.question_demand(autopilot, payload)
    assert text and "甲の種類・乙の種類・丙の種類" in text and "「甲の種類」「乙の種類」「丙の種類」" in text, text
    assert "人しか知らない事実" not in text


def test_stop_pushback_does_not_write_the_count_of_question_kinds_when_kinds_are_four(repo, tmp_path, monkeypatch):
    """R1: QUESTION_KINDS を 4 つの値に差し替えても、押し返す文は元の数「3 つの種類」を書かず、4 つの値を挙げる。"""
    from types import SimpleNamespace

    from test_goal_stop import human_row, write_transcript
    from test_question_shape import ASK, reply

    record_file = tmp_path / "s1.json"
    record_file.write_text("[]", encoding="utf-8")
    autopilot = SimpleNamespace(session_file=lambda sid: record_file)
    payload = {"session_id": "s1", "transcript_path": str(write_transcript(tmp_path, human_row(), reply(ASK)))}
    monkeypatch.setattr(stop, "QUESTION_KINDS", ("甲の種類", "乙の種類", "丙の種類", "丁の種類"))
    text = stop.question_demand(autopilot, payload)
    assert text and "甲の種類・乙の種類・丙の種類・丁の種類" in text, text
    assert "3 つの種類" not in text and "問わずに進" in text, text
