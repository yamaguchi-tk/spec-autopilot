"""docs/specs/2026-12-16-finish-without-nudges の 5 本目の PR の R1〜R4。spec の命令を最後に打った会話だけを、終わる前に止める。"""
import json
import os
import subprocess
import sys

import pytest

from test_min_fixtures import PLUGIN, SESSION, approved, edit_state, green, locked, out, repo, run, state  # repo は fixture

OTHER = "another-session-0002"


def hook(root, name, session, **extra):
    r = subprocess.run([sys.executable, str(PLUGIN / "hooks" / name)], input=json.dumps({"session_id": session, "cwd": str(root), "stop_hook_active": False, **extra}),
                       cwd=root, capture_output=True, text=True, env=dict(os.environ))
    assert r.returncode == 0, out(r)
    return json.loads(r.stdout) if r.stdout.strip() else None


def stopped(root, session):
    answer = hook(root, "stop.py", session)
    return bool(answer) and answer.get("decision") == "block"


def start_text(root, session):
    return hook(root, "session_start.py", session)["hookSpecificOutput"]["additionalContext"]


def by(root, session, *args):
    return run(root, *args, env={"CLAUDE_CODE_SESSION_ID": session})


def test_r1_only_the_session_that_runs_the_spec_is_stopped(repo):
    approved(repo)
    assert hook(repo, "stop.py", OTHER) is None
    assert stopped(repo, SESSION)


def test_r1_a_merged_spec_stops_only_the_session_that_runs_it(repo):
    d = green(repo)
    assert run(repo, "merge", str(d)).returncode == 0
    assert hook(repo, "stop.py", OTHER) is None
    assert stopped(repo, SESSION)


def test_r1_each_spec_stops_its_own_session(repo):
    first = approved(repo)
    second = approved(repo, name="2026-01-02-second")
    by(repo, OTHER, "check", str(second))
    answer = hook(repo, "stop.py", OTHER)
    assert answer["decision"] == "block" and str(second) in answer["reason"] and str(first) not in answer["reason"]
    answer = hook(repo, "stop.py", SESSION)
    assert answer["decision"] == "block" and str(first) in answer["reason"] and str(second) not in answer["reason"]


@pytest.mark.parametrize("args", [("check",), ("review", "--high", "0"), ("lock",), ("qa",), ("merge",)], ids=lambda a: a[0])
def test_r2_the_session_that_ran_the_last_command_takes_over_even_when_it_failed(repo, args):
    d = locked(repo)
    by(repo, OTHER, args[0], str(d), *args[1:])
    assert stopped(repo, OTHER)
    assert hook(repo, "stop.py", SESSION) is None
    by(repo, SESSION, "check", str(d))
    assert stopped(repo, SESSION)
    assert hook(repo, "stop.py", OTHER) is None


def test_r2_reading_the_spec_does_not_take_over(repo):
    d = locked(repo)
    assert by(repo, OTHER, "lint", str(d)).returncode == 0
    by(repo, OTHER, "runs")
    assert hook(repo, "stop.py", OTHER) is None
    assert stopped(repo, SESSION)


def test_r2_the_same_session_does_not_rewrite_the_record(repo):
    d = locked(repo)
    assert state(d)["session"] == SESSION
    before = (d / "state.json").read_bytes()
    assert run(repo, "lock", str(d)).returncode == 1  # 断られる命令は、自分では state.json を書かない
    assert (d / "state.json").read_bytes() == before  # 中身が変わると、進展の無い 2 回目の停止を放せなくなる


def test_r3_a_record_without_a_session_stops_every_session_as_before(repo):
    d = approved(repo)
    s = state(d)
    s.pop("session")
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")
    assert stopped(repo, OTHER)
    assert stopped(repo, SESSION)


@pytest.mark.parametrize("session", ["", "../../etc"])
def test_r3_a_command_without_a_usable_session_id_keeps_the_record(repo, session):
    d = locked(repo)
    by(repo, session, "check", str(d))
    assert state(d)["session"] == SESSION


@pytest.mark.parametrize("session", [None, 5, "", "../../etc"])
def test_r3_a_stop_without_a_usable_session_id_is_stopped_as_before(repo, session):
    approved(repo)
    assert stopped(repo, session)


def test_r4_session_start_tells_another_session_not_to_finish_the_spec(repo):
    d = approved(repo)
    other, mine = start_text(repo, OTHER), start_text(repo, SESSION)
    assert d.name in other and "別の会話が進めている" in other
    assert d.name in mine and "別の会話が進めている" not in mine


def test_r4_a_record_without_a_session_is_shown_as_before(repo):
    d = approved(repo)
    edit_state(d, session=None)
    assert "別の会話が進めている" not in start_text(repo, OTHER)
