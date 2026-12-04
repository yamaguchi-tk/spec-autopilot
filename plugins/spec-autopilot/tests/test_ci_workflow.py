"""CI の workflow と CLAUDE.md のテストの行を、コードが読む値として確かめる。

- workflow の pip install は、入れる道具をどれも `==` で版を固定する
- workflow の pytest は `-n auto` で並列に回す
- CLAUDE.md のテストの行は、venv を作って有効にしてから pip install とテストを回す順で書き、その venv は git が無視する
- workflow は job を matrix の shard 1〜4 に分け、pytest の step に `<shard>/<本数>` を渡し、1 本が落ちてもほかを止めない
- CLAUDE.md のテストのコマンドも `-n auto` 付きで、道具は workflow の行を回すと書き、版の数字は書かない
"""
import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
WORKFLOW = (REPO / ".github" / "workflows" / "test.yml").read_text(encoding="utf-8")
CLAUDE_MD = (REPO / "CLAUDE.md").read_text(encoding="utf-8")


def _run_lines(text):
    return [m.group(1).strip() for m in re.finditer(r"^\s*run:\s*(.+)$", text, re.M)]


def test_workflow_pins_every_pip_installed_tool_with_double_equals():
    installs = [r for r in _run_lines(WORKFLOW) if "pip install" in r]
    assert len(installs) == 1
    tools = installs[0].split("pip install", 1)[1].split()
    assert {t.split("==")[0] for t in tools} == {"pytest", "pytest-xdist", "execnet"}
    assert all(re.fullmatch(r"[A-Za-z0-9_.-]+==\d+(\.\d+)*", t) for t in tools), tools


def test_workflow_runs_pytest_in_parallel_with_n_auto():
    runs = [r for r in _run_lines(WORKFLOW) if "pytest plugins/spec-autopilot/tests/" in r]
    assert len(runs) == 1
    assert re.search(r"(^|\s)-n auto(\s|$)", runs[0])


def test_claude_md_test_command_uses_n_auto_and_points_to_the_workflow_install_line():
    cmd = next(l for l in CLAUDE_MD.splitlines() if "python3 -m pytest" in l)
    assert re.search(r"(^|\s)-n auto(?![\w-])", cmd)
    assert "pip install" in cmd and ".github/workflows/test.yml" in cmd


def test_claude_md_has_no_tool_version_numbers():
    assert not re.search(r"==\s*\d|\b\d+\.\d+\.\d+\b", CLAUDE_MD)


def _venv_dir_and_steps():
    cmd = next(l for l in CLAUDE_MD.splitlines() if "python3 -m pytest" in l)
    venv = re.search(r"python3 -m venv (\S+?)`?(?=[\s`、。,]|$)", cmd)
    assert venv, "CLAUDE.md のテストの行に python3 -m venv の手順が無い"
    d = venv.group(1)
    activate = cmd.find(f"source {d}/bin/activate")
    return d, [venv.start(), activate, cmd.find("pip install"), cmd.find("python3 -m pytest")]


def test_claude_md_test_line_creates_and_activates_venv_before_pip_install_and_pytest():
    _, steps = _venv_dir_and_steps()
    assert all(i >= 0 for i in steps), steps
    assert steps == sorted(steps), steps


def test_claude_md_venv_dir_is_ignored_by_git():
    d, _ = _venv_dir_and_steps()
    r = subprocess.run(["git", "check-ignore", "-q", f"{d}/bin/python"], cwd=REPO)
    assert r.returncode == 0, f"{d}/ が .gitignore に無い"


def _matrix_shards():
    m = re.search(r"^\s*shard:\s*\[([^\]]*)\]", WORKFLOW, re.M)
    assert m, "strategy.matrix.shard が無い"
    return [int(x) for x in m.group(1).split(",")]


def test_workflow_matrix_lists_shards_1_to_4_without_gaps_and_does_not_fail_fast():
    assert _matrix_shards() == [1, 2, 3, 4]
    assert re.search(r"^\s*fail-fast:\s*false\s*$", WORKFLOW, re.M)


def test_workflow_passes_shard_env_with_denominator_equal_to_matrix_size_to_the_pytest_step():
    step = WORKFLOW.split("Run spec-autopilot plugin tests", 1)[1]
    env = re.search(r"^\s*SPEC_AUTOPILOT_TEST_SHARD:\s*(.+?)\s*$", step, re.M)
    assert env, "pytest の step に SPEC_AUTOPILOT_TEST_SHARD が無い"
    m = re.fullmatch(r"\$\{\{\s*matrix\.shard\s*\}\}/(\d+)", env.group(1))
    assert m, env.group(1)
    assert int(m.group(1)) == len(_matrix_shards())


README = (REPO / "plugins" / "spec-autopilot" / "README.md").read_text(encoding="utf-8")


def _readme_python_floor():
    m = re.search(r"^- Python (\d+\.\d+) 以上が要ります", README, re.M)
    assert m, "README の前提と制限に「Python <版> 以上が要ります」の行が無い"
    return m.group(1)


def _compile_job():
    """compileall を回す job（3.9 の compile の job）の本文を返す。"""
    jobs = WORKFLOW.split("\njobs:\n", 1)[1]
    blocks = re.split(r"^  (?=[A-Za-z0-9_-]+:\s*$)", jobs, flags=re.M)
    found = [b for b in blocks if "compileall" in b]
    assert len(found) == 1, "compileall を回す job が 1 本ではない"
    return found[0]


def test_workflow_compile_job_python_version_equals_readme_floor_and_runs_on_ubuntu_24_04():
    job = _compile_job()
    version = re.search(r'python-version:\s*"?([\d.]+)"?', job)
    assert version and version.group(1) == _readme_python_floor() == "3.9"
    assert re.search(r"^\s*runs-on:\s*ubuntu-24\.04\s*$", job, re.M)
    assert "pip install" not in job


def test_workflow_compile_job_passes_scripts_and_hooks_to_compileall():
    runs = [r for r in _run_lines(_compile_job()) if "compileall" in r]
    assert len(runs) == 1
    assert runs[0].startswith("python3 -m compileall")
    assert "plugins/spec-autopilot/scripts" in runs[0].split()
    assert "plugins/spec-autopilot/hooks" in runs[0].split()
