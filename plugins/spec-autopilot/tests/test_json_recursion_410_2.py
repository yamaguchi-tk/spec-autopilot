"""#410 の 2 本目: 深い入れ子の JSON（RecursionError）を、autopilot・said・overnight・advisor_approval・preflight の 12 か所が
壊れた JSON と同じ扱いにする。1 本目（test_json_recursion_410.py）の stages.loads で読む。"""
import json
import sys
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLUGIN / "scripts"))
import advisor_approval  # noqa: E402
import autopilot  # noqa: E402
import overnight  # noqa: E402
import preflight  # noqa: E402
import said  # noqa: E402

DEEP = "[" * 200000
DEEP_ORIGIN = DEEP + '"origin"'  # origin を含む行
DEEP_USER = DEEP + '"user"'  # origin を含まず、印のある run が候補に拾う行
SESSION = "s1"
HUMAN = {"type": "user", "origin": {"kind": "human"}, "timestamp": "2026-12-10T00:00:00Z", "message": {"role": "user", "content": "発言"}}


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("SPEC_AUTOPILOT_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", SESSION)
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "config"))
    return tmp_path


def write_prompt(env, body):
    f = env / "home" / "sessions" / f"{SESSION}.prompt.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(body, encoding="utf-8")


def write_transcript(env, lines):
    f = env / "t.jsonl"
    f.write_text("".join(x + "\n" for x in lines), encoding="utf-8")
    return f


def test_autopilot_prompt_record_returns_an_empty_dict_for_a_deeply_nested_record_as_for_a_broken_one(env):
    for body in (DEEP, "{", "[1]", "null"):
        write_prompt(env, body)
        assert autopilot.prompt_record(env) == {}, body[:10]
    write_prompt(env, '{"at": 1.0}')
    assert autopilot.prompt_record(env) == {"at": 1.0}


def test_autopilot_session_transcript_returns_none_for_a_deeply_nested_record_as_for_a_broken_one(env):
    for body in (DEEP, "{", "[1]"):
        write_prompt(env, body)
        assert autopilot.session_transcript() is None, body[:10]
    write_prompt(env, '{"transcript_path": "/x/t.jsonl"}')
    assert autopilot.session_transcript() == "/x/t.jsonl"


def test_human_said_at_skips_a_deeply_nested_row_without_origin_and_raises_for_one_with_origin(env):
    ok = json.dumps(HUMAN)
    for bad in (DEEP_USER, "{ \"user\""):
        f = write_transcript(env, [bad, ok])
        assert autopilot.human_said_at(f, trusted=True)[0] > 0, bad[-8:]
    for bad in (DEEP_ORIGIN, '{"origin"'):
        f = write_transcript(env, [ok, bad])
        with pytest.raises(ValueError):
            autopilot.human_said_at(f, trusted=True)
    assert autopilot.human_said_at(write_transcript(env, [ok]), trusted=True)[0] > 0
    assert autopilot.human_said_at(write_transcript(env, ['{"type": "user"}']), trusted=True) is None


def test_said_collect_counts_a_deeply_nested_row_with_origin_as_broken_and_keeps_the_other_rows(env):
    ok = json.dumps(HUMAN, ensure_ascii=False)
    f = write_transcript(env, [DEEP_ORIGIN, '{"origin"', ok, DEEP_USER, '["origin"]'])
    assert said.collect(f) == (["発言"], 2)


def test_overnight_launches_skips_a_deeply_nested_meta_json_and_returns_an_unreadable_transcript_as_a_broken_one(env):
    sub = env / "config" / "projects" / "p" / SESSION / "subagents"
    sub.mkdir(parents=True)
    row = {"type": "assistant", "timestamp": "2026-12-10T00:00:00Z", "message": {"model": "claude-x", "content": []}, "effort": "high"}
    good = json.dumps(row)
    for bad_meta in (DEEP, "{", "[1]"):
        (sub / "agent-m.meta.json").write_text(bad_meta, encoding="utf-8")
        (sub / "agent-m.jsonl").write_text(good + "\n", encoding="utf-8")
        assert overnight.launches(SESSION, 0) == [], bad_meta[:10]
    (sub / "agent-m.meta.json").unlink()
    (sub / "agent-m.jsonl").unlink()
    (sub / "agent-t.meta.json").write_text('{"agentType": "spec-autopilot:implementer"}', encoding="utf-8")
    for bad_log in (DEEP + "\n", "{\n", good + "\n" + DEEP + "\n", good + "\n{\n"):
        (sub / "agent-t.jsonl").write_text(bad_log, encoding="utf-8")
        assert overnight.launches(SESSION, 0) == [("implementer", set(), set(), "agent-t")], bad_log[:10]
    (sub / "agent-t.jsonl").write_text(good + "\n", encoding="utf-8")
    assert overnight.launches(SESSION, 0) == [("implementer", {"claude-x"}, {"high"}, None)]


def test_overnight_gh_json_raises_a_runtime_error_for_a_deeply_nested_output_as_for_a_broken_one(monkeypatch):
    out = {}
    monkeypatch.setattr(overnight, "gh", lambda *a, **k: (0, out["v"], "err"))
    for out["v"] in (DEEP, "{"):
        with pytest.raises(RuntimeError, match="gh pr view が読めない（exit 0）: err"):
            overnight.gh_json("pr", "view")
    out["v"] = '{"a": 1}'
    assert overnight.gh_json("pr", "view") == {"a": 1}
    out["v"] = "[1]"
    assert overnight.gh_json("pr", "view") == [1]


def test_advisor_approval_launches_raises_for_a_deeply_nested_record_written_after_since_and_skips_it_before(env):
    sub = env / "config" / "projects" / "p" / SESSION / "subagents"
    sub.mkdir(parents=True)
    meta = sub / "agent-a.meta.json"
    log = sub / "agent-a.jsonl"
    row = {"type": "user", "timestamp": "2026-12-10T00:00:00Z", "message": {"role": "user", "content": "相談"}}
    for bad_meta in (DEEP, "{", "[1]"):
        meta.write_text(bad_meta, encoding="utf-8")
        log.write_text(json.dumps(row) + "\n", encoding="utf-8")
        with pytest.raises(ValueError, match="agent-a.meta.json の記録が読めない"):
            advisor_approval.launches(SESSION, 0)
        assert advisor_approval.launches(SESSION, 9e12) == [], bad_meta[:10]
    meta.write_text('{"agentType": "spec-autopilot:fable-advisor"}', encoding="utf-8")
    for bad_log in (DEEP + "\n", "{\n", json.dumps(row) + "\n" + DEEP + "\n"):
        log.write_text(bad_log, encoding="utf-8")
        with pytest.raises(ValueError, match="agent-a の記録が読めない"):
            advisor_approval.launches(SESSION, 0)
        assert advisor_approval.launches(SESSION, 9e12) == [], bad_log[:10]
    log.write_text(json.dumps(row) + "\n", encoding="utf-8")
    assert [x[0] for x in advisor_approval.launches(SESSION, 0)] == ["fable-advisor"]


def test_preflight_load_returns_an_empty_dict_for_a_deeply_nested_sso_cache_as_for_a_broken_one(tmp_path):
    f = tmp_path / "c.json"
    for body in (DEEP, "{", "[1]", "null"):
        f.write_text(body, encoding="utf-8")
        assert preflight.load(f) == {}, body[:10]
    f.write_text('{"startUrl": "u"}', encoding="utf-8")
    assert preflight.load(f) == {"startUrl": "u"}


def test_preflight_gdd_plugin_on_returns_true_for_a_deeply_nested_settings_json_as_for_a_broken_one(env):
    root = env / "repo"
    (root / ".claude").mkdir(parents=True)
    f = root / ".claude" / "settings.json"
    for body in (DEEP, "{", "[1]"):
        f.write_text(body, encoding="utf-8")
        assert preflight.gdd_plugin_on(root) is True, body[:10]
    f.write_text('{"enabledPlugins": {"gate-driven-development@x": false}}', encoding="utf-8")
    assert preflight.gdd_plugin_on(root) is False
    f.write_text('{"enabledPlugins": {"gate-driven-development@x": true}}', encoding="utf-8")
    assert preflight.gdd_plugin_on(root) is True
