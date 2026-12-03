"""stats.py（spec ごとの実装役の起動の回数・分数・最初の high・巡の 1 行）を、state.json を置いて入口から通して確かめる。"""
import json
import subprocess
import sys
import time
from pathlib import Path

STATS = Path(__file__).resolve().parents[1] / "scripts" / "stats.py"
T0 = 1_000_000.0


def spec(tmp_path, name, state=None, raw=None):
    d = tmp_path / name
    d.mkdir()
    if raw is not None:
        (d / "state.json").write_text(raw, encoding="utf-8")
    elif state is not None:
        (d / "state.json").write_text(json.dumps(state), encoding="utf-8")
    return d


def stats(*dirs):
    r = subprocess.run([sys.executable, str(STATS), *map(str, dirs)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return [line.split("\t") for line in r.stdout.splitlines()]


def disp(base, at, tasks=("T1",)):
    return {"base": base, "at": at, "tasks": list(tasks)}


def test_stats_prints_dispatch_count_minutes_first_high_and_rounds(tmp_path):
    d = spec(tmp_path, "s1", {
        "approved_at": T0, "done_at": T0 + 1800, "paused_sec": 300,
        "dispatches": [disp("a", T0 + 10, ("T1", "T2")), disp("b", T0 + 900)],
        "reviews": [{"high": ["R1", "R2"], "at": T0 + 800}, {"high": [], "at": T0 + 1500}],
    })
    assert stats(d) == [["s1", "実装役 2 回（dispatch の数）", "25.0 分", "最初の high 2", "巡 2", "main 計っていない"]]


def test_stats_counts_reapproved_rounds_and_carried_dispatch_once(tmp_path):
    carried = disp("a", T0 + 10)
    d = spec(tmp_path, "s2", {
        "approved_at": T0 + 5000, "done_at": T0 + 5600, "paused_sec": 0,
        "history": [
            {"phase": "blocked", "approved_at": T0, "blocked": {"at": T0 + 1200}, "paused_sec": 0,
             "dispatches": [carried], "reviews": [{"high": ["R1"], "at": T0 + 1000}]},
            {"phase": "wait", "blocked": {"at": T0 + 2000}},
        ],
        "dispatches": [carried, disp("c", T0 + 5100)],
        "reviews": [{"high": [], "at": T0 + 5500}],
    })
    assert stats(d) == [["s2", "実装役 2 回（dispatch の数）", "30.0 分", "最初の high 1", "巡 2", "main 計っていない"]]


def test_stats_first_high_skips_rounds_without_reviews_and_says_none_without_any(tmp_path):
    a = spec(tmp_path, "a", {"approved_at": T0, "done_at": T0 + 60,
                             "history": [{"approved_at": T0 - 100, "done_at": T0 - 40}, {"phase": "block"}],
                             "dispatches": [disp("a", T0 + 1)], "reviews": [{"high": ["R1", "R2", "R3"], "at": T0 + 50}]})
    b = spec(tmp_path, "b", {"approved_at": T0, "done_at": T0 + 60, "dispatches": [disp("a", T0 + 1)]})
    assert [r[3:5] for r in stats(a, b)] == [["最初の high 3", "巡 1"], ["最初の high なし", "巡 0"]]


def test_stats_blocked_spec_ends_at_blocked_at_and_open_spec_runs_to_now(tmp_path):
    blocked = spec(tmp_path, "blk", {"approved_at": T0, "blocked": {"at": T0 + 600}})
    running = spec(tmp_path, "run", {"approved_at": time.time() - 120})
    rows = stats(blocked, running)
    assert rows[0][2] == "10.0 分"
    assert rows[1][2] in ("2.0 分", "2.1 分")
    assert rows[1][1] == "実装役 0 回（dispatch の数）"


def test_stats_unreadable_and_unapproved_specs_print_a_reason_and_other_rows_still_print(tmp_path):
    ok = spec(tmp_path, "ok", {"approved_at": T0, "done_at": T0 + 60, "dispatches": [disp("a", 1)]})
    missing = spec(tmp_path, "missing")
    broken = spec(tmp_path, "broken", raw="{not json")
    listed = spec(tmp_path, "listed", raw="[]")
    queued = spec(tmp_path, "queued", {"phase": "discovery", "approved_at": None, "history": []})
    rows = stats(missing, broken, listed, ok, queued)
    assert [r[0] for r in rows] == ["missing", "broken", "listed", "ok", "queued"]
    assert all("読めない" in r[1] for r in rows[:3])
    assert rows[3][1] == "実装役 1 回（dispatch の数）"
    assert rows[4][1:] == ["承認していない"]


def test_stats_does_not_write_state_json(tmp_path):
    d = spec(tmp_path, "ro", {"approved_at": T0, "done_at": T0 + 60})
    before = (d / "state.json").read_bytes()
    stats(d)
    assert (d / "state.json").read_bytes() == before
    assert sorted(p.name for p in d.iterdir()) == ["state.json"]


def test_stats_waiting_spec_ends_at_wait_at_and_blocked_from_wait_ends_at_wait_at(tmp_path):
    now = time.time()
    waiting = spec(tmp_path, "waiting", {"phase": "wait", "approved_at": now - 1200, "paused_sec": 0,
                                         "wait": {"at": now - 600, "reason": "x"}})
    from_wait = spec(tmp_path, "from_wait", {"phase": "blocked", "approved_at": T0, "paused_sec": 0,
                                             "wait": {"at": T0 + 600, "reason": "x"}, "blocked": {"at": T0 + 1200}})
    rows = stats(waiting, from_wait)
    assert rows[0][2] == "10.0 分"
    assert rows[1][2] == "10.0 分"


def test_stats_blocked_that_is_not_a_dict_prints_a_reason_and_other_rows_still_print(tmp_path):
    bad = spec(tmp_path, "badblocked", {"approved_at": T0, "blocked": "x"})
    bad_wait = spec(tmp_path, "badwait", {"approved_at": T0, "wait": 5, "blocked": {"at": T0 + 60}})
    ok = spec(tmp_path, "ok", {"approved_at": T0, "done_at": T0 + 60})
    rows = stats(bad, bad_wait, ok)
    assert [r[0] for r in rows] == ["badblocked", "badwait", "ok"]
    assert "読めない" in rows[0][1] and "読めない" in rows[1][1]
    assert rows[2][1] == "実装役 0 回（dispatch の数）"
