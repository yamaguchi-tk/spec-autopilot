"""#410 の 1 本目: 深い入れ子の JSON（RecursionError）を、transcript・runlog・watch の 6 か所が壊れた JSON と同じ扱いにする。
包む関数 stages.loads は ValueError をそのまま上げ、それ以外の例外を元の型名を入れた ValueError に包む。"""
import json
import sys
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLUGIN / "scripts"))
import runlog  # noqa: E402
import stages  # noqa: E402
import state as state_layer  # noqa: E402（tests のヘルパ関数 state と名前が重なるので別名）
import transcript  # noqa: E402
import watch  # noqa: E402

DEEP = "[" * 200000
DEEP_OBJECT = '{"a":' * 200000 + "1" + "}" * 200000


def agent_state(tmp_path, deadline=None):
    return {"interim": set(), "subagents": tmp_path, "started": {}, "rows": {}, "deadline": deadline}


def test_stages_loads_wraps_a_deeply_nested_json_in_a_value_error_naming_recursion_error():
    with pytest.raises(ValueError, match=r"transcript が読めない（RecursionError）") as e:
        stages.loads(DEEP, "transcript")
    assert isinstance(e.value.__cause__, RecursionError)


def test_stages_loads_raises_a_broken_json_as_the_original_json_decode_error_and_returns_a_parsed_value_as_it_is():
    with pytest.raises(json.JSONDecodeError):
        stages.loads("{")
    assert stages.loads('{"a": [1, null]}') == {"a": [1, None]}
    assert stages.loads("[1]") == [1]


def test_transcript_record_returns_none_for_a_deeply_nested_line_as_for_a_broken_line():
    assert transcript._record(DEEP) is None
    assert transcript._record("{") is None
    assert transcript._record("[1]") is None
    assert transcript._record('{"type": "user"}') == {"type": "user"}
    assert transcript._record('{"isSidechain": true}') is None


def test_transcript_finished_at_returns_none_for_a_deeply_nested_meta_json_as_for_a_broken_one(tmp_path):
    meta = tmp_path / "agent-a1.meta.json"
    for body in (DEEP, "{", "[1]", '{"finished": null}'):
        meta.write_text(body, encoding="utf-8")
        assert transcript._finished_at(agent_state(tmp_path), "a1") is None, body[:10]
    meta.write_text('{"finished": true}', encoding="utf-8")
    assert transcript._finished_at(agent_state(tmp_path), "a1") == meta.stat().st_mtime


def test_transcript_last_row_skips_a_deeply_nested_row_and_keeps_the_other_rows(tmp_path):
    rows = [DEEP, "{", "[1]", json.dumps({"timestamp": "2026-12-10T00:00:00Z"}), DEEP]
    (tmp_path / "agent-a1.jsonl").write_text("\n".join(rows) + "\n", encoding="utf-8")
    assert transcript._last_row(agent_state(tmp_path), "a1") == transcript._iso_epoch("2026-12-10T00:00:00Z")


def test_runlog_readable_skips_a_deeply_nested_line_and_returns_the_other_lines(tmp_path):
    f = tmp_path / "runs.jsonl"
    f.write_text("\n".join([json.dumps({"kind": "done", "n": 1}), DEEP, "{", "[1]", json.dumps({"kind": "block", "n": 2})]) + "\n", encoding="utf-8")
    assert list(runlog.readable(f)) == [{"kind": "done", "n": 1}, {"kind": "block", "n": 2}]


def test_watch_load_returns_an_empty_dict_for_a_deeply_nested_host_record_as_for_a_broken_one(tmp_path):
    f = tmp_path / "s.host.json"
    for body in (DEEP, "{", "[1]", "null"):
        f.write_text(body, encoding="utf-8")
        assert watch.load(f) == {}, body[:10]
    f.write_text('{"pid": 7}', encoding="utf-8")
    assert watch.load(f) == {"pid": 7}
    assert watch.load(tmp_path / "missing.json") == {}


def test_watch_limited_returns_false_for_a_deeply_nested_log_as_for_a_broken_one(tmp_path):
    log = tmp_path / "wake.log"
    for body in (DEEP_OBJECT, "{", "[1]", "no json"):
        log.write_text(body, encoding="utf-8")
        assert watch.limited(log) is False, body[:10]
    log.write_text('out {"is_error": true}', encoding="utf-8")
    assert watch.limited(log) is True


def test_load_state_keeps_the_exception_types_sentences_and_why_for_every_form_of_state_json(tmp_path):
    cases = [("{}", None, None), ("{", json.JSONDecodeError, None), ("[1]", ValueError, "state.json が object でない"),
             (DEEP, ValueError, "state.json が読めない（RecursionError）")]
    for body, exc, sentence in cases:
        (tmp_path / "state.json").write_text(body, encoding="utf-8")
        if exc is None:
            assert state_layer.load_state(tmp_path) == {}
            continue
        with pytest.raises(exc) as e:
            state_layer.load_state(tmp_path)
        assert sentence is None or str(e.value) == sentence
        assert state_layer.why(e.value) == ("RecursionError" if body == DEEP else type(e.value).__name__)
    (tmp_path / "state.json").write_bytes(b"\xff\xfe")
    with pytest.raises(UnicodeDecodeError):
        state_layer.load_state(tmp_path)
    with pytest.raises(FileNotFoundError):
        state_layer.load_state(tmp_path / "none")
