"""docs/specs/2026-12-12-run-report-tests の受入テスト（R1〜R3）。

`autopilot.py runs` に誤りを 1 か所入れた plugin の写しで test_runs_report.py を回し、
テストの失敗で落ちる（collect の失敗などの error ではない）ことを確かめる。
R4（変異を入れないと全部通る）は test_runs_report.py 自身が物差し。
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]


def mutate_and_run(tmp_path, old, new, selector):
    """plugin を tmp に写し、scripts/autopilot.py の old を new に 1 か所だけ置き換え、写しの test_runs_report.py を -k selector で回す。"""
    copy = tmp_path / "spec-autopilot"
    shutil.copytree(PLUGIN, copy, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    script = copy / "scripts" / "autopilot.py"
    text = script.read_text(encoding="utf-8")
    assert text.count(old) == 1, f"置き換える文字列が autopilot.py に 1 か所だけ無い: {old!r}（{text.count(old)} か所）"
    script.write_text(text.replace(old, new), encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if k not in ("SPEC_AUTOPILOT_TEST_SHARD", "PYTEST_ADDOPTS")}
    return subprocess.run(
        [sys.executable, "-m", "pytest", "tests/test_runs_report.py", "-q", "-p", "no:cacheprovider", "-k", selector],
        cwd=copy, env=env, capture_output=True, text=True, timeout=300,
    )


def assert_killed_by_a_test_failure(r):
    """rc が 1 で、最後の要約の行に failed があり error が無い。"""
    output = r.stdout + r.stderr
    summary = [x for x in output.splitlines() if x.strip()][-1]
    assert r.returncode == 1, f"rc={r.returncode}\n{output}"
    assert re.search(r"\bfailed\b", summary), f"要約に failed が無い: {summary!r}\n{output}"
    assert not re.search(r"\berrors?\b", summary), f"要約に error がある: {summary!r}\n{output}"


def test_r1_mutant_with_block_count_always_0_is_killed_by_r4_tests(tmp_path):
    r = mutate_and_run(tmp_path, 'f"block {len(reasons)}"', '"block 0"', "r4")
    assert_killed_by_a_test_failure(r)


def test_r2_mutant_with_mean_instead_of_median_is_killed_by_r5_tests(tmp_path):
    r = mutate_and_run(tmp_path, "statistics.median(judged)", "statistics.mean(judged)", "r5")
    assert_killed_by_a_test_failure(r)


def test_r3_mutant_sorting_specs_by_name_is_killed_by_r4_tests(tmp_path):
    r = mutate_and_run(tmp_path, "key=lambda x: (x[0], x[3])", "key=lambda x: x[3]", "r4")
    assert_killed_by_a_test_failure(r)
