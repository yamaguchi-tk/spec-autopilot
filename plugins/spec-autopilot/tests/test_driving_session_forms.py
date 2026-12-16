"""進めている会話の記録が壊れている・書けないとき。"""
import json

import pytest

from test_driving_session import OTHER, by, stopped
from test_min_fixtures import SESSION, approved, commit, edit_state, green, make_spec, out, repo, run  # repo は fixture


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
    assert r.returncode == 1 and "Traceback" not in out(r) and "進めている会話を state.json に書けなかった" in out(r)


def test_the_session_is_recorded_when_the_command_starts(repo):
    """長い check の途中で別の会話が引き継いだら、check が終わっても戻さない。"""
    d = approved(repo)
    seen = repo / "seen.json"
    accept = f"import shutil\nshutil.copy({str(d / 'state.json')!r}, {str(seen)!r})\nraise SystemExit(1)\n"
    commit(repo, {"tests/accept_r1.py": accept}, "state.json を写すテスト")
    by(repo, OTHER, "lock", str(d))
    assert json.loads(seen.read_text(encoding="utf-8"))["session"] == OTHER
