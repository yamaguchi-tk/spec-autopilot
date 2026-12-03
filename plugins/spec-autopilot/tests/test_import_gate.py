"""playbook に iac-import が無い spec の差分に、IaC の import ブロックがあれば check が止める（評価役の読み落としの後ろの守り）。"""
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import iac_import as deploy  # noqa: E402（取り込みの検査は iac_import にある）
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
    ("infra/main.tf", '/* c */ import {\n to = x.y\n id = "z"\n}\n'),
    ("infra/main.tf", 'import # c\n{\n to = x.y\n id = "z"\n}\n'),
    ("infra/main.tf.json", '{"import": [], "import": [{"to": "x.y", "id": "z"}]}'),
    ("ci/import.sh", "terraform -chdir=infra import aws_s3_bucket.a a\n"),
    (".github/workflows/x.yml", "jobs:\n  a:\n    steps:\n      - run: tofu import x.y z\n"),
    ("Makefile", "imp:\n\tterraform import x.y z\n"),
])
def test_an_added_import_block_is_found(tmp_path, name, body):
    start = two_commits(tmp_path, name, body)
    assert deploy.added_import_blocks(tmp_path, start, "HEAD") == [name]


@pytest.mark.parametrize("name,body", [
    ("infra/main.tf", 'resource "x" "y" {}\n# import { はコメント\n'),
    ("app/import.py", "import {\n"),
    ("infra/main.tf", 'resource "x" "y" {\n  imports = {}\n}\n'),
    ("infra/appsync.tf", 'resource "aws_appsync_resolver" "a" {\n  code = <<EOF\nimport { util } from "@aws-appsync/utils";\nEOF\n}\n'),
    ("infra/main.tf", '/*\nimport {\n  to = x.y\n}\n*/\n'),
    ("infra/main.tf", 'locals {\n  s = "import { x }"\n}\n'),
    ("ci/deploy.sh", "echo terraform plan\n"),
    ("docs/howto.md", "terraform import x.y z\n"),
])
def test_other_lines_are_not_import_blocks(tmp_path, name, body):
    start = two_commits(tmp_path, name, body)
    assert deploy.added_import_blocks(tmp_path, start, "HEAD") == []


def commit_file(root, name, body):
    (root / name).parent.mkdir(parents=True, exist_ok=True)
    (root / name).write_text(body, encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    subprocess.run([*GIT, "commit", "-qm", name], cwd=root, check=True)
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()


@pytest.mark.parametrize("config", [("diff.noprefix", "true"), ("color.diff", "always"), ("color.ui", "always")])
def test_git_settings_do_not_hide_an_import_block(tmp_path, config):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "config", *config], cwd=tmp_path, check=True)
    start = commit_file(tmp_path, "a.txt", "a\n")
    commit_file(tmp_path, "infra/main.tf", 'import {\n  to = x.y\n  id = "z"\n}\n')
    assert deploy.added_import_blocks(tmp_path, start, "HEAD") == ["infra/main.tf"]


def test_a_binary_attribute_does_not_hide_an_import_block(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    start = commit_file(tmp_path, ".gitattributes", "*.tf.json -diff\n")
    commit_file(tmp_path, "gen/main.tf.json", '{"import": [{"to": "x.y", "id": "z"}]}')
    assert deploy.added_import_blocks(tmp_path, start, "HEAD") == ["gen/main.tf.json"]


def test_changing_the_target_of_an_existing_import_block_is_found(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    start = commit_file(tmp_path, "main.tf", 'import {\n  to = x.y\n  id = "old"\n}\n')
    commit_file(tmp_path, "main.tf", 'import {\n  to = x.y\n  id = "new"\n}\n')
    assert deploy.added_import_blocks(tmp_path, start, "HEAD") == ["main.tf"]


def test_a_block_already_in_the_integration_branch_is_not_counted(tmp_path):
    """着手の後に統合先が足した import ブロック（先にマージした取り込みの spec の分）は数えない。"""
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=tmp_path, check=True)
    start = commit_file(tmp_path, "a.txt", "a\n")
    subprocess.run(["git", "checkout", "-qb", "work"], cwd=tmp_path, check=True)
    commit_file(tmp_path, "b.txt", "b\n")
    subprocess.run(["git", "checkout", "-q", "main"], cwd=tmp_path, check=True)
    commit_file(tmp_path, "main.tf", 'import {\n  to = x.y\n  id = "z"\n}\n')
    subprocess.run(["git", "update-ref", "refs/remotes/origin/main", "main"], cwd=tmp_path, check=True)
    subprocess.run(["git", "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main"], cwd=tmp_path, check=True)
    subprocess.run(["git", "checkout", "-q", "work"], cwd=tmp_path, check=True)
    subprocess.run([*GIT, "merge", "-q", "--no-edit", "main"], cwd=tmp_path, check=True)
    assert deploy.added_import_blocks(tmp_path, start, "HEAD") == []


def test_a_broken_tf_json_is_refused(tmp_path):
    start = two_commits(tmp_path, "main.tf.json", "{")
    with pytest.raises(RuntimeError):
        deploy.added_import_blocks(tmp_path, start, "HEAD")


def test_a_symlinked_tf_file_is_refused(tmp_path):
    """symlink の .tf は中身を読めないので、判定できないとして止める。"""
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    start = commit_file(tmp_path, "real/x.txt", 'import {\n to = x.y\n}\n')
    (tmp_path / "main.tf").symlink_to("real/x.txt")
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    subprocess.run([*GIT, "commit", "-qm", "link"], cwd=tmp_path, check=True)
    with pytest.raises(RuntimeError, match="symlink"):
        deploy.added_import_blocks(tmp_path, start, "HEAD")


def test_check_refuses_an_import_block_without_iac_import(repo):
    d = approved(repo)
    (repo / "infra").mkdir()
    (repo / "infra" / "main.tf").write_text('import {\n  to = aws_s3_bucket.a\n  id = "a"\n}\n', encoding="utf-8")
    make_done(repo, d)
    r = run(repo, "check", str(d))
    assert r.returncode != 0 and "infra/main.tf" in r.stdout and "iac-import" in r.stdout


def test_moving_a_file_with_an_import_block_is_not_a_new_import(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    start = commit_file(tmp_path, "old/main.tf", 'import {\n  to = x.y\n  id = "z"\n}\n')
    subprocess.run(["git", "mv", "old", "new"], cwd=tmp_path, check=True)
    subprocess.run([*GIT, "commit", "-qm", "mv"], cwd=tmp_path, check=True)
    assert deploy.added_import_blocks(tmp_path, start, "HEAD") == []


def test_check_stops_when_the_import_check_cannot_read_the_diff(repo):
    d = approved(repo)
    (repo / "infra").mkdir()
    (repo / "infra" / "main.tf.json").write_text("{", encoding="utf-8")
    make_done(repo, d)
    r = run(repo, "check", str(d))
    assert r.returncode != 0 and "取り込みの検査で差分を読めない" in r.stdout


def test_check_does_not_ask_an_iac_import_spec_to_agree_again(repo):
    import json as _json
    d = approved(repo)
    spec = d / "spec.md"
    spec.write_text(spec.read_text(encoding="utf-8").replace("- playbook: feature", "- playbook: iac、iac-import"), encoding="utf-8")
    s = _json.loads((d / "state.json").read_text(encoding="utf-8"))
    import autopilot
    s["spec_sha256"] = autopilot.sha(d)
    (d / "state.json").write_text(_json.dumps(s), encoding="utf-8")
    (repo / "infra").mkdir()
    (repo / "infra" / "main.tf").write_text('import {\n  to = aws_s3_bucket.a\n  id = "a"\n}\n', encoding="utf-8")
    make_done(repo, d)
    r = run(repo, "check", str(d))
    assert "iac-import で合意し直す" not in r.stdout


def test_the_error_says_how_to_set_origin_head_when_it_is_missing(repo):
    d = approved(repo)
    (repo / "infra").mkdir()
    (repo / "infra" / "main.tf").write_text('import {\n  to = aws_s3_bucket.a\n  id = "a"\n}\n', encoding="utf-8")
    make_done(repo, d)
    r = run(repo, "check", str(d))
    assert "git remote set-head origin --auto" in r.stdout
