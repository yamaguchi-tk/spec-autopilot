"""#410 の 2 本目: 深い入れ子の JSON（RecursionError）を、autopilot・said・overnight・advisor_approval・preflight の 12 か所が
壊れた JSON と同じ扱いにする。1 本目（test_json_recursion_410.py）の stages.loads で読む。"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLUGIN / "scripts"))
import advisor_approval  # noqa: E402
import autopilot  # noqa: E402
import overnight  # noqa: E402
import preflight  # noqa: E402
import said  # noqa: E402
from test_advisor_approval import OK_CHECKER, blocked_spec, both_ran, by_advisor, stamp  # noqa: E402
from test_autopilot import (TRUST, _append_raw, _gate_args, _trusted_run_at_the_gate, approved, implementer_ran,  # noqa: E402,F401
                            init_spec, repo, run, state, transcript_of, user_says)
from test_overnight import FULL, dispatched_and_committed, night, scoped  # noqa: E402
from test_rollback import approve_text, gdd_marker  # noqa: E402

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


# ---- 入口（approve・resume の門、said.py、overnight.py handoff、approve --by-advisor）から通す ----
# 深い入れ子の入力の結果（rc・stdout）が壊れた入力のときと同じで、Traceback が出ないことを確かめる。


def entry_pair(deep, broken, call):
    """call(body) を深い入れ子と壊れた入力のそれぞれで回し、2 つの結果を返す。"""
    a, b = call(deep), call(broken)
    assert "Traceback" not in a.stderr, a.stderr[-500:]
    assert (a.returncode, a.stdout) == (b.returncode, b.stdout), (a.stdout, b.stdout)
    return a


def subagents_dir():
    return Path(os.environ["CLAUDE_CONFIG_DIR"]) / "projects" / "p" / "s1" / "subagents"


def test_approve_refuses_a_deeply_nested_prompt_record_as_a_broken_one(repo):
    d = init_spec(repo)
    user_says(repo)
    before = state(d)
    rec = Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "sessions" / "s1.prompt.json"

    def call(body):
        rec.write_text(body, encoding="utf-8")
        return run(repo, "approve", str(d), "--by", "OK")

    r = entry_pair(DEEP, "{", call)
    assert r.returncode != 0 and state(d) == before


@pytest.mark.parametrize("command", ["approve", "resume"])
@pytest.mark.parametrize("trusted", [False, True], ids=["no mark", "mark"])
def test_gate_stops_for_a_deeply_nested_row_with_origin_and_names_the_recursion_error(repo, monkeypatch, command, trusted):
    d = _trusted_run_at_the_gate(repo, monkeypatch, command)
    if trusted:
        monkeypatch.setenv(TRUST, "1")
    user_says(repo)
    lines = transcript_of().read_text(encoding="utf-8")
    before = state(d)

    def call(bad):
        transcript_of().write_text(lines, encoding="utf-8")
        _append_raw(bad)
        return run(repo, *_gate_args(d, command))

    deep = call(DEEP_ORIGIN)
    broken = call('{"type": "user", "origin": {"kind": "hu')
    assert "Traceback" not in deep.stderr, deep.stderr[-500:]
    assert deep.returncode == broken.returncode != 0 and state(d) == before
    assert "RecursionError" in deep.stderr and "JSONDecodeError" in broken.stderr


@pytest.mark.parametrize("command", ["approve", "resume"])
@pytest.mark.parametrize("trusted", [False, True], ids=["no mark", "mark"])
def test_gate_passes_a_deeply_nested_row_without_origin_as_a_broken_one(repo, monkeypatch, command, trusted):
    d = _trusted_run_at_the_gate(repo, monkeypatch, command)
    if trusted:
        monkeypatch.setenv(TRUST, "1")
    user_says(repo)
    _append_raw(DEEP_USER)
    r = run(repo, *_gate_args(d, command))
    assert "Traceback" not in r.stderr and r.returncode == 0 and state(d)["phase"] == "building", r.stderr[-500:]


def test_said_py_counts_a_deeply_nested_row_with_origin_and_keeps_the_other_rows(tmp_path, monkeypatch):
    monkeypatch.setenv("SPEC_AUTOPILOT_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", SESSION)
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "cfg"))
    repo_ = tmp_path / "repo"
    spec = repo_ / "docs" / "specs" / "2026-11-29-demo"
    spec.mkdir(parents=True)
    subprocess.run(["git", "init", "-q"], cwd=repo_, check=True)
    t = tmp_path / "t.jsonl"
    good = json.dumps({"type": "user", "origin": {"kind": "human"}, "message": {"role": "user", "content": "無事な発言"}}, ensure_ascii=False)
    f = tmp_path / "home" / "sessions" / "s1.prompt.json"
    f.parent.mkdir(parents=True)
    f.write_text(json.dumps({"at": 1.0, "session_id": SESSION, "transcript_path": str(t)}), encoding="utf-8")

    def call(bad):
        t.write_text(good + "\n" + bad + "\n" + DEEP_USER + "\n", encoding="utf-8")
        return subprocess.run([sys.executable, str(PLUGIN / "scripts" / "said.py"), str(spec)], capture_output=True, text=True, cwd=repo_)

    r = entry_pair(DEEP_ORIGIN, '{"origin"', call)
    assert "壊れた行 1 本" in r.stdout
    assert "無事な発言" in (tmp_path / "home" / "said" / "2026-11-29-demo.s1.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("where", ["first", "later"])
def test_handoff_refuses_a_deeply_nested_implementer_transcript_as_a_broken_one(repo, where):
    d = dispatched_and_committed(repo)
    implementer_ran()
    sub = subagents_dir()
    (sub / "agent-bad.meta.json").write_text(json.dumps({"agentType": "spec-autopilot:autopilot-implementer"}), encoding="utf-8")
    head = '{"type":"user","timestamp":"2099-01-01T00:00:00Z"}\n'

    def call(bad):
        (sub / "agent-bad.jsonl").write_text((bad + "\n") if where == "first" else head + bad, encoding="utf-8")
        return night(repo, "handoff", str(d), "--task", "T1")

    r = entry_pair(DEEP, '{"type":"assistant","mess', call)
    assert r.returncode == 1 and "agent-bad" in r.stdout and "読めない" in r.stdout


def test_handoff_does_not_count_a_deeply_nested_meta_json_and_passes_on_the_other_records(repo):
    d = dispatched_and_committed(repo)
    implementer_ran()
    sub = subagents_dir()
    (sub / "agent-bad.jsonl").write_text('{"type":"user","timestamp":"2099-01-01T00:00:00Z"}\n', encoding="utf-8")
    (sub / "agent-bad.meta.json").write_text(DEEP, encoding="utf-8")
    r = night(repo, "handoff", str(d), "--task", "T1")
    assert "Traceback" not in r.stderr and r.returncode == 0 and "handoff: OK" in r.stdout, r.stdout[-300:] + r.stderr[-500:]


@pytest.mark.parametrize("what", ["meta", "log"])
def test_approve_by_advisor_refuses_a_later_deeply_nested_record_as_a_broken_one(repo, what):
    d = blocked_spec(repo)
    both_ran(asked=d)
    sub = subagents_dir()
    row = json.dumps({"type": "assistant", "timestamp": stamp(), "message": {"content": [{"type": "text", "text": OK_CHECKER}]}})

    def call(bad):
        (sub / "agent-zz.meta.json").write_text(bad if what == "meta" else json.dumps({"agentType": "spec-autopilot:advice-checker"}), encoding="utf-8")
        (sub / "agent-zz.jsonl").write_text((row if what == "meta" else bad) + "\n", encoding="utf-8")
        return by_advisor(repo, d)

    r = entry_pair(DEEP, "{", call)
    assert r.returncode == 1 and "読めない" in r.stdout and state(d)["phase"] == "blocked"


def test_approve_by_advisor_ignores_a_deeply_nested_meta_json_written_before_the_last_change(repo):
    d = approved(repo)
    sub = subagents_dir()
    sub.mkdir(parents=True)
    (sub / "agent-zzold.meta.json").write_text(DEEP, encoding="utf-8")
    time.sleep(0.05)
    assert run(repo, "block", str(d), "--req", "R1", "--reason", "x", "--evidence", "y").returncode == 0
    time.sleep(0.02)
    (d / "spec.md").write_text((d / "spec.md").read_text(encoding="utf-8").replace("休憩中に遊べる", "休憩中に手軽に遊べる"), encoding="utf-8")
    time.sleep(0.02)
    both_ran(asked=d)
    r = by_advisor(repo, d)
    assert r.returncode == 0, r.stdout[-500:] + r.stderr[-500:]


def test_approve_refuses_an_active_gdd_marker_when_the_settings_json_is_deeply_nested(repo):
    f = repo.parent / ".claude-config" / "settings.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(DEEP, encoding="utf-8")
    gdd_marker(repo)
    _, r = approve_text(repo, scoped(FULL))
    assert "Traceback" not in r.stderr, r.stderr[-500:]
    assert r.returncode == 1 and "GDD のワークフローが有効" in r.stdout
