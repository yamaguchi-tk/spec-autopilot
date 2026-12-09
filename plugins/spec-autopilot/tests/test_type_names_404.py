"""#404: 包んだ記録（深い入れ子の JSON の RecursionError を ValueError に包んだもの）が読めない知らせは、
after・goal・advisor_approval・agent_gate の 5 か所でも、包む前の元の型名を出す（waits.py・session_start.py・stop.py と同じ）。
包んでいない例外（JSONDecodeError・object でない記録の ValueError）の型名は今のまま。"""
import json
import os
import sys
import time
from pathlib import Path

from test_advisor_approval import both_ran, blocked_spec
from test_agent_gate import closed
from test_autopilot import PLUGIN, repo, run, state, user_says  # noqa: F401
from test_goal_done import family
from test_lineup import queue, spec
from test_lineup_missing_state import deep  # noqa: F401（fixture）

sys.path.insert(0, str(PLUGIN / "scripts"))
sys.path.insert(0, str(PLUGIN / "hooks"))
import advisor_approval  # noqa: E402
import agent_gate  # noqa: E402
import autopilot  # noqa: E402


def write_state(d, body):
    (d / "state.json").write_text(body, encoding="utf-8")


def queue_dependent(repo, body):
    """依る spec a を queued のまま（記録に残る形）にし、lineup-after.json を body にして、後の spec b を approve --queue した結果。"""
    a = spec(repo, "a")
    queue(repo, a)
    (Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "lineup-after.json").write_text(body, encoding="utf-8")
    b = spec(repo, "b", after=a, size="M")
    user_says(repo)
    return run(repo, "approve", str(b), "--by", "OK", "--queue")


def test_approve_queue_note_names_recursion_error_when_lineup_after_json_is_deeply_nested(repo, deep):
    r = queue_dependent(repo, deep)
    assert r.returncode == 0 and "lineup-after.json が読めない（RecursionError）" in r.stdout, r.stdout + r.stderr


def test_approve_queue_note_names_the_original_type_name_of_a_broken_lineup_after_json(repo):
    r = queue_dependent(repo, "{broken")
    assert "lineup-after.json が読めない（JSONDecodeError）" in r.stdout, r.stdout + r.stderr


def test_approve_queue_note_keeps_value_error_when_lineup_after_json_is_not_an_object(repo):
    r = queue_dependent(repo, "[1]")
    assert r.returncode == 0 and "lineup-after.json が読めない（ValueError）" in r.stdout, r.stdout + r.stderr


def test_goal_names_a_child_with_a_deeply_nested_state_json_by_recursion_error(repo, deep):
    parent, (a, b) = family(repo, [("done", "R1"), ("done", "R2")])
    write_state(b, deep)
    r = run(repo, "goal", str(parent))
    assert r.returncode == 1 and f"ERROR: {b.name} が読めない（RecursionError）" in r.stdout, r.stdout + r.stderr


def test_goal_names_the_parent_with_a_deeply_nested_state_json_by_recursion_error(repo, deep):
    parent, _ = family(repo, [("done", "R1、R2")])
    write_state(parent, deep)
    r = run(repo, "goal", str(parent))
    assert r.returncode == 1 and f"ERROR: {parent.name} の state.json が読めない（RecursionError）" in r.stdout, r.stdout + r.stderr


def test_goal_names_the_parent_with_a_broken_state_json_by_json_decode_error(repo):
    parent, _ = family(repo, [("done", "R1、R2")])
    write_state(parent, "{broken")
    r = run(repo, "goal", str(parent))
    assert r.returncode == 1 and f"ERROR: {parent.name} の state.json が読めない（JSONDecodeError）" in r.stdout, r.stdout + r.stderr


def test_reply_errors_names_recursion_error_when_the_state_json_became_deeply_nested(repo, deep):
    d = blocked_spec(repo)
    both_ran(asked=d)
    write_state(d, deep)
    errors, _ = advisor_approval.reply_errors("s1", 0.0, d)
    assert f"{d.name} の state.json が読めない（RecursionError）ので、block より前の否を数えられない" in errors


def test_reply_errors_keeps_json_decode_error_for_a_broken_state_json(repo):
    d = blocked_spec(repo)
    both_ran(asked=d)
    write_state(d, "{broken")
    errors, _ = advisor_approval.reply_errors("s1", 0.0, d)
    assert f"{d.name} の state.json が読めない（JSONDecodeError）ので、block より前の否を数えられない" in errors


def test_record_review_launch_names_recursion_error_on_stderr_when_the_state_json_is_deeply_nested(repo, deep, capsys):
    d = closed(repo)
    write_state(d, deep)
    agent_gate.record_review_launch(d)
    assert f"評価役の起動を記録できなかった（RecursionError）: {d}" in capsys.readouterr().err


def test_record_review_launch_keeps_json_decode_error_on_stderr_for_a_broken_state_json(repo, capsys):
    d = closed(repo)
    write_state(d, "{broken")
    agent_gate.record_review_launch(d)
    assert f"評価役の起動を記録できなかった（JSONDecodeError）: {d}" in capsys.readouterr().err


def test_approve_by_advisor_error_names_recursion_error_when_the_state_json_becomes_deeply_nested_while_counting_refusals(repo, deep, monkeypatch, capsys):
    """入口（autopilot.main の approve --by-advisor）から通す。相談役の記録を読む間に state.json が深い入れ子に壊れた形。"""
    d = blocked_spec(repo)
    both_ran(asked=d)
    real = advisor_approval.launches

    def launches_then_break(session, since):
        found = real(session, since)
        write_state(d, deep)
        return found

    monkeypatch.setattr(advisor_approval, "launches", launches_then_break)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "s1")
    monkeypatch.chdir(repo)
    rc = autopilot.main(["approve", str(d), "--by", "前提を直した", "--by-advisor"])
    out = capsys.readouterr().out
    assert rc != 0 and f"ERROR: {d.name} の state.json が読めない（RecursionError）ので、block より前の否を数えられない" in out, out


def test_agent_gate_decide_names_recursion_error_on_stderr_and_passes_when_the_state_json_becomes_deeply_nested_after_the_gate(repo, deep, monkeypatch, capsys):
    """入口（agent_gate.decide の評価役の起動）から通す。review_gate_of が読めた直後に state.json が深い入れ子に壊れた形。"""
    d = closed(repo)

    def gate_then_break(spec_dir):
        write_state(Path(spec_dir), deep)
        return (None,)

    monkeypatch.setattr(agent_gate, "review_gate_of", gate_then_break)
    payload = {"tool_name": "Agent", "tool_input": {"subagent_type": "spec-autopilot:autopilot-reviewer", "prompt": f"spec: {d}"}, "cwd": str(repo)}
    assert agent_gate.decide(payload) is None
    err = capsys.readouterr().err
    assert err.strip() == f"評価役の起動を記録できなかった（RecursionError）: {d}", err
