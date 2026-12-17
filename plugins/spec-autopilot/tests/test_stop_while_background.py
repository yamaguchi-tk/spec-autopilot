"""Stop hook は、背景のタスクが走っている間は turn を止めない（R1〜R3）。
spec は docs/specs/2026-12-12-stop-while-background/spec.md。入力の background_tasks は Claude Code の Stop hook の入力に合わせる
（要素は id・type・status・description を持つ object）。"""
import json
import subprocess
import sys

import pytest

from test_goal_loop import DEPLOY_AREA
from test_min_fixtures import SESSION, STOP, approved, edit_state, green, head, repo, spec_text  # noqa: F401（repo は fixture）

DONE = ["completed", "failed", "killed", "stopped", "cancelled"]
RUNNING = ["running", "pending", "in_progress"]
MISSING = object()


def task(status, n=1, kind="local_agent"):
    return {"id": f"task-{n}", "type": kind, "status": status, "description": f"背景のタスク {n}"}


def stop_with(root, background_tasks=MISSING):
    """payload に background_tasks を足して Stop hook を回す。MISSING なら入れない。"""
    payload = {"session_id": SESSION, "cwd": str(root), "stop_hook_active": False}
    if background_tasks is not MISSING:
        payload["background_tasks"] = background_tasks
    r = subprocess.run([sys.executable, str(STOP)], input=json.dumps(payload), cwd=root, capture_output=True, text=True)
    return r, (json.loads(r.stdout) if r.stdout.strip() else None)


def building_without_green(repo):
    d = approved(repo)
    return d


def merged_without_wait(repo):
    d = green(repo, text=spec_text(scope="マージ・デプロイ・QA まで") + DEPLOY_AREA)
    edit_state(d, phase="merged", merged={"sha": head(repo), "at": 1.0})
    return d


def unreadable_state(repo):
    d = approved(repo)
    (d / "state.json").write_text("{ここは JSON ではない", encoding="utf-8")
    return d


SPECS = {"building": building_without_green, "merged": merged_without_wait, "unreadable": unreadable_state}


def assert_blocks(r, answer):
    assert r.returncode == 0, r.stderr
    assert answer is not None and answer["decision"] == "block", r.stdout + r.stderr
    assert "Traceback" not in r.stderr


# ---- R1: 走っているタスクがあれば block しない ----

@pytest.mark.parametrize("kind", sorted(SPECS))
def test_r1_stop_stays_silent_while_a_background_task_is_running(repo, kind):
    SPECS[kind](repo)
    assert_blocks(*stop_with(repo, []))  # 同じ spec が、タスクが無ければ block される（前提）
    r, answer = stop_with(repo, [task("running")])
    assert r.returncode == 0 and r.stdout.strip() == "" and answer is None, r.stdout + r.stderr


@pytest.mark.parametrize("status", RUNNING)
def test_r1_stop_stays_silent_for_any_status_that_is_not_an_end_value(repo, status):
    approved(repo)
    r, answer = stop_with(repo, [task(status)])
    assert r.returncode == 0 and r.stdout.strip() == "" and answer is None, r.stdout + r.stderr


def test_r1_stop_stays_silent_when_one_task_runs_among_finished_ones(repo):
    approved(repo)
    tasks = [task(s, n) for n, s in enumerate(DONE, 1)] + [task("running", 9, kind="local_bash")]
    r, answer = stop_with(repo, tasks)
    assert r.returncode == 0 and r.stdout.strip() == "" and answer is None, r.stdout + r.stderr


def test_r1_stop_stays_silent_for_a_running_task_even_when_stop_hook_is_active(repo):
    approved(repo)
    payload = {"session_id": SESSION, "cwd": str(repo), "stop_hook_active": True, "background_tasks": [task("running")]}
    r = subprocess.run([sys.executable, str(STOP)], input=json.dumps(payload), cwd=repo, capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.strip() == "", r.stdout + r.stderr


# ---- R2: 一覧が無い・空・全部が終わりなら今と同じ判定 ----

@pytest.mark.parametrize("tasks", [MISSING, [], [task(s, n) for n, s in enumerate(DONE, 1)]], ids=["missing", "empty", "all-ended"])
def test_r2_stop_blocks_a_building_spec_without_green_when_no_task_is_running(repo, tasks):
    d = approved(repo)
    r, answer = stop_with(repo, tasks)
    assert_blocks(r, answer)
    assert "autopilot.py check" in answer["reason"] and str(d) in answer["reason"]


@pytest.mark.parametrize("status", DONE)
def test_r2_stop_blocks_when_the_only_task_has_the_end_status(repo, status):
    approved(repo)
    assert_blocks(*stop_with(repo, [task(status)]))


# ---- R3: 配列でない・要素が object でないときも今と同じ判定（例外で落ちない） ----

@pytest.mark.parametrize("value", ["running", {"id": "t", "status": "running"}, None], ids=["string", "object", "null"])
def test_r3_stop_blocks_when_background_tasks_is_not_an_array(repo, value):
    d = approved(repo)
    r, answer = stop_with(repo, value)
    assert_blocks(r, answer)
    assert "autopilot.py check" in answer["reason"] and str(d) in answer["reason"]
    assert "判定が出せなかった" not in answer["reason"]


@pytest.mark.parametrize("items", [["running"], [1], [None], ["running", 2]], ids=["string", "number", "null", "mixed"])
def test_r3_stop_blocks_when_the_elements_are_not_objects(repo, items):
    d = approved(repo)
    r, answer = stop_with(repo, items)
    assert_blocks(r, answer)
    assert "autopilot.py check" in answer["reason"] and str(d) in answer["reason"]
    assert "判定が出せなかった" not in answer["reason"]
