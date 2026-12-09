"""#399: セッションの記録 sessions/<id>.json が深い入れ子（RecursionError）か並びでない JSON（ValueError）のとき、
読む源（recorded_specs）が ValueError に包み、受けない読み手（next・approve --queue・lint --queue）は traceback で落ちず 1 行で断る。"""
import os
import sys
from pathlib import Path

import pytest

from test_autopilot import PLUGIN, repo, run, state, user_says  # noqa: F401
from test_lineup import decision, line, queue, spec
from test_lineup_missing_state import deep  # noqa: F401（深い入れ子の fixture を使い回す）

sys.path.insert(0, str(PLUGIN / "scripts"))

KINDS = [("deep", "RecursionError"), ('{"a": 1}', "ValueError")]


def break_record(body, deep_text):
    f = Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "sessions" / "s1.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(deep_text if body == "deep" else body, encoding="utf-8")
    return f


def errors_of(out):
    return [x for x in out.splitlines() if x.startswith("ERROR")]


@pytest.mark.parametrize("body, name", KINDS)
def test_next_refuses_with_one_error_line_naming_the_record_and_the_original_type_without_starting_any_spec(repo, deep, body, name):
    a, b = spec(repo, "a"), spec(repo, "b")
    queue(repo, a, b)
    f = break_record(body, deep)
    r = line(repo, "next")
    assert r.returncode == 1 and "Traceback" not in r.stderr, r.stdout + r.stderr
    errs = errors_of(r.stdout)
    assert len(errs) == 1 and "記録が読めない" in errs[0] and name in errs[0] and str(f) in errs[0], r.stdout
    assert state(a)["phase"] == "queued" and state(b)["phase"] == "queued"


@pytest.mark.parametrize("cmd", ["approve", "lint"])
@pytest.mark.parametrize("body, name", KINDS)
def test_queue_refuses_with_one_error_line_naming_the_original_type_when_the_session_record_cannot_be_read(repo, deep, cmd, body, name):
    a = spec(repo, "a")
    queue(repo, a)
    break_record(body, deep)
    c = spec(repo, "c")
    user_says(repo)
    args = ["approve", str(c), "--by", "OK", "--queue"] if cmd == "approve" else ["lint", str(c), "--queue"]
    r = run(repo, *args)
    out = r.stdout + r.stderr
    assert r.returncode != 0 and "Traceback" not in r.stderr, out
    errs = errors_of(out)
    assert len(errs) == 1 and "記録が読めない" in errs[0] and name in errs[0], out
    assert state(c)["phase"] == "discovery"


@pytest.mark.parametrize("body, name", KINDS)
def test_stop_hook_still_stops_for_the_reason_that_the_session_record_cannot_be_read_with_the_original_type(repo, deep, body, name):
    a = spec(repo, "a")
    queue(repo, a)
    break_record(body, deep)
    out = decision(repo)
    assert out.get("decision") == "block" and f"記録が読めない（{name}）" in out["reason"], out


def test_reapproving_after_a_block_goes_on_and_rewrites_the_record_with_only_that_spec_when_the_record_is_deeply_nested(repo, deep):
    a, b = spec(repo, "a"), spec(repo, "b")
    queue(repo, a, b)
    assert line(repo, "next").returncode == 0
    r = run(repo, "block", str(a), "--req", "R1", "--reason", "差分の外のテストが赤い", "--evidence", "ci", "--outside")
    assert r.returncode == 0, r.stdout + r.stderr
    break_record("deep", deep)
    user_says(repo)
    r = run(repo, "approve", str(a), "--by", "OK")
    assert r.returncode == 0 and "Traceback" not in r.stderr, r.stdout + r.stderr
    assert state(a)["phase"] == "building"
    from test_lineup import record
    assert record() == [str(a.resolve())]


def test_recorded_specs_wraps_a_deeply_nested_record_in_a_value_error_with_the_original_type_and_keeps_json_decode_error(repo, deep):
    import json
    from session import recorded_specs
    break_record("deep", deep)
    with pytest.raises(ValueError, match="RecursionError"):
        recorded_specs("s1")
    break_record("{broken", deep)
    with pytest.raises(json.JSONDecodeError):
        recorded_specs("s1")


def test_release_note_names_the_original_type_when_the_record_is_deeply_nested(repo, deep, monkeypatch, capsys):
    from session import release
    a = spec(repo, "a")
    queue(repo, a)
    break_record("deep", deep)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "s1")
    release(a)
    out = capsys.readouterr().out
    assert "外せなかった（RecursionError）" in out, out
