"""評価の後にコメントと空白だけを直した差分は、テスト・文書だけの差分と同じに許す。"""
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import stages  # noqa: E402

BASE = 'resource "x" "a" {\n  name = "a" # 名前\n}\n'


def commit(root, text, name="main.tf"):
    (root / name).write_text(text, encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"], cwd=root, check=True)
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def git(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    return tmp_path, commit(tmp_path, BASE)


@pytest.mark.parametrize("after", [
    '# 頭のコメント\nresource "x" "a" {\n  name = "a" # 名前\n}\n',
    'resource "x" "a" {\n\n  name    = "a" # 名前\n}\n',
    'resource "x" "a" {\n  // 足したコメント\n  name = "a" # 名前\n}\n',
    'resource "x" "a" {\n  name = "a"\n}\n',
])
def test_comment_or_whitespace_only_change_is_allowed(git, after):
    root, a = git
    assert stages.only_tests_and_docs(root, a, commit(root, after))


@pytest.mark.parametrize("after", [
    'resource "x" "a" {\n  name = "b" # 名前\n}\n',
    'resource "x" "a" {\n  name = "a" # 名前\n  # 下のコメント\n  tags = {}\n}\n',
])
def test_a_code_change_is_still_counted(git, after):
    root, a = git
    assert not stages.only_tests_and_docs(root, a, commit(root, after))
