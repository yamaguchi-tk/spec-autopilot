"""小さい不具合の再現（Issue 98 の 1・82・103）。"""
import json
import os
import subprocess
import sys

from test_autopilot import PLUGIN

sys.path.insert(0, str(PLUGIN / "hooks"))
sys.path.insert(0, str(PLUGIN / "scripts"))
import overnight  # noqa: E402
import stop  # noqa: E402

CLI = PLUGIN / "scripts" / "autopilot.py"


def test_init_treats_a_directory_without_git_on_path_as_outside_git(tmp_path):
    """Issue 98 の 1: git が PATH に無く .git も無いなら、traceback で終わらず git の外として数える。"""
    env = {**os.environ, "PATH": str(tmp_path / "nothing")}
    r = subprocess.run([sys.executable, str(CLI), "init", "demo"], cwd=tmp_path, capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stderr
    assert "Traceback" not in r.stderr
    [d] = [p for p in (tmp_path / "docs" / "specs").iterdir() if p.is_dir()]  # .gitignore は数えない
    assert json.loads((d / "state.json").read_text(encoding="utf-8"))["existing"] is False


def test_init_counts_files_as_code_when_git_is_not_on_path(tmp_path):
    env = {**os.environ, "PATH": str(tmp_path / "nothing")}
    (tmp_path / "main.py").write_text("print(1)\n", encoding="utf-8")
    r = subprocess.run([sys.executable, str(CLI), "init", "demo"], cwd=tmp_path, capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stderr
    [d] = [p for p in (tmp_path / "docs" / "specs").iterdir() if p.is_dir()]  # .gitignore は数えない
    assert json.loads((d / "state.json").read_text(encoding="utf-8"))["existing"] is True


def test_init_stops_with_a_line_when_git_is_not_on_path_inside_a_git_repo(tmp_path):
    """.git があるのに git を呼べないなら、決められないので止める（traceback ではなく 1 行で）。"""
    (tmp_path / ".git").mkdir()
    env = {**os.environ, "PATH": str(tmp_path / "nothing")}
    r = subprocess.run([sys.executable, str(CLI), "init", "demo"], cwd=tmp_path, capture_output=True, text=True, env=env)
    assert r.returncode != 0
    assert "Traceback" not in r.stderr
    assert "git を呼べない" in r.stderr


def test_init_stops_with_git_stderr_when_ls_files_fails_inside_a_git_dir(tmp_path):
    """.git があり git も呼べるが ls-files が失敗するなら、git の誤りの文を添えて止める。"""
    (tmp_path / ".git").mkdir()  # 中身の無い .git で、git は repo として読めない
    env = {**os.environ, "GIT_CEILING_DIRECTORIES": str(tmp_path.parent), "LC_ALL": "C"}
    r = subprocess.run([sys.executable, str(CLI), "init", "demo"], cwd=tmp_path, capture_output=True, text=True, env=env)
    assert r.returncode != 0
    assert "Traceback" not in r.stderr
    assert "既存の repo かを決められない" in r.stderr
    assert "git を呼べない" not in r.stderr and "not a git repository" in r.stderr


def test_defined_reads_model_and_effort_only_from_the_frontmatter(tmp_path, monkeypatch):
    """Issue 82: 本文の行頭の model:・effort: で frontmatter の値を上書きしない。"""
    (tmp_path / "x.md").write_text("---\nname: x\nmodel: sonnet\neffort: high\n---\n\n本文\nmodel: other\neffort: low\n",
                                   encoding="utf-8")
    monkeypatch.setattr(overnight, "AGENTS", tmp_path)
    assert overnight.defined("x") == ("sonnet", "high")


def test_defined_returns_none_without_a_frontmatter(tmp_path, monkeypatch):
    (tmp_path / "x.md").write_text("本文\nmodel: other\n", encoding="utf-8")
    monkeypatch.setattr(overnight, "AGENTS", tmp_path)
    assert overnight.defined("x") == (None, None)


def test_stop_reason_points_waits_to_overnight_await():
    """Issue 103: 止める理由が、CI などの待ちは overnight.py await で待つと案内する。"""
    assert "overnight.py await" in stop.CONTINUE
