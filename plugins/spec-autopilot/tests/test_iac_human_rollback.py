"""IaC の spec では、本番を戻す操作を agent にさせず人に回す（Issue #291）。
R1・R2 は deploy.scope_lint、R4 は deploy.production_errors を直に、R3・R4 の入口は CLI（偽の gh）で確かめる。"""
import json
import time

import pytest

from test_deploy_equivalence import CMD, FULL, MERGE, PR, REVERT, build, merge, smoke, spec
from test_overnight import deployed, full_spec, gh, git_head, night, scoped  # noqa: F401（gh は fixture）
from test_autopilot import init_spec, make_done, repo, run, state, stop_hook, user_says  # noqa: F401（repo は fixture）
from test_rollback import base_commit, merged_and_deployed, smoke as smoke_qa  # noqa: F401

import deploy  # noqa: E402（scripts の path は test_deploy_equivalence が足す）

PROC = "手順: removed ブロックで state から外す PR をマージする"
STEPS = "removed ブロックで state から外す PR をマージする"


def with_playbook(text, names):
    return text.replace("- 予算: 60 分\n", f"- 予算: 60 分\n- playbook: {names}\n")


def lint(rows, playbook, local=True):
    errors, _ = deploy.scope_lint(with_playbook(spec(rows=rows, local=local), playbook))
    return errors


def rollback_errors(rows, playbook):
    return [e for e in lint(rows, playbook) if "ロールバック" in e]


def iac_spec(repo, scope, **rows):
    """`- playbook: iac` の spec を承認して building にする。"""
    d = init_spec(repo)
    text = scoped(scope, **rows).replace("- playbook: feature", "- playbook: iac")
    (d / "spec.md").write_text(deployed(text) if scope == FULL else text, encoding="utf-8")
    user_says(repo)
    r = run(repo, "approve", str(d), "--by", "OK")
    assert r.returncode == 0, r.stdout + r.stderr
    return d


# --- R1・R2: lint ---

@pytest.mark.parametrize("scope", [FULL, MERGE, PR])
def test_lint_takes_a_human_procedure_rollback_in_every_scope(scope):
    assert rollback_errors({"範囲": scope, "ロールバック": PROC}, "iac") == []
    assert rollback_errors({"範囲": scope, "ロールバック": PROC}, "feature") == []


@pytest.mark.parametrize("value", ["手順:", "手順:   ", "戻す手順: x"])
def test_lint_still_refuses_a_procedure_without_a_body(value):
    assert rollback_errors({"ロールバック": value}, "feature") != []


@pytest.mark.parametrize("scope, rollback, expect_error", [
    (FULL, REVERT, True), (FULL, CMD, True), (FULL, PROC, False),
    (MERGE, REVERT, True), (MERGE, CMD, True), (MERGE, PROC, False),
    (PR, REVERT, False), (PR, CMD, False), (PR, PROC, False),
])
def test_lint_demands_a_procedure_for_an_iac_spec_that_merges(scope, rollback, expect_error):
    errors = rollback_errors({"範囲": scope, "ロールバック": rollback}, "iac")
    assert bool(errors) == expect_error, errors
    assert not expect_error or "手順:" in errors[0] and "iac" in errors[0]


@pytest.mark.parametrize("playbook", ["feature", "bug-fix、feature", "なし（理由）"])
def test_lint_does_not_demand_a_procedure_without_the_iac_playbook(playbook):
    assert rollback_errors({"範囲": FULL, "ロールバック": REVERT}, playbook) == []


def test_lint_finds_iac_among_several_playbooks_and_ignores_a_comment():
    assert rollback_errors({"範囲": MERGE, "ロールバック": REVERT}, "feature、iac") != []
    text = spec(rows={"範囲": MERGE, "ロールバック": REVERT}, local=True).replace(
        "- 予算: 60 分\n", "- 予算: 60 分\n- playbook: feature\n<!-- - playbook: iac -->\n")
    assert not [e for e in deploy.scope_lint(text)[0] if "ロールバック" in e]


# --- 戻しを断るかの 1 つの判定 ---

@pytest.mark.parametrize("rollback, playbook, refused", [
    (PROC, "feature", True), (REVERT, "iac", True), (CMD, "iac", True), (REVERT, "feature、iac", True),
    (REVERT, "feature", False), (CMD, "feature", False),
])
def test_agent_cannot_rollback_when_the_rollback_is_a_procedure_or_the_playbook_is_iac(rollback, playbook, refused):
    text = with_playbook(spec(rows={"ロールバック": rollback}), playbook)
    assert deploy.agent_cannot_rollback(text) is refused


def test_human_rollback_returns_the_procedure_text():
    assert deploy.human_rollback(spec(rows={"ロールバック": PROC})) == STEPS
    assert deploy.human_rollback(spec(rows={"ロールバック": REVERT})) is None
    assert deploy.human_rollback(spec(rows={"ロールバック": CMD})) is None


def cli_lint(repo, scope, playbook, rollback):
    d = init_spec(repo)
    text = scoped(scope, **{"ロールバック": rollback}).replace("- playbook: feature", f"- playbook: {playbook}")
    (d / "spec.md").write_text(deployed(text) if scope == FULL else text, encoding="utf-8")
    return d, run(repo, "lint", str(d))


@pytest.mark.parametrize("rollback", ["", REVERT, "コマンド: ./deploy.sh"], ids=["empty", "revert", "command"])
def test_cli_lint_and_approve_refuse_an_iac_merge_spec_without_a_procedure(repo, rollback):
    d, r = cli_lint(repo, MERGE, "iac", rollback)
    assert r.returncode == 1, r.stdout
    assert "「手順: <人が打つ戻し方>」にする" in r.stdout, r.stdout
    user_says(repo)
    a = run(repo, "approve", str(d), "--by", "OK")
    assert a.returncode != 0 and "「手順: <人が打つ戻し方>」にする" in a.stdout + a.stderr


def test_cli_lint_takes_an_iac_merge_spec_with_a_procedure(repo):
    _, r = cli_lint(repo, MERGE, "iac", PROC)
    assert "手順: <人が打つ戻し方>" not in r.stdout, r.stdout


def test_cli_lint_does_not_demand_a_procedure_for_an_iac_spec_that_stops_at_the_pr(repo):
    _, r = cli_lint(repo, PR, "iac", "")
    assert "手順: <人が打つ戻し方>" not in r.stdout, r.stdout


def test_lint_demands_a_procedure_for_an_empty_rollback_of_an_iac_merge_spec():
    errors = rollback_errors({"範囲": MERGE, "ロールバック": ""}, "iac")
    assert any("手順: <人が打つ戻し方>" in e for e in errors), errors


# --- R3: 戻したと記録する 3 つの入口 ---

def refuses(r):
    assert r.returncode != 0, r.stdout + r.stderr
    return "agent は戻さない" in r.stdout + r.stderr and "block --no-rollback" in r.stdout + r.stderr


def assert_three_entrances_refuse_and_record_nothing(repo, d, tmp_path):
    before = state(d)
    ev = tmp_path / "rb.txt"
    ev.write_text("$ ./rollback.sh\nok\n", encoding="utf-8")
    assert refuses(night(repo, "ready", str(d), "--pr", "8", "--rollback"))
    assert refuses(night(repo, "merged", str(d), "--pr", "8", "--rollback", "--reason", "smoke が落ちた"))
    assert refuses(night(repo, "rolled-back", str(d), "--evidence", str(ev), "--reason", "smoke が落ちた"))
    after = state(d)
    assert after.get("merges") == before.get("merges") and not after.get("rolled_back")


def test_a_procedure_spec_refuses_ready_merged_and_rolled_back_even_when_broken(repo, gh, tmp_path):
    d = iac_spec(repo, FULL, **{"ロールバック": PROC})
    base_commit(repo)
    make_done(repo, d)
    merged_and_deployed(repo, gh, d)
    assert smoke_qa(repo, d, tmp_path, "fail").returncode == 0
    assert_three_entrances_refuse_and_record_nothing(repo, d, tmp_path)


def test_a_feature_spec_with_a_procedure_refuses_the_three_rollback_entrances(repo, gh, tmp_path):
    d = full_spec(repo, FULL, **{"ロールバック": PROC})
    assert_three_entrances_refuse_and_record_nothing(repo, d, tmp_path)


def test_an_iac_merge_spec_with_a_procedure_refuses_the_three_rollback_entrances(repo, gh, tmp_path):
    d = iac_spec(repo, MERGE, **{"ロールバック": PROC})
    assert_three_entrances_refuse_and_record_nothing(repo, d, tmp_path)


@pytest.mark.parametrize("rollback", [REVERT, "コマンド: ./rollback.sh"])
def test_an_iac_playbook_spec_refuses_the_three_rollback_entrances_without_a_procedure(repo, gh, tmp_path, rollback):
    d = iac_spec(repo, PR, **{"ロールバック": rollback})  # 範囲が PR までなら lint は revert・コマンドも受ける
    assert_three_entrances_refuse_and_record_nothing(repo, d, tmp_path)


@pytest.mark.parametrize("rewrite", [
    {"- playbook: iac": "- playbook: feature", PROC: REVERT},
    {"- playbook: iac": "- playbook: feature", PROC: "コマンド: ./rollback.sh"},
], ids=["to_revert", "to_command"])
def test_a_spec_rewritten_after_approval_refuses_ready_and_merged_rollback(repo, gh, rewrite):
    d = iac_spec(repo, MERGE, **{"ロールバック": PROC})
    before = state(d)
    text = (d / "spec.md").read_text(encoding="utf-8")
    for old, new in rewrite.items():
        assert old in text
        text = text.replace(old, new)
    (d / "spec.md").write_text(text, encoding="utf-8")
    assert refuses(night(repo, "ready", str(d), "--pr", "8", "--rollback"))
    assert refuses(night(repo, "merged", str(d), "--pr", "8", "--rollback", "--reason", "smoke が落ちた"))
    assert state(d).get("merges") == before.get("merges")


# --- R4: 本番が良くないときの文 ---

def procedure_message(tmp_path, playbook="feature", rollback=PROC, **state_):
    return build(tmp_path, with_playbook(spec(rows={"ロールバック": rollback}), playbook), **state_)


BAD = {
    "smoke_fail": {"merges": [merge("m1", 10)], "qa_runs": [smoke("fail", 30)]},
    "smoke_unknown": {"merges": [merge("m1", 10)], "qa_runs": [smoke("unknown", 30)]},
    "past_post_merge_budget": {"merges": [merge("m1", 10)], "merged_at": time.time() - 7200},
}


@pytest.mark.parametrize("case", list(BAD))
@pytest.mark.parametrize("playbook, rollback, shows_steps", [("feature", PROC, True), ("iac", REVERT, False)])
def test_production_errors_hand_a_no_rollback_spec_to_a_person(tmp_path, case, playbook, rollback, shows_steps):
    d, s = procedure_message(tmp_path, playbook, rollback, **BAD[case])
    msg = deploy.production_errors(d, s, done=False)[0]
    assert "block --no-rollback" in msg and "戻さず" in msg, msg
    assert ("ready --rollback" in msg or "rolled-back" in msg or "revert の PR を出し" in msg) is False, msg
    assert (STEPS in msg) is shows_steps, msg


def test_production_errors_hand_over_when_the_awaits_cannot_be_read(tmp_path):
    d, s = procedure_message(tmp_path, merges=[merge("m1", 10)])
    (d / "awaits.jsonl").write_text("not json\n", encoding="utf-8")
    msg = deploy.production_errors(d, s, done=False)[0]
    assert "block --no-rollback" in msg and STEPS in msg and "ready --rollback" not in msg, msg


def test_production_errors_hand_over_when_the_rework_ladder_ran_out(tmp_path):
    d, s = procedure_message(tmp_path, merges=[merge("m1", 10)], qa_runs=[smoke("pass", 30)],
                             reworks={"R1": ["a", "b"]})
    (d / "qa.md").write_text("# QA\n\n| 要件 | 結果 | 証拠 |\n|---|---|---|\n| R1 | fail | x |\n", encoding="utf-8")
    msg = deploy.production_errors(d, s, done=False)[0]
    assert "block --no-rollback" in msg and STEPS in msg and "ready --rollback" not in msg, msg


def test_production_errors_still_ask_a_feature_spec_to_roll_back(tmp_path):
    d, s = procedure_message(tmp_path, "feature", REVERT, **BAD["smoke_fail"])
    msg = deploy.production_errors(d, s, done=False)[0]
    assert "ready --rollback" in msg and "block --no-rollback で人に示す" in msg


def test_check_stop_hook_ready_and_block_hand_a_broken_procedure_spec_to_a_person(repo, gh, tmp_path):
    d = iac_spec(repo, FULL, **{"ロールバック": PROC})
    base_commit(repo)
    make_done(repo, d)
    merged_and_deployed(repo, gh, d)
    assert smoke_qa(repo, d, tmp_path, "fail").returncode == 0
    r = run(repo, "check", str(d))
    assert STEPS in r.stdout and "block --no-rollback" in r.stdout and "ready --rollback" not in r.stdout, r.stdout
    s = state(d)
    s["merged_at"] = time.time() - s["post_budget_min"] * 3 * 60
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")
    reason = json.loads(stop_hook(repo).stdout)["reason"]
    assert STEPS in reason and "block --no-rollback" in reason and "ready --rollback" not in reason, reason
    gh.answers("pr view", [{"out": {"state": "OPEN", "headRefOid": git_head(repo)}}])
    r = night(repo, "ready", str(d), "--pr", "9")
    assert r.returncode == 1 and r.stdout.startswith("ERROR: ") and STEPS in r.stdout.splitlines()[0], r.stdout
    r = run(repo, "block", str(d), "--req", "R2", "--reason", "x", "--evidence", "y")
    assert r.returncode != 0 and STEPS in (r.stdout + r.stderr)
    r = run(repo, "block", str(d), "--req", "R2", "--reason", "x", "--evidence", "y", "--no-rollback", STEPS)
    assert r.returncode == 0, r.stdout + r.stderr
    assert STEPS in "\n".join(night(repo, "report", str(d)).stdout.splitlines()[:4])
