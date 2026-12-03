"""main の入力トークンと、何もしないで起きた回（人でない知らせで起きて tool を 1 つも呼ばずに終えた turn）を、
transcript から数えることを確かめる（done が state.json に残し、stats.py が出す）。"""
import json
import subprocess
import sys
import time

import pytest

from test_anomalies import prompt_with_transcript, reply, result, say, tool
from test_autopilot import PLUGIN, approved, done_spec, iso, make_done, repo, run, state, transcript, user_says  # noqa: F401（repo は fixture）

sys.path.insert(0, str(PLUGIN / "scripts"))
import transcript as tr  # noqa: E402

STATS = PLUGIN / "scripts" / "stats.py"


def used(row, mid, inp=100, read=1000, made=10):
    row["message"]["id"] = mid
    row["message"]["usage"] = {"input_tokens": inp, "cache_read_input_tokens": read, "cache_creation_input_tokens": made, "output_tokens": 5}
    return row


def stats_last(d):
    return subprocess.run([sys.executable, str(STATS), str(d)], capture_output=True, text=True).stdout.rstrip("\n").split("\t")[-1]


def woke(text="<task-notification>\n<task-id>b1</task-id>\n</task-notification>", ago=30, kind="task-notification"):
    return {**say(text, ago=ago), "origin": {"kind": kind}}


def test_main_usage_counts_each_message_once_from_since_and_skips_subagent_rows(tmp_path):
    rows = [used(reply(ago=300), "m0"),  # since より前
            used(tool("Bash", {"command": "ls"}, ago=20, tid="t1"), "m1"), used(reply(ago=20), "m1"),  # 同じ message の 2 行は 1 回
            result("t1", ago=19), used(reply(ago=18), "m2", inp=1, read=2, made=3),
            {**used(reply(ago=17), "m3"), "isSidechain": True}]
    u = tr.main_usage(transcript(tmp_path, *rows), since=time.time() - 60)
    assert u["input_tokens"] == 1110 + 6 and u["calls"] == 2


def test_main_usage_counts_wakes_and_idle_wakes(tmp_path):
    rows = [say("OK", ago=50), used(reply(ago=49), "h1"),  # 人の発言の turn は起きた回に数えない
            woke(ago=40), used(reply("まだ待っている", ago=39), "w1"),  # 何もしないで起きた回
            woke(ago=30, kind="scheduled"), used(tool("Bash", {"command": "ls"}, ago=29, tid="t1"), "w2"), result("t1", ago=28),
            used(reply(ago=27), "w3"),  # tool を呼んだので何もしないに数えない
            woke(ago=20), used(reply(ago=19), "w4")]
    u = tr.main_usage(transcript(tmp_path, *rows), since=time.time() - 60)
    assert (u["wakes"], u["idle_wakes"]) == (3, 2)


def test_main_usage_without_a_transcript_is_none():
    assert tr.main_usage(None, since=0) is None


def test_done_records_and_prints_the_main_usage_and_stats_shows_it(repo, tmp_path):
    path = transcript(tmp_path)
    d = approved(repo)
    prompt_with_transcript(repo, path)
    with path.open("a", encoding="utf-8") as f:
        for row in (used(reply(ago=-2), "m1"), woke(ago=-3), used(reply(ago=-4), "m2")):
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    make_done(repo, d)
    r = run(repo, "done", str(d))
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(d)["main_usage"] == {"input_tokens": 2220, "calls": 2, "wakes": 1, "idle_wakes": 1}
    assert "main: 入力 2220 トークン（呼び出し 2 回）、起きた回 1（何もしないで 1）" in r.stdout
    out = subprocess.run([sys.executable, str(STATS), str(d)], capture_output=True, text=True).stdout
    assert out.rstrip("\n").split("\t")[-1] == "main 入力 2220 トークン・起きた 1 回（何もしないで 1）"


def test_stats_says_not_measured_without_main_usage(tmp_path):
    d = tmp_path / "old"
    d.mkdir()
    (d / "state.json").write_text(json.dumps({"approved_at": 1.0, "done_at": 61.0}), encoding="utf-8")
    out = subprocess.run([sys.executable, str(STATS), str(d)], capture_output=True, text=True).stdout
    assert out.rstrip("\n").split("\t")[-1] == "main 計っていない"


def test_wakes_are_not_measured_when_no_row_in_the_window_has_an_origin(tmp_path):
    # headless（claude -p）の transcript は origin を書かないので、起きた回を 0 と数えずに「計っていない」にする
    rows = [say("OK", ago=40), used(reply(ago=39), "m1"), say("<task-notification>x</task-notification>", ago=30), used(reply(ago=29), "m2")]
    u = tr.main_usage(transcript(tmp_path, *rows), since=time.time() - 60)
    assert u == {"input_tokens": 2220, "calls": 2, "wakes": None, "idle_wakes": None}
    assert tr.usage_line(u) == "入力 2220 トークン（呼び出し 2 回）、起きた回は計っていない"


def test_reapproval_moves_main_usage_to_the_history_and_stats_sums_the_rounds(repo):
    d = done_spec(repo)
    s = state(d)
    s["main_usage"] = {"input_tokens": 100, "calls": 1, "wakes": 2, "idle_wakes": 1}
    (d / "state.json").write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
    user_says(repo, prompt="直してからマージ")
    assert run(repo, "approve", str(d), "--by", "直す").returncode == 0
    s = state(d)
    assert "main_usage" not in s and s["history"][-1]["main_usage"]["input_tokens"] == 100
    s["main_usage"] = {"input_tokens": 50, "calls": 1, "wakes": 1, "idle_wakes": 1}
    (d / "state.json").write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
    assert stats_last(d) == "main 入力 150 トークン・起きた 3 回（何もしないで 2）"


def test_block_records_the_main_usage(repo, tmp_path):
    path = transcript(tmp_path)
    d = approved(repo)
    prompt_with_transcript(repo, path)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(used(reply(ago=-2), "m1"), ensure_ascii=False) + "\n")
    assert run(repo, "block", str(d), "--req", "R1", "--reason", "x", "--evidence", "y").returncode == 0
    assert state(d)["main_usage"]["input_tokens"] == 1110


@pytest.mark.parametrize("usage", [{}, {"input_tokens": "x"}, [1]])
def test_stats_with_a_broken_main_usage_says_not_measured(tmp_path, usage):
    d = tmp_path / "bad"
    d.mkdir()
    (d / "state.json").write_text(json.dumps({"approved_at": 1.0, "done_at": 61.0, "main_usage": usage}), encoding="utf-8")
    assert stats_last(d) == "main 計っていない"


def test_wakes_are_zero_when_the_origin_is_only_before_since(tmp_path):
    # 対話のセッションの origin は承認の発言（since より前）にあり、窓の中は tool の結果だけ: 起きた回は 0 と計る
    rows = [{**say("OK", ago=100), "origin": {"kind": "human"}}, used(tool("Agent", {"prompt": "T1"}, ago=30, tid="a1"), "m1"), result("a1", ago=20)]
    u = tr.main_usage(transcript(tmp_path, *rows), since=time.time() - 60)
    assert (u["wakes"], u["idle_wakes"]) == (0, 0)


def test_a_wake_that_only_sets_a_timer_or_stops_a_task_is_idle(tmp_path):
    rows = [woke(ago=40), used(reply(ago=39), "m1"), {**say("Stop hook feedback:\nx", ago=38), "isMeta": True},
            used(tool("Bash", {"command": "sleep 900", "run_in_background": True}, ago=37, tid="t1"), "m2"), result("t1", ago=36),
            woke(ago=30), used(tool("TaskStop", {"task_id": "b1"}, ago=29, tid="t2"), "m3"), result("t2", ago=28),
            woke(ago=20), used(tool("Bash", {"command": "git status"}, ago=19, tid="t3"), "m4"), result("t3", ago=18)]
    u = tr.main_usage(transcript(tmp_path, *rows), since=time.time() - 60)
    assert (u["wakes"], u["idle_wakes"]) == (3, 2)


def test_a_compact_summary_does_not_end_a_wake(tmp_path):
    rows = [woke(ago=40), {**say("This session is being continued", ago=39), "isCompactSummary": True},
            used(tool("Bash", {"command": "git status"}, ago=38, tid="t1"), "m1"), result("t1", ago=37)]
    u = tr.main_usage(transcript(tmp_path, *rows), since=time.time() - 60)
    assert (u["wakes"], u["idle_wakes"]) == (1, 0)
