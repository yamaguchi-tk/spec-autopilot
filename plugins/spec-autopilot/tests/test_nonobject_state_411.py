"""#411: JSON として読めても object でない state.json（`[1]` など）を、reply_errors で、読めない記録の 1 行にする。"""
import json
import sys

import pytest

from test_advisor_approval import both_ran, blocked_spec
from test_autopilot import PLUGIN, repo, run, state  # noqa: F401

for sub in ("hooks", "scripts"):
    sys.path.insert(0, str(PLUGIN / sub))
import advisor_approval  # noqa: E402
import autopilot  # noqa: E402

ARRAY = "[1]"


def write_state(d, body):
    (d / "state.json").write_text(body, encoding="utf-8")


def test_reply_errors_names_the_array_state_json_by_value_error(repo):
    d = blocked_spec(repo)
    both_ran(asked=d)
    write_state(d, ARRAY)
    errors, excused = advisor_approval.reply_errors("s1", 0.0, d)
    assert f"{d.name} の state.json が読めない（ValueError）ので、block より前の否を数えられない" in errors and excused == []


def test_reply_errors_names_the_non_utf8_state_json_by_unicode_decode_error(repo):
    d = blocked_spec(repo)
    both_ran(asked=d)
    (d / "state.json").write_bytes(b"\xff\xfe{")
    errors, _ = advisor_approval.reply_errors("s1", 0.0, d)
    assert f"{d.name} の state.json が読めない（UnicodeDecodeError）ので、block より前の否を数えられない" in errors


def test_approve_by_advisor_error_names_value_error_and_does_not_approve_when_the_state_json_becomes_an_array_while_counting_refusals(repo, monkeypatch, capsys):
    """入口（autopilot.main の approve --by-advisor）から通す。相談役の記録を読む間に state.json が配列に書き換わった形。"""
    d = blocked_spec(repo)
    both_ran(asked=d)
    real = advisor_approval.launches

    def launches_then_break(session, since):
        found = real(session, since)
        write_state(d, ARRAY)
        return found

    monkeypatch.setattr(advisor_approval, "launches", launches_then_break)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "s1")
    monkeypatch.chdir(repo)
    rc = autopilot.main(["approve", str(d), "--by", "前提を直した", "--by-advisor"])
    out = capsys.readouterr().out
    assert rc != 0 and f"ERROR: {d.name} の state.json が読めない（ValueError）ので、block より前の否を数えられない" in out, out
    assert (d / "state.json").read_text(encoding="utf-8") == ARRAY  # 承認の記録で上書きしない
