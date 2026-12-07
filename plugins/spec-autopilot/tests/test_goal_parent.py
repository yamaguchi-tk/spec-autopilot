"""子の親とのつながり（state.json の parent）を、承認の道を問わず残すこと（#376）。
spec.md は子のブランチでだけ追われる。切り替えは spec.md を消すことで再現する（state.json は git が追わないので残る）。"""
import time

import pytest

from test_advisor_approval import both_ran, out, subagent_ran, touch_spec
from test_autopilot import repo, run, state, user_says  # noqa: F401（repo は fixture）
from test_goal_block import block_with_rollback_note, leave_branch
from test_goal_child import child_spec, parent_goal, queue_by_advisor
from test_goal_stop import human_row, set_phase, stop
from test_light import light


def human_queue(repo, d):
    user_says(repo)
    r = run(repo, "approve", str(d), "--by", "子 OK", "--queue")
    assert r.returncode == 0, out(r)


def set_reqs(d, old, new):
    text = (d / "spec.md").read_text(encoding="utf-8")
    assert f"- 親の要件: {old}" in text
    (d / "spec.md").write_text(text.replace(f"- 親の要件: {old}", f"- 親の要件: {new}"), encoding="utf-8")


def test_stop_does_not_demand_a_child_while_a_human_queued_child_blocked_with_production_unreverted_after_its_spec_md_is_gone(repo, tmp_path):
    parent = parent_goal(repo)
    c1 = child_spec(repo, parent, "c1", "R1")
    human_queue(repo, c1)
    block_with_rollback_note(c1, True)
    leave_branch(c1)
    assert stop(repo, tmp_path, human_row()).get("decision") != "block"


def test_goal_command_counts_a_human_queued_done_child_as_the_owner_of_its_requirements_after_its_spec_md_is_gone(repo, tmp_path):
    parent = parent_goal(repo)
    c1 = child_spec(repo, parent, "c1", "R1、R2")
    human_queue(repo, c1)
    set_phase(c1, "done")
    leave_branch(c1)
    r = run(repo, "goal", str(parent))
    assert f"R1: {c1.name}（done）" in r.stdout and f"R2: {c1.name}（done）" in r.stdout and "子なし" not in r.stdout, out(r)
    assert stop(repo, tmp_path, human_row()).get("decision") != "block"


def test_goal_command_counts_a_refused_child_fixed_and_approved_by_the_human_as_the_owner_of_the_fixed_requirement(repo):
    parent = parent_goal(repo)
    c1 = child_spec(repo, parent, "c1", "R1")
    subagent_ran("fable-advisor", "承認: 否\n", asked=c1)
    touch_spec(c1)
    both_ran(asked=c1)
    assert queue_by_advisor(repo, c1).returncode == 1
    set_reqs(c1, "R1", "R2")
    human_queue(repo, c1)
    set_phase(c1, "done")
    leave_branch(c1)
    r = run(repo, "goal", str(parent))
    assert f"R2: {c1.name}（done）" in r.stdout and f"R1: {c1.name}" not in r.stdout, out(r)


def test_goal_command_counts_a_light_approved_child_as_the_owner_of_its_requirement_after_its_spec_md_is_gone(repo):
    parent = parent_goal(repo)
    c1 = child_spec(repo, parent, "c1", "R1")
    r = light(repo, "approve", str(c1), "--source", "Issue #1 の受入条件")
    assert r.returncode == 0, out(r)
    leave_branch(c1)
    r = run(repo, "goal", str(parent))
    assert f"R1: {c1.name}（building）" in r.stdout and "R1: 子なし" not in r.stdout, out(r)


@pytest.mark.parametrize("by_advisor", [False, True])
def test_goal_command_counts_a_blocked_child_reapproved_with_a_fixed_requirement_as_the_owner_of_the_fixed_requirement(repo, by_advisor):
    parent = parent_goal(repo)
    c1 = child_spec(repo, parent, "c1", "R1")
    user_says(repo)
    assert run(repo, "approve", str(c1), "--by", "子 OK").returncode == 0
    assert run(repo, "block", str(c1), "--req", "R1", "--reason", "要件を直す", "--evidence", "x").returncode == 0
    time.sleep(0.02)
    set_reqs(c1, "R1", "R2")
    time.sleep(0.02)
    if by_advisor:
        both_ran(asked=c1)
        r = run(repo, "approve", str(c1), "--by", "直した", "--by-advisor")
    else:
        user_says(repo)
        r = run(repo, "approve", str(c1), "--by", "直した")
    assert r.returncode == 0, out(r)
    leave_branch(c1)
    r = run(repo, "goal", str(parent))
    assert f"R2: {c1.name}（building）" in r.stdout and f"R1: {c1.name}" not in r.stdout, out(r)
