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
    'resource "x" "a" {\n\n  name = "a" # 名前  \n}\n',
    'resource "x" "a" {\n  // 足したコメント\n  name = "a" # 名前\n}\n',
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


@pytest.mark.parametrize("name,before,after", [
    ("a.py", "x = n // 60\n", "x = n // 6\n"),
    ("a.py", "if a:\n    f()\n    g()\n", "if a:\n    f()\ng()\n"),
    ("a.py", 'x = "a b"\n', 'x = "ab"\n'),
    ("a.py", 'x = "a #b"\n', 'x = "a #c"\n'),
    ("a.c", "#define X 1\n", "#define X 2\n"),
    ("a.md", "## 自走の範囲\n", "## 範囲\n"),
    ("a.tf", "x = 1\n", "x = 1 # c\n"),
])
def test_changes_that_only_look_like_comments_are_counted(git, name, before, after):
    root, _ = git
    a = commit(root, before, name)
    assert not stages.only_tests_and_docs(root, a, commit(root, after, name))


def test_a_mode_change_is_counted(git):
    root, _ = git
    a = commit(root, "x = 1\n", "a.tf")
    (root / "a.tf").chmod(0o755)
    assert not stages.only_tests_and_docs(root, a, commit(root, "x = 1\n", "a.tf"))


def test_a_file_that_is_not_utf8_is_counted(git):
    root, _ = git
    (root / "b.tf").write_bytes(b"\xff\xfe# x\n")
    a = commit(root, "x = 1\n", "a.py")
    (root / "b.tf").write_bytes(b"\xff\xfe# y\n")
    assert not stages.only_tests_and_docs(root, a, commit(root, "x = 1\n", "a.py"))


@pytest.mark.parametrize("name,before,after", [
    ("a.tf", 'u = <<-EOF\n  #!/bin/bash\n  echo a\nEOF\n', 'u = <<-EOF\n  #!/bin/sh\n  echo a\nEOF\n'),
    ("a.tf", 'x = "a  b"\n', 'x = "a b"\n'),
    ("a.py", "# a\nx = 1\n", "# b\nx = 1\n"),
])
def test_heredocs_inner_spaces_and_other_languages_are_counted(git, name, before, after):
    root, _ = git
    a = commit(root, before, name)
    assert not stages.only_tests_and_docs(root, a, commit(root, after, name))


@pytest.mark.parametrize("name,before,after", [
    ("a.tf", "/*\nold\n*/\nx = 1\n", "/*\nold\n# */ resource \"x\" \"y\" {} /*\n*/\nx = 1\n"),
    ("a.tf", "x = 1\n", "# tflint-ignore: aws_x\nx = 1\n"),
    ("a.tf", "x = 1\n", "#trivy:ignore:AVD-AWS-0001\nx = 1\n"),
    ("a.hcl", "x = 1\n", "#checkov:skip=CKV_1\nx = 1\n"),
])
def test_block_comments_and_directive_comments_are_counted(git, name, before, after):
    root, _ = git
    a = commit(root, before, name)
    assert not stages.only_tests_and_docs(root, a, commit(root, after, name))


def test_moving_code_into_tests_is_counted(git):
    root, a = git
    (root / "tests").mkdir()
    subprocess.run(["git", "mv", "main.tf", "tests/main.tf"], cwd=root, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "mv"], cwd=root, check=True)
    b = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
    assert not stages.only_tests_and_docs(root, a, b)


def test_an_hcl_comment_only_change_is_allowed(git):
    root, _ = git
    a = commit(root, "x = 1\n", "a.hcl")
    assert stages.only_tests_and_docs(root, a, commit(root, "# 説明\nx = 1\n", "a.hcl"))
