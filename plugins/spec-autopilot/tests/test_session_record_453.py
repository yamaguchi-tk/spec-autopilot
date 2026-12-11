"""#453: セッション B が spec の自走を引き受けた（approve・resume・adopt・light.py approve）とき、
ほかのセッション A の記録 sessions/<A>.json から spec が外れ、A の Stop hook は止めなくなる。
A のほかの spec と、`<id>.json` でないファイル（.host.json・.prompt.json）は変えない。A の記録が読めない・書けないときは、引き受けを止めずに NOTE の 1 行を出す。"""
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from test_autopilot import PLUGIN, init_spec, repo, run, stop_hook, user_says  # noqa: F401（repo は fixture）
from test_lineup_missing_state import deep  # noqa: F401（深い入れ子の fixture）

LIGHT = PLUGIN / "scripts" / "light.py"


def sessions():
    return Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "sessions"


def put(session, rows):
    f = sessions() / f"{session}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(rows if isinstance(rows, str) else json.dumps(rows), encoding="utf-8")
    return f


def held(session):
    return json.loads((sessions() / f"{session}.json").read_text(encoding="utf-8"))


def blocks(repo, session, cwd=None):
    out = stop_hook(cwd or repo, {"session_id": session}).stdout
    return bool(out.strip()) and json.loads(out).get("decision") == "block"


def building(repo, session="sessA"):
    d = init_spec(repo)
    user_says(repo, session)
    assert run(repo, "approve", str(d), "--by", "OK", session=session).returncode == 0
    return d


def notes(out):
    return [x for x in out.splitlines() if x.startswith("NOTE") and "外せなかった" in x]


def test_adopt_moves_the_spec_from_the_first_session_record_to_the_second_and_only_the_second_stop_hook_blocks(repo, tmp_path):
    d = building(repo)
    assert blocks(repo, "sessA")
    r = run(repo, "adopt", str(d), session="sessB")
    assert r.returncode == 0, r.stdout + r.stderr
    assert held("sessA") == [] and held("sessB") == [str(d.resolve())]
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    assert not blocks(repo, "sessA") and not blocks(elsewhere, "sessA")
    assert blocks(elsewhere, "sessB")


def test_approve_resume_and_light_approve_also_take_the_spec_out_of_the_first_session_record(repo):
    def by_approve():
        d = init_spec(repo, "viaapprove")
        put("sessA", [str(d.resolve())])
        user_says(repo, "sessB")
        assert run(repo, "approve", str(d), "--by", "OK", session="sessB").returncode == 0
        return d

    def by_resume():
        d = init_spec(repo, "viaresume")
        user_says(repo, "sessA")
        assert run(repo, "approve", str(d), "--by", "OK", session="sessA").returncode == 0
        assert run(repo, "wait", str(d), "--reason", "deploy の確認", session="sessA").returncode == 0
        user_says(repo, "sessB")
        assert run(repo, "resume", str(d), session="sessB").returncode == 0
        return d

    def by_light():
        d = init_spec(repo, "vialight")
        put("sessA", [str(d.resolve())])
        env = {**os.environ, "CLAUDE_CODE_SESSION_ID": "sessB"}
        r = subprocess.run([sys.executable, str(LIGHT), "approve", str(d), "--source", "Issue #1 の受入条件"], cwd=repo, capture_output=True, text=True, env=env)
        assert r.returncode == 0, r.stdout + r.stderr
        return d

    for entry in (by_approve, by_resume, by_light):
        d = entry()
        assert str(d.resolve()) not in held("sessA"), entry.__name__
        assert str(d.resolve()) in held("sessB"), entry.__name__


def test_taking_over_keeps_the_other_specs_of_the_first_session_and_the_files_that_are_not_records(repo):
    d = building(repo)
    other = repo / "docs" / "specs" / "other-spec"
    put("sessA", [str(other), str(d.resolve())])
    files = {"sessA.host.json": '{"host": 1}', "sessA.prompt.json": '{"at": 2}', "sessC.json": json.dumps([str(other)])}
    for name, body in files.items():
        (sessions() / name).write_text(body, encoding="utf-8")
    before = {n: (sessions() / n).stat().st_mtime_ns for n in ("sessC.json",)}
    r = run(repo, "adopt", str(d), session="sessB")
    assert r.returncode == 0, r.stdout + r.stderr
    assert held("sessA") == [str(other)]
    for name, body in files.items():
        assert (sessions() / name).read_text(encoding="utf-8") == body, name
    assert (sessions() / "sessC.json").stat().st_mtime_ns == before["sessC.json"]  # spec を含まない記録は書き直さない
    assert not list(sessions().glob("*.tmp"))


@pytest.mark.parametrize("body, name", [("{broken", "JSONDecodeError"), ("deep", "RecursionError"), ('{"a": 1}', "ValueError")])
def test_adopt_goes_on_and_notes_one_line_with_the_session_id_and_type_when_another_record_cannot_be_read(repo, deep, body, name):
    d = building(repo)
    f = put("sessA", deep if body == "deep" else body)
    bad = f.read_text(encoding="utf-8")
    r = run(repo, "adopt", str(d), session="sessB")
    assert r.returncode == 0, r.stdout + r.stderr
    assert f.read_text(encoding="utf-8") == bad
    assert str(d.resolve()) in held("sessB")
    ns = notes(r.stdout)
    assert len(ns) == 1 and "sessA" in ns[0] and name in ns[0], r.stdout
    assert os.environ["SPEC_AUTOPILOT_HOME"] not in r.stdout + r.stderr


@pytest.mark.skipif(hasattr(os, "geteuid") and os.geteuid() == 0, reason="root では chmod で書けなくならない")
def test_adopt_goes_on_and_notes_one_line_when_the_record_directory_is_read_only_and_leaves_the_record_as_it_was(repo):
    d = building(repo)
    f = put("sessA", [str(d.resolve())])
    put("sessB", [])
    before = f.read_text(encoding="utf-8")
    sessions().chmod(stat.S_IRUSR | stat.S_IXUSR)
    try:
        r = run(repo, "adopt", str(d), session="sessB")
    finally:
        sessions().chmod(stat.S_IRWXU)
    assert r.returncode == 0, r.stdout + r.stderr
    assert f.read_text(encoding="utf-8") == before
    assert held("sessB") == [str(d.resolve())]
    ns = notes(r.stdout)
    assert len(ns) == 1 and "sessA" in ns[0] and "PermissionError" in ns[0], r.stdout
    assert os.environ["SPEC_AUTOPILOT_HOME"] not in r.stdout + r.stderr
    assert not list(sessions().glob("*.tmp"))
