"""#411: JSON として読めても object でない state.json（`[1]` など）を、goal <親> と reply_errors で、読めない記録の 1 行にする。
同じ形を goal.py の読み手（parent_facts・child_link・last_sibling_queued_at・unreverted・remaining）でも、各自の倒れ方（None・skip・False・ValueError）にする。"""
import json
import sys

import pytest

from test_advisor_approval import both_ran, blocked_spec
from test_autopilot import PLUGIN, repo, run, state  # noqa: F401
from test_goal_child import child_spec, parent_goal
from test_goal_done import family
from test_goal_stop import demand, set_phase

for sub in ("hooks", "scripts"):
    sys.path.insert(0, str(PLUGIN / sub))
import advisor_approval  # noqa: E402
import autopilot  # noqa: E402
import goal  # noqa: E402

ARRAY = "[1]"


def write_state(d, body):
    (d / "state.json").write_text(body, encoding="utf-8")


def test_goal_names_the_parent_with_an_array_state_json_by_value_error_and_keeps_it(repo):
    parent, _ = family(repo, [("done", "R1、R2")])
    write_state(parent, ARRAY)
    r = run(repo, "goal", str(parent))
    assert r.returncode == 1 and f"ERROR: {parent.name} の state.json が読めない（ValueError）" in r.stdout, r.stdout + r.stderr
    assert "Traceback" not in r.stdout + r.stderr
    assert (parent / "state.json").read_text(encoding="utf-8") == ARRAY


def test_goal_names_the_parent_with_a_non_utf8_state_json_by_unicode_decode_error(repo):
    parent, _ = family(repo, [("done", "R1、R2")])
    (parent / "state.json").write_bytes(b"\xff\xfe{")
    r = run(repo, "goal", str(parent))
    assert r.returncode == 1 and f"ERROR: {parent.name} の state.json が読めない（UnicodeDecodeError）" in r.stdout, r.stdout + r.stderr


def test_goal_still_marks_the_parent_with_an_object_state_json_done(repo):
    parent, _ = family(repo, [("done", "R1、R2")])
    assert run(repo, "goal", str(parent)).returncode == 0
    assert state(parent)["phase"] == "done"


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


# T3: goal.py の、load_state の直後に .get を呼ぶほかの読み手


def test_parent_facts_reads_an_array_parent_state_json_as_no_goal_record(repo):
    parent = parent_goal(repo)
    write_state(parent, ARRAY)
    g, ids = goal.parent_facts(parent)
    assert g is None and ids  # 目的の記録は無し、要件は spec.md から読める


def test_child_link_reads_an_array_state_json_without_spec_md_as_no_link(repo):
    parent = parent_goal(repo)
    c = child_spec(repo, parent, "c1", reqs="R1")
    (c / "spec.md").unlink()
    write_state(c, ARRAY)
    assert goal.child_link(c) is None


def test_last_sibling_queued_at_skips_a_sibling_with_an_array_state_json(repo):
    parent = parent_goal(repo)
    a = child_spec(repo, parent, "c1", reqs="R1")
    b = child_spec(repo, parent, "c2", reqs="R2")
    write_state(b, ARRAY)
    assert goal.last_sibling_queued_at(a, parent.name) == 0.0


def test_unreverted_is_false_for_a_child_with_an_array_state_json(repo):
    parent = parent_goal(repo)
    c = child_spec(repo, parent, "c1", reqs="R1")
    write_state(c, ARRAY)
    assert goal.unreverted(c) is False


def test_remaining_raises_value_error_for_a_parent_with_an_array_state_json(repo):
    parent = parent_goal(repo)
    write_state(parent, ARRAY)
    with pytest.raises(ValueError):
        goal.remaining(parent, "s1")


def test_cover_names_a_child_with_an_array_state_json_and_no_spec_md_without_a_traceback(repo):
    parent, (a, b) = family(repo, [("done", "R1"), ("done", "R2")])
    write_state(b, ARRAY)
    (b / "spec.md").unlink()
    table, ids, unreadable = goal.cover(parent)
    assert ids and all(n != b.name for kids in table.values() for n, _ in kids)
