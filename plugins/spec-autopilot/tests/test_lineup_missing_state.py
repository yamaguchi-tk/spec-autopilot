"""#389: 記録した spec の state.json が無い・読めないとき、行列を進める読み手（Stop hook・見回り役・approve --queue・next の再開）が
lineup.py next と同じ集合（無い spec は飛ばす・読めない spec は止まる）で読む。深い入れ子の JSON（RecursionError）も読めない形として扱う。"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from test_autopilot import PLUGIN, approved, context, repo, run, session_start, state, user_says  # noqa: F401
from test_lineup import (building_with_pr, decision, dependent_pair, finish, line, queue, set_phase, spec,  # noqa: F401
                         waits_with)
from test_overnight import gh  # noqa: F401
from test_stale_waiting import blocked_pair

sys.path.insert(0, str(PLUGIN / "scripts"))
import state as state_layer  # noqa: E402（tests のヘルパ関数 state と名前が重なるので別名）

DEEP = "[[[[" + "[" * 1000
SITE = """import json
_loads = json.loads


def loads(s, *a, **k):
    if isinstance(s, (str, bytes)) and s[:4] in ("[[[[", b"[[[["):
        raise RecursionError("maximum recursion depth exceeded")
    return _loads(s, *a, **k)


json.loads = loads
"""


@pytest.fixture
def deep(tmp_path, monkeypatch):
    """手元の Python の json.loads が深い入れ子で RecursionError を上げなくても、DEEP で始まる文字列には上げさせる（子のプロセスにも効かせる）。"""
    site = tmp_path / "site"
    site.mkdir()
    (site / "sitecustomize.py").write_text(SITE, encoding="utf-8")
    monkeypatch.setenv("PYTHONPATH", os.pathsep.join(x for x in (str(site), os.environ.get("PYTHONPATH", "")) if x))
    real = json.loads

    def loads(s, *a, **k):
        if isinstance(s, (str, bytes)) and s[:4] in ("[[[[", b"[[[["):
            raise RecursionError("maximum recursion depth exceeded")
        return real(s, *a, **k)
    monkeypatch.setattr(json, "loads", loads)
    return DEEP


def two_queued_first_without_state(repo):
    a, b = spec(repo, "a"), spec(repo, "b")
    queue(repo, a, b)
    (a / "state.json").unlink()
    return a, b


# --- 読む源（state.py） ---

def test_load_state_wraps_a_recursion_error_in_a_value_error_with_the_original_type_name(tmp_path, deep):
    (tmp_path / "state.json").write_text(deep, encoding="utf-8")
    with pytest.raises(ValueError, match="RecursionError"):
        state_layer.load_state(tmp_path)


def test_load_state_keeps_the_json_decode_error_and_the_missing_file_as_they_are(tmp_path):
    (tmp_path / "state.json").write_text("{broken", encoding="utf-8")
    with pytest.raises(json.JSONDecodeError):
        state_layer.load_state(tmp_path)
    (tmp_path / "state.json").unlink()
    with pytest.raises(FileNotFoundError):
        state_layer.load_state(tmp_path)


def test_read_specs_splits_the_readable_the_missing_and_the_unreadable(tmp_path, deep):
    ok, gone, bad, nested, notdict = (tmp_path / x for x in ("ok", "gone", "bad", "nested", "notdict"))
    for d, body in ((ok, "{}"), (bad, "{broken"), (nested, deep), (notdict, "[]")):
        d.mkdir()
        (d / "state.json").write_text(body, encoding="utf-8")
    rows, missing, broken = state_layer.read_specs([ok, gone, bad, nested, notdict])
    assert rows == [(ok, {})] and missing == [gone]
    assert [d for d, _ in broken] == [bad, nested, notdict]
    assert type(broken[1][1]).__name__ == "ValueError" and "RecursionError" in str(broken[1][1])


def test_after_pairs_wraps_a_recursion_error_in_a_value_error(repo, deep):
    import after
    f = Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "lineup-after.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(deep, encoding="utf-8")
    with pytest.raises(ValueError, match="lineup-after.json が読めない"):
        after.pairs()


# --- R1: Stop hook ---

def test_stop_hook_demands_next_and_does_not_call_the_missing_spec_unreadable_when_another_spec_is_queued(repo):
    a, b = two_queued_first_without_state(repo)
    out = decision(repo)
    assert out.get("decision") == "block" and "lineup.py next" in out["reason"], out
    assert "判定できない" not in out["reason"] and a.name not in out["reason"], out


def test_stop_hook_does_not_stop_for_the_missing_spec_alone_and_names_the_skipped_spec_in_one_line(repo):
    a = spec(repo, "a")
    queue(repo, a)
    (a / "state.json").unlink()
    out = decision(repo)
    assert out.get("decision") != "block", out
    assert a.name in out.get("systemMessage", "") and "state.json が無い" in out["systemMessage"], out


def test_stop_hook_treats_a_recorded_path_that_became_a_file_like_a_missing_state_json(repo):
    a, b = spec(repo, "a"), spec(repo, "b")
    queue(repo, a, b)
    import shutil
    shutil.rmtree(a)
    a.write_text("", encoding="utf-8")
    out = decision(repo)
    assert out.get("decision") == "block" and "lineup.py next" in out["reason"] and "判定できない" not in out["reason"], out


@pytest.mark.parametrize("body", ["{broken", "[]"])
def test_stop_hook_still_stops_for_the_reason_unreadable_when_a_recorded_state_json_exists_but_cannot_be_read(repo, body):
    a, b = two_queued_first_without_state(repo)
    (a / "state.json").write_text(body, encoding="utf-8")
    out = decision(repo)
    assert out.get("decision") == "block" and "判定できない" in out["reason"] and a.name in out["reason"], out


def test_stop_hook_stops_for_the_reason_unreadable_when_a_recorded_state_json_is_deeply_nested(repo, deep):
    a, b = two_queued_first_without_state(repo)
    (a / "state.json").write_text(deep, encoding="utf-8")
    out = decision(repo)
    assert out.get("decision") == "block" and "判定できない" in out["reason"] and a.name in out["reason"], out


def test_stop_hook_names_the_original_type_recursion_error_in_the_reason_unreadable_for_a_deeply_nested_state_json(repo, deep):
    a, b = two_queued_first_without_state(repo)
    (a / "state.json").write_text(deep, encoding="utf-8")
    reason = decision(repo)["reason"]
    assert "判定できない（RecursionError）" in reason and "判定できない（ValueError）" not in reason, reason


def test_anomaly_notice_skips_the_spec_without_state_json_and_keeps_the_notice_of_the_others(repo, tmp_path, monkeypatch):
    from test_autopilot import approved, launched, transcript
    sys.path.insert(0, str(PLUGIN / "hooks"))
    import autopilot
    import stop
    import transcript as tr
    building = approved(repo)
    gone = repo / "docs" / "specs" / "gone"
    gone.mkdir(parents=True)
    path = transcript(tmp_path, launched("a1"))
    monkeypatch.setattr(stop, "recorded", lambda a, p, u: [gone, building])
    monkeypatch.setattr(tr, "anomalies", lambda p, since=None, deadline=None, asks=None: (asks.update(counted=[], alive=[]), {"裏で走った agent": 1})[1])
    msg = stop.anomaly_notice(autopilot, {"transcript_path": str(path), "session_id": "s1"}, deadline=time.monotonic() + 30)
    assert msg and "裏で走った agent" in msg and building.name in msg


# --- R3: approve --queue と lint --queue ---

def test_approve_queue_and_lint_queue_pass_a_recorded_spec_without_state_json_without_a_traceback(repo):
    a, b = two_queued_first_without_state(repo)
    c = spec(repo, "c")
    r = run(repo, "lint", str(c), "--queue")
    assert "Traceback" not in r.stderr, r.stdout + r.stderr
    user_says(repo)
    r = run(repo, "approve", str(c), "--by", "OK", "--queue")
    assert r.returncode == 0 and "Traceback" not in r.stderr, r.stdout + r.stderr
    assert state(c)["phase"] == "queued"


@pytest.mark.parametrize("cmd", ["approve", "lint"])
@pytest.mark.parametrize("body", ["{broken", "[]", "deep"])
def test_queue_refuses_with_one_error_line_naming_the_spec_whose_state_json_cannot_be_read(repo, deep, cmd, body):
    a, b = two_queued_first_without_state(repo)
    (a / "state.json").write_text(deep if body == "deep" else body, encoding="utf-8")
    c = spec(repo, "c")
    user_says(repo)
    args = ["approve", str(c), "--by", "OK", "--queue"] if cmd == "approve" else ["lint", str(c), "--queue"]
    r = run(repo, *args)
    out = r.stdout + r.stderr
    assert r.returncode != 0 and "Traceback" not in r.stderr, out
    errors = [x for x in out.splitlines() if x.startswith("ERROR")]
    assert len(errors) == 1 and a.name in errors[0] and "state.json が読めない" in errors[0], out
    assert state(c)["phase"] == "discovery"


# --- R2: 見回り役は test_watch.py ---

# --- R4: next のレビュー待ちの再開 ---

def vanish_during_the_query(monkeypatch, d, decision, after=None):
    """承認の問い合わせ（overnight.gh_json）の間に d の state.json を消し、after があればその中身で置き換える。"""
    import overnight
    sys.path.insert(0, str(PLUGIN / "scripts"))

    def query(*args):
        (d / "state.json").unlink()
        if after is not None:
            (d / "state.json").write_text(after, encoding="utf-8")
        return {"reviewDecision": decision, "headRefOid": "h1"}
    monkeypatch.setattr(overnight, "gh_json", query)


@pytest.mark.parametrize("where", ["before_the_following_spec", "when_nothing_is_queued"])
def test_next_does_not_resume_a_review_wait_whose_state_json_vanished_during_the_query_and_does_not_write_it_back(repo, gh, monkeypatch, where):
    a, b = building_with_pr(repo, gh)
    if where == "when_nothing_is_queued":
        set_phase(b, phase="done", done_at=time.time())
    vanish_during_the_query(monkeypatch, a, "APPROVED" if where == "before_the_following_spec" else "REVIEW_REQUIRED")
    r = line(repo, "next")
    assert r.returncode == 0 and "Traceback" not in r.stderr, r.stdout + r.stderr
    assert not (a / "state.json").exists() and "resumed" not in r.stdout
    if where == "before_the_following_spec":
        assert state(b)["phase"] == "building"  # 残りの行列は進む


@pytest.mark.parametrize("where", ["before_the_following_spec", "when_nothing_is_queued"])
def test_next_stops_with_one_error_line_without_resuming_when_the_state_json_of_a_review_wait_became_unreadable_during_the_query(
        repo, gh, monkeypatch, where):
    a, b = building_with_pr(repo, gh)
    if where == "when_nothing_is_queued":
        set_phase(b, phase="done", done_at=time.time())
    vanish_during_the_query(monkeypatch, a, "APPROVED" if where == "before_the_following_spec" else "REVIEW_REQUIRED", after="{broken")
    r = line(repo, "next")
    assert r.returncode == 1 and "Traceback" not in r.stderr, r.stdout + r.stderr
    assert [x for x in r.stdout.splitlines() if x.startswith("ERROR") and a.name in x and "state.json" in x], r.stdout
    assert (a / "state.json").read_text(encoding="utf-8") == "{broken"


def test_next_resumes_a_review_wait_with_the_state_read_just_before_the_resume(repo, gh, monkeypatch):
    """問い合わせの間に別のプロセスが書いた記録を、古い state で上書きしない。"""
    a, b = building_with_pr(repo, gh)
    import overnight

    def query(*args):
        set_phase(a, note_from_another_process="kept")
        return {"reviewDecision": "APPROVED", "headRefOid": "h1"}
    monkeypatch.setattr(overnight, "gh_json", query)
    r = line(repo, "next")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(a)["phase"] == "building" and state(a)["note_from_another_process"] == "kept"


# --- R5: 深い入れ子の JSON ---

def test_next_blocks_the_later_spec_with_the_reason_that_lineup_after_json_cannot_be_read_when_it_is_deeply_nested(repo, tmp_path, deep):
    a, b = dependent_pair(repo, tmp_path, True)
    finish(repo, a)
    (Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "lineup-after.json").write_text(deep, encoding="utf-8")
    r = line(repo, "next")
    assert r.returncode == 0 and "Traceback" not in r.stderr, r.stdout + r.stderr
    assert state(b)["phase"] == "blocked" and "lineup-after.json が読めない" in state(b)["blocked"]["reason"]


def test_next_blocks_the_later_spec_with_the_reason_that_the_state_json_of_the_dependency_is_deeply_nested(repo, tmp_path, deep):
    a, b = dependent_pair(repo, tmp_path, True)
    finish(repo, a)
    (a / "state.json").write_text(deep, encoding="utf-8")
    r = line(repo, "next")
    assert r.returncode == 0 and "Traceback" not in r.stderr, r.stdout + r.stderr
    assert state(b)["phase"] == "blocked" and f"依る spec {a.name} の state.json が読めない" in state(b)["blocked"]["reason"]


@pytest.mark.parametrize("what", ["lineup-after.json", "state.json"])
def test_approve_queue_refuses_with_the_error_that_the_dependency_cannot_be_found_when_its_record_is_deeply_nested(repo, tmp_path, deep, what):
    a, b = dependent_pair(repo, tmp_path, True)
    finish(repo, a)
    c = spec(repo, "c", after=a, size="M")
    if what == "state.json":
        (a / "state.json").write_text(deep, encoding="utf-8")
    else:
        (Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "lineup-after.json").write_text(deep, encoding="utf-8")
    user_says(repo)
    r = run(repo, "approve", str(c), "--by", "OK", "--queue")
    out = r.stdout + r.stderr
    assert r.returncode != 0 and "Traceback" not in r.stderr, out
    if what == "state.json":
        assert f"依る spec {a.name} がこのセッションの記録に無い" in out, out
        assert state(c)["phase"] == "discovery"


@pytest.mark.parametrize("what", ["lineup-after.json", "state.json"])
def test_reapproving_after_a_block_says_the_wait_was_not_cleared_and_goes_on_when_the_record_is_deeply_nested(repo, tmp_path, deep, what):
    a, b, c = blocked_pair(repo)
    if what == "state.json":
        (b / "state.json").write_text(deep, encoding="utf-8")
    else:
        (tmp_path / ".autopilot-home" / "lineup-after.json").write_text(deep, encoding="utf-8")
    user_says(repo)
    r = run(repo, "approve", str(a), "--by", "OK")
    out = r.stdout + r.stderr
    assert r.returncode == 0 and "Traceback" not in r.stderr, out
    assert state(a)["phase"] == "building" and "NOTE" in out and "消していない" in out, out


# --- #400: waits.py の NOTE も元の型名を出す ---

def test_clear_waits_note_names_the_original_type_when_the_pairs_record_is_deeply_nested(repo, deep, capsys):
    import waits
    f = Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "lineup-after.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(deep, encoding="utf-8")
    waits.clear_waits_on(spec(repo, "a"))
    out = capsys.readouterr().out
    assert "着手待ちの記録を消していない（RecursionError）" in out, out


def test_clear_waits_note_names_the_original_type_when_a_later_state_json_is_deeply_nested(repo, deep, capsys):
    import waits
    a, b = spec(repo, "a"), spec(repo, "b")
    f = Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "lineup-after.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({str(b.resolve()): str(a.resolve())}), encoding="utf-8")
    (b / "state.json").write_text(deep, encoding="utf-8")
    waits.clear_waits_on(a)
    out = capsys.readouterr().out
    assert "b の state.json が読めないので、後の spec の着手待ちの記録を消していない（RecursionError）" in out, out


# --- #401: SessionStart も、state.json の無い記録済みの spec を lineup.py next と同じ扱いで知らせる ---

def test_session_start_names_a_recorded_spec_without_state_json_as_skipped_like_lineup_next(repo):
    a, b = two_queued_first_without_state(repo)
    text = context(session_start(repo))
    skipped = [x for x in line(repo, "next").stdout.splitlines() if x.startswith("skipped:")]
    assert skipped and skipped[0] in text and a.name in skipped[0], (skipped, text)
    assert "直してから続ける" not in text and str(b) in text, text


def test_session_start_does_not_say_continue_when_the_only_recorded_spec_has_no_state_json(repo):
    """記録済みの spec が state.json の無いものだけなら、「続きのある spec がある」と言わず、飛ばしたことだけを知らせる（Stop hook も止めない）。"""
    a = spec(repo, "a")
    queue(repo, a)
    (a / "state.json").unlink()
    text = context(session_start(repo))
    assert f"skipped: {a.name}" in text and "続きのある spec がある" not in text, text


def test_session_start_still_asks_to_fix_a_spec_whose_artifact_is_missing_while_its_state_json_exists(repo):
    d = approved(repo)
    (d / "tasks.md").unlink(missing_ok=True)
    text = context(session_start(repo))
    assert f"{d}: state.json か成果物が読めない（FileNotFoundError）。直してから続ける" in text and "skipped:" not in text, text


def test_session_start_asks_to_fix_when_it_cannot_tell_whether_state_json_exists(repo, monkeypatch):
    """state.json の有無を確かめる呼び出しが OSError を上げても、describe を抜けず、ある側（直してから続ける）に倒す。"""
    sys.path.insert(0, str(PLUGIN / "hooks"))
    import autopilot
    import session_start as hook
    d = spec(repo, "a")
    queue(repo, d)
    (d / "state.json").unlink()
    real = Path.stat

    def stat(self, *a, **k):
        if self.name == "state.json":
            raise PermissionError("denied")
        return real(self, *a, **k)
    monkeypatch.setattr(Path, "stat", stat)
    ok, text = hook.describe(autopilot, d, {}, {d.resolve()})
    assert ok is True and text == f"{d}: state.json か成果物が読めない（FileNotFoundError）。直してから続ける", text


def test_session_start_still_asks_to_fix_a_recorded_spec_whose_state_json_exists_but_is_deeply_nested(repo, deep):
    a, b = two_queued_first_without_state(repo)
    (a / "state.json").write_text(deep, encoding="utf-8")
    text = context(session_start(repo))
    assert f"{a}: state.json か成果物が読めない（RecursionError）。直してから続ける" in text, text
