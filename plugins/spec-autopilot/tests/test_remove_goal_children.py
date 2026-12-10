"""目的の spec と子の spec の仕組みを外したこと（remove-goal-children の R1〜R5）を、入口（CLI・Stop hook・lineup.py next）から確かめる。"""
import json
import os
import sys
import time

import pytest

from test_advisor_approval import both_ran, out
from test_autopilot import GOOD_SPEC, PLUGIN, init_spec, repo, run, state, stop_hook, user_says  # noqa: F401（repo は fixture）
from test_lineup import line, queue, spec

sys.path.insert(0, str(PLUGIN / "scripts"))


@pytest.mark.parametrize("cmd", ["approve", "lint"])
def test_goal_flag_is_an_unknown_argument_for_approve_and_lint_and_writes_no_goal(repo, cmd):
    d = init_spec(repo)
    user_says(repo, prompt="目的 OK")
    extra = ["--by", "目的 OK"] if cmd == "approve" else []
    r = run(repo, cmd, str(d), *extra, "--goal")
    assert r.returncode == 2 and "unrecognized arguments: --goal" in r.stderr, out(r)
    assert "goal" not in state(d)


def test_goal_subcommand_is_unknown(repo):
    d = init_spec(repo)
    r = run(repo, "goal", str(d))
    assert r.returncode == 2 and "invalid choice: 'goal'" in r.stderr, out(r)


@pytest.mark.parametrize("parent_line", ["", "\n- 親 spec: 2026-01-01-parent\n- 親の要件: R1"])
def test_discovery_queue_by_advisor_asks_for_a_human_reply_with_or_without_a_parent_line(repo, parent_line):
    """R3: 親 spec の行の有無によらず、block の後の承認し直しと同じ門で、人の返事を求めて断る。"""
    d = init_spec(repo)
    (d / "spec.md").write_text(GOOD_SPEC.replace("- 大きさ: S", "- 大きさ: S" + parent_line), encoding="utf-8")
    time.sleep(0.02)
    both_ran(asked=d)
    r = run(repo, "approve", str(d), "--by", "子 OK", "--queue", "--by-advisor")
    assert r.returncode == 1 and r.stdout.startswith("ERROR") and "相談役で承認し直せるのは" in r.stdout and "人の返事が要る" in r.stdout, out(r)
    assert "親 spec" not in r.stdout.split("\n", 1)[0] and state(d)["phase"] == "discovery"


def test_stop_hook_does_not_demand_the_children_of_a_goal_recorded_in_goals_json(repo, tmp_path):
    """R4: sessions/<id>.goals.json に親を置いても、Stop hook は残りの子を回すよう求めない。"""
    parent = init_spec(repo)
    s = state(parent)
    s["goal"] = {"at": time.time(), "by": "目的 OK", "scope_sha256": "a" * 64}
    (parent / "state.json").write_text(json.dumps(s), encoding="utf-8")
    sessions = __import__("pathlib").Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "sessions"
    sessions.mkdir(parents=True, exist_ok=True)
    (sessions / "s1.goals.json").write_text(json.dumps([str(parent.resolve())]), encoding="utf-8")
    transcript = tmp_path / "main.jsonl"
    transcript.write_text(json.dumps({"type": "user", "origin": {"kind": "human"}, "message": {"role": "user", "content": "目的 OK"}}) + "\n", encoding="utf-8")
    r = stop_hook(repo, {"transcript_path": str(transcript)})
    assert r.returncode == 0, r.stderr
    assert "目的の spec" not in r.stdout and "decision" not in json.loads(r.stdout or "{}"), r.stdout


def test_status_and_lineup_next_do_not_print_the_handoff_memo_line(repo):
    a = spec(repo, "a")
    (a / "handoff.md").write_text("x\n", encoding="utf-8")
    st = run(repo, "status", str(a))
    assert st.returncode == 0 and "引き継ぎのメモ" not in st.stdout, out(st)
    queue(repo, a)
    r = line(repo, "next")
    assert r.returncode == 0 and "引き継ぎのメモ" not in r.stdout and a.name in r.stdout, r.stdout + r.stderr
    assert "handoff.md" not in (repo / ".git" / "info" / "exclude").read_text(encoding="utf-8")
