"""SPEC_AUTOPILOT_TEST_SHARD による収集の振り分けを、pytest を subprocess で起こして確かめる (R1〜R3)。"""
import os
import subprocess
import sys
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
ENV = "SPEC_AUTOPILOT_TEST_SHARD"


def _pytest(target, shard=None, mode="--collect-only", workers="0"):
    env = {k: v for k, v in os.environ.items() if k != ENV}
    if shard is not None:
        env[ENV] = shard
    return subprocess.run(
        [sys.executable, "-m", "pytest", str(target), mode, "-q", "-p", "no:cacheprovider", "-n", workers],
        capture_output=True, text=True, env=env, cwd=TESTS,
    )


def _ids(proc):
    return [l for l in proc.stdout.splitlines() if "::" in l]


def test_shard_2_of_3_keeps_only_every_third_test_starting_at_index_1():
    target = TESTS / "test_ci_workflow.py"
    everything = _ids(_pytest(target))
    assert len(everything) >= 4
    part = _ids(_pytest(target, "2/3"))
    assert part == everything[1::3]


def test_no_shard_env_or_empty_env_collects_every_test():
    target = TESTS / "test_ci_workflow.py"
    everything = _ids(_pytest(target))
    assert everything and _ids(_pytest(target, "")) == everything


@pytest.mark.parametrize("value", ["abc", "0/4", "5/4", "1/0", "1/x"])
def test_malformed_shard_value_stops_with_usage_error_and_runs_no_test(value):
    # CI と同じく xdist（-n 2）で、テストを実際に回す形で起こす
    proc = _pytest(TESTS / "test_ci_workflow.py", value, mode="--durations=0", workers="2")
    out = proc.stdout + proc.stderr
    assert proc.returncode == 4
    assert value in out and "<i>/<n>" in out
    assert "passed" not in out and "INTERNALERROR" not in out


def test_four_shards_together_collect_every_test_exactly_once():
    everything = _ids(_pytest(TESTS))
    assert len(everything) > 100
    parts = [_ids(_pytest(TESTS, f"{i}/4")) for i in range(1, 5)]
    merged = [t for p in parts for t in p]
    assert len(merged) == len(set(merged))
    assert set(merged) == set(everything) and len(merged) == len(everything)
