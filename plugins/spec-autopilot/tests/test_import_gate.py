"""playbook に iac-import が無い spec の差分に、IaC の import ブロックがあれば check が止める（評価役の読み落としの後ろの守り）。"""
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import deploy  # noqa: E402
from test_autopilot import approved, make_done, repo, run  # noqa: E402,F401
from test_overnight import GIT  # noqa: E402


def two_commits(tmp_path, name, body):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "a.txt").write_text("a\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    subprocess.run([*GIT, "commit", "-qm", "a"], cwd=tmp_path, check=True)
    start = subprocess.run(["git", "rev-parse", "HEAD"], cwd=tmp_path, capture_output=True, text=True).stdout.strip()
    (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / name).write_text(body, encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    subprocess.run([*GIT, "commit", "-qm", "b"], cwd=tmp_path, check=True)
    return start


@pytest.mark.parametrize("name,body", [
    ("infra/main.tf", 'import {\n  to = aws_s3_bucket.a\n  id = "a"\n}\n'),
    ("envs/test/imports.tf", '  import{\n to = x.y\n id = "z"\n}\n'),
    ("infra/main.tf.json", '{\n  "import": [{"to": "x.y", "id": "z"}]\n}\n'),
    ("infra/main.tofu", 'import {\n to = x.y\n id = "z"\n}\n'),
])
def test_an_added_import_block_is_found(tmp_path, name, body):
    start = two_commits(tmp_path, name, body)
    assert deploy.added_import_blocks(tmp_path, start, "HEAD") == [name]


@pytest.mark.parametrize("name,body", [
    ("infra/main.tf", 'resource "x" "y" {}\n# import { はコメント\n'),
    ("app/import.py", "import {\n"),
    ("infra/main.tf", 'resource "x" "y" {\n  imports = {}\n}\n'),
])
def test_other_lines_are_not_import_blocks(tmp_path, name, body):
    start = two_commits(tmp_path, name, body)
    assert deploy.added_import_blocks(tmp_path, start, "HEAD") == []


def test_check_refuses_an_import_block_without_iac_import(repo):
    d = approved(repo)
    (repo / "infra").mkdir()
    (repo / "infra" / "main.tf").write_text('import {\n  to = aws_s3_bucket.a\n  id = "a"\n}\n', encoding="utf-8")
    make_done(repo, d)
    r = run(repo, "check", str(d))
    assert r.returncode != 0 and "infra/main.tf" in r.stdout and "iac-import" in r.stdout
