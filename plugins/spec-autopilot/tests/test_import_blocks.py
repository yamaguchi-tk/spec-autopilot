"""PR が import ブロックを足したかを、git の diff の出力の形に依らず、両側の中身で見分ける。"""
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import deploy  # noqa: E402

GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
BLOCK = 'import {\n  to = aws_s3_bucket.a\n  id = "a"\n}\n'


def commit(root):
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    subprocess.run([*GIT, "commit", "-qm", "x", "--allow-empty"], cwd=root, check=True)
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def root(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "main.tf").write_text('resource "aws_s3_bucket" "a" {}\n', encoding="utf-8")
    return tmp_path


def added(root, files):
    a = commit(root)
    for name, text in files.items():
        (root / name).write_text(text, encoding="utf-8")
    return deploy.adds_import_block(root, a, commit(root))


def test_an_added_block_is_found(root):
    assert added(root, {"main.tf": 'resource "aws_s3_bucket" "a" {}\n' + BLOCK}) is True


def test_a_change_without_import_is_not_counted(root):
    assert added(root, {"main.tf": 'resource "aws_s3_bucket" "b" {}\n'}) is False


@pytest.mark.parametrize("config", [["color.ui", "always"], ["diff.external", "false"]])
def test_git_config_does_not_hide_the_block(root, config):
    subprocess.run(["git", "config", *config], cwd=root, check=True)
    assert added(root, {"main.tf": BLOCK}) is True


def test_a_binary_attribute_does_not_hide_the_block(root):
    (root / ".gitattributes").write_text("*.tf -diff\n", encoding="utf-8")
    assert added(root, {"main.tf": BLOCK}) is True


def test_a_block_in_tf_json_is_found(root):
    assert added(root, {"main.tf.json": '{"import": [{"to": "aws_s3_bucket.a", "id": "a"}]}\n'}) is True


def test_rewriting_the_id_of_an_existing_block_is_counted(root):
    (root / "imports.tf").write_text(BLOCK, encoding="utf-8")
    assert added(root, {"imports.tf": BLOCK.replace('"a"', '"b"')}) is True


def test_moving_an_existing_block_is_not_counted(root):
    (root / "imports.tf").write_text(BLOCK, encoding="utf-8")
    commit(root)
    a = commit(root)
    (root / "imports.tf").unlink()
    (root / "other.tf").write_text(BLOCK, encoding="utf-8")
    assert deploy.adds_import_block(root, a, commit(root)) is False


def test_an_unreadable_range_is_unknown(root):
    commit(root)
    assert deploy.adds_import_block(root, "0" * 40, "HEAD") is None
