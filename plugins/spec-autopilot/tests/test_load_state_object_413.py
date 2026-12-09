"""#413: object でない state.json（`[1]`・`null`・`"x"`）を、load_state が 1 か所で ValueError にする。
読み手ごとの写し（isinstance … dict の 2 行・goal.load_object）は無く、どの読み手もほかの読めない形と同じ受け口で扱う。"""
import json
import re
import sys
from pathlib import Path

import pytest

from test_agent_gate import building as gate_building, dispatched, fire
from test_autopilot import PLUGIN, approved, context, init_spec, repo, run, session_start, user_says  # noqa: F401
from test_lineup import decision, line, queue, spec  # noqa: F401
from test_lineup_missing_state import deep, two_queued_first_without_state  # noqa: F401

sys.path.insert(0, str(PLUGIN / "scripts"))
import consent  # noqa: E402
import state as state_layer  # noqa: E402（tests のヘルパ関数 state と名前が重なるので別名）
import stats  # noqa: E402

FORMS = ["[1]", "null", '"x"']
SCRIPTS = PLUGIN / "scripts"


def write(d, body):
    (d / "state.json").write_text(body, encoding="utf-8")


@pytest.mark.parametrize("body", FORMS)
def test_load_state_raises_a_value_error_with_the_sentence_for_a_state_json_that_is_not_an_object(tmp_path, body):
    write(tmp_path, body)
    with pytest.raises(ValueError, match="state.json が object でない"):
        state_layer.load_state(tmp_path)


def test_load_state_returns_an_object_state_json_as_it_is(tmp_path):
    write(tmp_path, '{"phase": "building"}')
    assert state_layer.load_state(tmp_path) == {"phase": "building"}


@pytest.mark.parametrize("body", FORMS)
def test_stop_hook_names_value_error_in_the_reason_unreadable_for_a_recorded_spec_whose_state_json_is_not_an_object(repo, body):
    a, b = two_queued_first_without_state(repo)
    write(a, body)
    out = decision(repo)
    assert out.get("decision") == "block" and f"{a.name}: 判定できない（ValueError）" in out["reason"], out


@pytest.mark.parametrize("body", FORMS)
def test_stop_hook_names_value_error_for_a_building_spec_whose_state_json_becomes_not_an_object(repo, body):
    d = spec(repo, "a")
    user_says(repo)
    assert run(repo, "approve", str(d), "--by", "OK").returncode == 0
    assert json.loads((d / "state.json").read_text(encoding="utf-8")).get("phase") == "building"
    write(d, body)
    out = decision(repo)
    assert out.get("decision") == "block" and f"{d.name}: 判定できない（ValueError）" in out["reason"], out


@pytest.mark.parametrize("body", FORMS)
@pytest.mark.parametrize("cmd", ["lint", "status", "check", "done", "approve"])
def test_cli_names_value_error_and_the_sentence_and_not_attribute_error_for_a_state_json_that_is_not_an_object(repo, cmd, body):
    d = spec(repo, "a")
    user_says(repo)
    write(d, body)
    args = [cmd, str(d)] + (["--by", "OK"] if cmd == "approve" else [])
    r = run(repo, *args)
    assert r.returncode != 0 and "ValueError" in r.stderr and "state.json が object でない" in r.stderr, r.stdout + r.stderr
    assert "AttributeError" not in r.stderr, r.stderr


@pytest.mark.parametrize("body", FORMS)
def test_lineup_next_names_a_spec_whose_state_json_is_not_an_object_as_unreadable_value_error(repo, body):
    a, b = spec(repo, "a"), spec(repo, "b")
    queue(repo, a, b)
    write(a, body)
    r = line(repo, "next")
    assert r.returncode == 1 and f"ERROR: {a.name} の state.json が読めない（ValueError）" in r.stdout, r.stdout + r.stderr


@pytest.mark.parametrize("body", FORMS)
def test_approve_queue_refuses_when_a_dependency_state_json_is_not_an_object(repo, body):
    a, b = two_queued_first_without_state(repo)
    write(a, body)
    c = spec(repo, "c")
    user_says(repo)
    r = run(repo, "approve", str(c), "--by", "OK", "--queue")
    errors = [x for x in (r.stdout + r.stderr).splitlines() if x.startswith("ERROR")]
    assert r.returncode != 0 and len(errors) == 1 and a.name in errors[0] and "state.json が読めない（ValueError）" in errors[0], r.stdout + r.stderr


@pytest.mark.parametrize("body", FORMS)
def test_stats_line_names_value_error_and_the_sentence_for_a_state_json_that_is_not_an_object(tmp_path, body):
    write(tmp_path, body)
    assert stats.line(tmp_path) == f"{tmp_path.name}\t読めない（ValueError: state.json が object でない）"


def test_stats_line_reads_a_deeply_nested_state_json_as_one_unreadable_line_with_the_original_type_name(tmp_path, deep):
    write(tmp_path, deep)
    got = stats.line(tmp_path)
    assert "\n" not in got and got.startswith(f"{tmp_path.name}\t読めない（ValueError: ") and "RecursionError" in got, got


# --- R5: 写しが無い ---

def test_no_reader_keeps_a_copy_of_the_object_check_and_goal_has_no_load_object_and_stats_does_not_read_state_json_directly():
    for name in ("goal.py", "advisor_approval.py", "state.py", "lineup.py", "stats.py"):
        text = (SCRIPTS / name).read_text(encoding="utf-8")
        copies = re.findall(r"isinstance\([^()]*,\s*dict\)\)?:\s*\n\s*raise ValueError", text)
        # state.py の load_state だけが、object でない値を ValueError にする
        assert len(copies) == (1 if name == "state.py" else 0), name
    assert "load_object" not in (SCRIPTS / "goal.py").read_text(encoding="utf-8")
    assert "json.loads" not in (SCRIPTS / "stats.py").read_text(encoding="utf-8")


# --- R6: hook の止める・通す ---

@pytest.mark.parametrize("body", FORMS)
def test_agent_gate_denies_an_implementer_whose_spec_has_a_state_json_that_is_not_an_object(repo, body):
    d = dispatched(repo, gate_building(repo))
    write(d, body)
    r = fire(repo, f"{d}")
    assert r.returncode == 0, r.stdout + r.stderr
    out = json.loads(r.stdout)["hookSpecificOutput"] if r.stdout.strip() else {}
    assert out.get("permissionDecision") == "deny", r.stdout + r.stderr


@pytest.mark.parametrize("body", FORMS)
def test_session_start_asks_to_fix_a_recorded_spec_whose_state_json_is_not_an_object(repo, body):
    a, b = two_queued_first_without_state(repo)
    write(a, body)
    text = context(session_start(repo))
    assert f"{a}: state.json か成果物が読めない（ValueError）。直してから続ける" in text, text


# --- #413 の 2 本目: agent_gate.problem と consent.record も load_state で読む ---

HOOKS = PLUGIN / "hooks"


def deny_reason(r):
    assert r.returncode == 0, r.stdout + r.stderr
    return json.loads(r.stdout)["hookSpecificOutput"]["permissionDecisionReason"] if r.stdout.strip() else None


@pytest.mark.parametrize("body", FORMS)
def test_agent_gate_names_value_error_and_not_an_exception_in_the_middle_of_the_decision_for_a_state_json_that_is_not_an_object(repo, body):
    d = dispatched(repo, gate_building(repo))
    write(d, body)
    why = deny_reason(fire(repo, f"{d}"))
    assert f"{d} の state.json が読めない（ValueError）" in why and "判定の途中で例外が出た" not in why, why


@pytest.mark.parametrize("body", FORMS + ["{broken"])
def test_agent_gate_passes_when_the_first_named_spec_is_unreadable_and_the_second_is_dispatched(repo, body):
    bad = init_spec(repo, "bad")
    write(bad, body)
    good = dispatched(repo, gate_building(repo))
    assert deny_reason(fire(repo, f"{bad} と {good}")) is None


def test_agent_gate_denies_when_both_named_specs_are_unreadable_and_names_both(repo):
    a, b = init_spec(repo, "bad-a"), init_spec(repo, "bad-b")
    write(a, "[1]")
    write(b, "null")
    why = deny_reason(fire(repo, f"{a} と {b}"))
    assert f"{a} の state.json が読めない（ValueError）" in why and f"{b} の state.json が読めない（ValueError）" in why, why


def test_agent_gate_keeps_the_reason_for_deep_nesting_non_utf8_and_a_missing_state_json(repo, deep):
    d = dispatched(repo, gate_building(repo))
    write(d, deep)
    assert f"{d} の state.json が読めない（RecursionError）" in deny_reason(fire(repo, f"{d}"))
    (d / "state.json").write_bytes(b"\xff\xfe")
    assert f"{d} の state.json が読めない（UnicodeDecodeError）" in deny_reason(fire(repo, f"{d}"))
    (d / "state.json").unlink()
    assert "spec のディレクトリ" in deny_reason(fire(repo, f"{d}"))  # 無いディレクトリは名指しの対象にならない


@pytest.mark.parametrize("body", FORMS)
def test_consent_record_names_value_error_and_leaves_a_state_json_that_is_not_an_object_as_it_was(repo, body):
    d = init_spec(repo)
    write(d, body)
    assert consent.record(d) == ["state.json が読めない（ValueError）ので、承認の中身の記録は残さない"]
    assert (d / "state.json").read_text(encoding="utf-8") == body


def test_consent_record_names_recursion_error_for_a_deeply_nested_state_json_and_does_not_raise(repo, deep):
    d = init_spec(repo)
    write(d, deep)
    assert consent.record(d) == ["state.json が読めない（RecursionError）ので、承認の中身の記録は残さない"]
    assert (d / "state.json").read_text(encoding="utf-8") == deep


def test_consent_record_keeps_its_sentences_for_broken_json_non_utf8_and_a_missing_state_json(repo):
    d = init_spec(repo)
    write(d, "{broken")
    assert consent.record(d) == ["state.json が読めない（JSONDecodeError）ので、承認の中身の記録は残さない"]
    (d / "state.json").write_bytes(b"\xff\xfe")
    assert consent.record(d) == ["state.json が読めない（UnicodeDecodeError）ので、承認の中身の記録は残さない"]
    (d / "state.json").unlink()
    assert consent.record(d) == []


def test_consent_record_still_records_the_hash_in_an_object_state_json(repo):
    d = init_spec(repo)
    assert consent.record(d) == []
    assert "sha256" in json.loads((d / "state.json").read_text(encoding="utf-8"))["consent"]


def test_agent_gate_and_consent_do_not_read_state_json_with_json_loads():
    gate = (HOOKS / "agent_gate.py").read_text(encoding="utf-8")
    assert not [x for x in gate.splitlines() if "json.loads" in x and "state.json" in x]  # 残る json.loads は stdin の payload
    assert "json.loads" not in (SCRIPTS / "consent.py").read_text(encoding="utf-8")
