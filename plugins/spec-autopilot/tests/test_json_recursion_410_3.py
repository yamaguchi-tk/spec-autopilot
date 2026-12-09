"""#410 の 3 本目: 深い入れ子の JSON（RecursionError）を、deploy._awaits・deploy.await_record・stop.scan が壊れた JSON と同じ扱いにする。
1 本目（test_json_recursion_410.py）の stages.loads で読む。入口の確かめは、深い入れ子と壊れた入力を同じ入口に通して出力を比べる。"""
import json
import sys
import time

import pytest

from test_autopilot import PLUGIN, alive, approved, launched, load_stop, repo, run, state, stop_hook, timer, transcript  # noqa: F401（repo は fixture）
from test_batch_wait_readers import hook_reason, watch_reason
from test_overnight import full_spec

sys.path.insert(0, str(PLUGIN / "scripts"))
import deploy  # noqa: E402

DEEP = "[" * 200000
BROKEN_ROW = '{"kind": "deploy", "sha": "m1", "res'  # 書き込みの途中で切れた行
OK_ROW = json.dumps({"kind": "ci", "pr": 7, "sha": "h", "result": "success", "started_at": 1.0, "at": time.time()})


def write_awaits(d, rows):
    (d / "awaits.jsonl").write_text("".join(r + "\n" for r in rows), encoding="utf-8")


def outcome(r):
    return r.returncode, r.stdout, r.stderr


# --- R1: awaits.jsonl の行 ---

def test_awaits_stops_with_the_file_and_line_for_a_deeply_nested_row_as_for_a_broken_one(tmp_path):
    for bad in (DEEP, BROKEN_ROW):
        write_awaits(tmp_path, [OK_ROW, bad])
        with pytest.raises(deploy.UnreadableAwaits, match=r"awaits\.jsonl:2 ") as e:
            deploy._awaits(tmp_path)
        assert (e.value.name, e.value.line) == ("awaits.jsonl", 2), bad[:10]
        assert [r["kind"] for r in deploy._awaits(tmp_path, strict=False)] == ["ci"], bad[:10]


def test_deploy_floor_adds_the_mtime_of_awaits_for_a_deeply_nested_row_as_for_a_broken_one(tmp_path):
    deploy_row = json.dumps({"kind": "deploy", "at": 5.0})
    got = []
    for bad in (DEEP, BROKEN_ROW):
        write_awaits(tmp_path, [deploy_row, bad])
        floor = deploy.deploy_floor(tmp_path, {"approved_at": 1.0})
        assert floor[0] == 5.0 and floor[1] == pytest.approx((tmp_path / "awaits.jsonl").stat().st_mtime), bad[:10]
        got.append(len(floor))
    assert got == [2, 2]


def test_stop_hook_and_watch_say_the_same_for_a_deeply_nested_await_row_as_for_a_broken_one(repo):
    d = full_spec(repo)
    got = []
    for bad in (BROKEN_ROW, DEEP):
        write_awaits(d, [OK_ROW, bad])
        got.append((hook_reason(repo), watch_reason(repo)))
    assert got[0] == got[1]
    assert "awaits.jsonl:2" in got[1][0] and "autopilot.py block" in got[1][0], got[1][0]
    assert "RecursionError" not in got[1][0] + got[1][1]


@pytest.mark.parametrize("command", ["status", "check"])
def test_status_and_check_say_the_same_for_a_deeply_nested_await_row_as_for_a_broken_one(repo, command):
    d = full_spec(repo)
    got = []
    for bad in (BROKEN_ROW, DEEP):
        write_awaits(d, [OK_ROW, bad])
        got.append(outcome(run(repo, command, str(d))))
    assert got[0] == got[1]
    assert "RecursionError" not in got[1][1] + got[1][2]


# --- R2: await.json ---

def test_await_record_returns_none_for_a_deeply_nested_record_as_for_a_broken_one(tmp_path):
    for body in (DEEP, "{"):
        (tmp_path / "await.json").write_text(body, encoding="utf-8")
        assert deploy.await_record(tmp_path) is None, body[:10]


def test_status_says_the_same_for_a_deeply_nested_await_record_as_for_a_broken_one(repo):
    d = full_spec(repo)
    got = []
    for body in ("{", DEEP):
        (d / "await.json").write_text(body, encoding="utf-8")
        got.append(outcome(run(repo, "status", str(d))))
    assert got[0] == got[1]
    assert got[1][0] == 0 and "RecursionError" not in got[1][2], got[1]


# --- R3: transcript ---

def test_scan_skips_a_deeply_nested_row_and_reads_the_rows_after_it_as_for_a_broken_one(tmp_path):
    stop = load_stop()
    got = []
    for i, bad in enumerate(("{", DEEP)):
        path = transcript(tmp_path, launched("a1", ago=300), *timer(ago=0), session=f"s{i}")
        rows = path.read_text(encoding="utf-8").splitlines()
        path.write_text("\n".join([bad, *rows]) + "\n", encoding="utf-8")  # 生きている agent と timer の行より前
        got.append(stop.scan(str(path)))
    assert got[0] == got[1]
    assert set(got[1][0]) == {"a1"} and len(got[1][1]) == 1, got[1]


def test_wait_state_releases_for_a_deeply_nested_row_before_the_agent_and_timer_rows_as_for_a_broken_one(tmp_path):
    stop = load_stop()
    got = []
    for i, bad in enumerate(("{", DEEP)):
        path = transcript(tmp_path, launched("a1", ago=300), *timer(ago=0), session=f"s{i}")
        alive(path, "a1")
        rows = path.read_text(encoding="utf-8").splitlines()
        path.write_text("\n".join([bad, *rows]) + "\n", encoding="utf-8")
        got.append(stop.wait_state({"transcript_path": str(path)}))
    assert got == ["release", "release"]


def test_stop_hook_releases_for_a_deeply_nested_transcript_row_as_for_a_broken_one(repo, tmp_path):
    approved(repo)
    got = []
    for i, bad in enumerate(("{", DEEP)):
        path = transcript(tmp_path, launched("a1", ago=300), *timer(ago=0), session=f"s{i}")
        alive(path, "a1")
        rows = path.read_text(encoding="utf-8").splitlines()
        path.write_text("\n".join([bad, *rows]) + "\n", encoding="utf-8")
        got.append(outcome(stop_hook(repo, {"transcript_path": str(path)})))
    assert got[0] == got[1]
    assert got[1][0] == 0 and '"block"' not in got[1][1] and "RecursionError" not in got[1][2], got[1]


# --- R4: 壊れた JSON・object・object でない JSON の値と例外は今のまま ---

@pytest.mark.parametrize("bad", [BROKEN_ROW, "[1, 2]", '{"kind": "deploy"}'], ids=["cut", "not-an-object", "no-at"])
def test_awaits_keeps_raising_for_a_broken_or_non_record_row_and_returns_a_good_row(tmp_path, bad):
    write_awaits(tmp_path, [OK_ROW, bad])
    with pytest.raises(deploy.UnreadableAwaits, match=r"awaits\.jsonl:2 "):
        deploy._awaits(tmp_path)
    assert [r["kind"] for r in deploy._awaits(tmp_path, strict=False)] == ["ci"]
    write_awaits(tmp_path, [OK_ROW])
    assert [r["kind"] for r in deploy._awaits(tmp_path)] == ["ci"]


@pytest.mark.parametrize("body", ["{", "[1]", '"x"', "{}", '{"pid": true, "started_at": 1, "deadline": 9}'])
def test_await_record_keeps_returning_none_for_a_broken_or_non_record_json(tmp_path, body):
    (tmp_path / "await.json").write_text(body, encoding="utf-8")
    assert deploy.await_record(tmp_path) is None
    rec = {"pid": 5, "started_at": 1, "deadline": 9}
    (tmp_path / "await.json").write_text(json.dumps(rec), encoding="utf-8")
    assert deploy.await_record(tmp_path) == rec


def test_scan_keeps_skipping_a_broken_or_non_object_row_and_reading_the_rest(tmp_path):
    stop = load_stop()
    path = transcript(tmp_path, launched("a1", ago=300), *timer(ago=0))
    rows = path.read_text(encoding="utf-8").splitlines()
    path.write_text("\n".join(["{", "[1]", '"x"', *rows]) + "\n", encoding="utf-8")
    agents, timers, _, _ = stop.scan(str(path))
    assert set(agents) == {"a1"} and len(timers) == 1
