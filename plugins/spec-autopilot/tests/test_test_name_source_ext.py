"""名前がテストの形でも、拡張子がテストのコード（と Terraform のテスト）でないファイルはテストと見なさない（PR #319 の評価役の low）。
設定・データは、評価役が見た後に変えると check・ready・merged と lint の大きさの数え方のどれでもコードに数える。"""
import subprocess

import pytest

from test_after_done import merged_after, spec_files
from test_autopilot import approved, existing_spec, make_done, repo, run, state  # noqa: F401（repo は fixture）
from test_overnight import GIT, full_spec, gh, git_head, night, wait_for_deploy  # noqa: F401（gh は fixture）
from test_test_dir_iac import change, plain  # noqa: F401（plain は fixture）

import stages  # noqa: E402（scripts の path は test_overnight が足す）

CONFIG_PATHS = ["docker-compose.test.yml", "config/database.test.yml", "envs/test_env.tfvars", "fixtures/x.spec.json"]
TEST_CODE_PATHS = ["tests/test_a.py", "a_test.go", "x.spec.ts", "a.test.tsx", "x_test.rb", "A.test.mjs", "a_test.rs", "test_a.php", "x.spec.cts",
                   "tests/main.tftest.hcl", "tests/main.tftest.json", "docs/a.md"]


@pytest.mark.parametrize("path", CONFIG_PATHS)
def test_a_config_or_data_file_named_like_a_test_is_code(plain, path):
    a, b = change(plain, [path])
    assert stages.only_tests_and_docs(plain, a, b) is False


@pytest.mark.parametrize("path", TEST_CODE_PATHS)
def test_a_test_code_extension_or_a_tftest_or_a_doc_is_not_code(plain, path):
    a, b = change(plain, [path])
    assert stages.only_tests_and_docs(plain, a, b) is True


@pytest.mark.parametrize("path", ["tests/test_a.sh", "FooTest.java", "x_spec.rb", "tests/test_a.dart"])
def test_a_shape_or_language_outside_the_list_is_code(plain, path):
    """一覧に無い拡張子・形は、漏れても評価役を回す（止める）側に倒れる。"""
    a, b = change(plain, [path])
    assert stages.only_tests_and_docs(plain, a, b) is False


@pytest.mark.parametrize("path,refused", [("docker-compose.test.yml", True), ("tests/test_a.py", False)])
def test_check_asks_for_a_re_review_after_a_test_named_config_changes(repo, path, refused):
    d = approved(repo)
    make_done(repo, d)
    change(repo, [path])
    r = run(repo, "check", str(d))
    assert ("最後のレビューの後に" in r.stdout) is refused


@pytest.mark.parametrize("path,refused", [("envs/test_env.tfvars", True), ("a.test.tsx", False)])
def test_ready_asks_for_a_re_review_after_a_test_named_config_changes(repo, gh, path, refused):
    d = full_spec(repo)
    make_done(repo, d)
    wait_for_deploy(d)
    _, head = change(repo, [path])
    gh.answers("pr view", [{"out": {"state": "OPEN", "headRefOid": head}}])
    r = night(repo, "ready", str(d), "--pr", "7")
    assert r.returncode == 1
    assert ("評価役を 1 本だけ回し直して" in r.stdout) is refused


def done_spec_with(repo, *extra):
    """core.js・ui.js と extra を評価役の commit までに変えて done にした spec（done を 2 時間前にずらす）。"""
    d = approved(repo)
    for name in ["core.js", "ui.js", *extra]:
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text("v1\n", encoding="utf-8")
    make_done(repo, d)
    assert run(repo, "done", str(d)).returncode == 0
    s = state(d)
    from test_after_done import put
    put(d, created_at=s["created_at"] - 7200, done_at=s["done_at"] - 7200)
    return d


def test_merged_refuses_a_test_named_config_the_spec_did_not_change(repo, gh):
    d = done_spec_with(repo)
    path = "config/database.test.yml"
    _, head = change(repo, [path])
    gh.answers("pr view", [merged_after(repo, d, head=head, files=[*spec_files(repo, d), path])])
    r = night(repo, "merged", str(d), "--pr", "7")
    assert r.returncode == 1 and path in r.stdout and "後に積んだ別の spec の PR でないかを確かめる" in r.stdout, r.stdout + r.stderr
    assert not state(d).get("merges")


@pytest.mark.parametrize("path,marked", [("docker-compose.test.yml", True), ("tests/test_a.py", False)])
def test_merged_marks_unreviewed_only_when_a_test_named_config_the_spec_changed_changes_again(repo, gh, path, marked):
    d = done_spec_with(repo, path)
    _, head = change(repo, [path])
    gh.answers("pr view", [merged_after(repo, d, head=head)])
    r = night(repo, "merged", str(d), "--pr", "7")
    assert r.returncode == 0, r.stdout + r.stderr
    assert (state(d)["merges"][0].get("unreviewed") is True) is marked


@pytest.mark.parametrize("name,counted", [("docker-compose.test.yml", "変える 2・"), ("test_a.py", "変える 1・")])
def test_lint_counts_a_test_named_config_but_not_a_test_code_file(repo, name, counted):
    d = existing_spec(repo, size="- 大きさ: M", impact=f"- 新規: {name}\n")
    r = run(repo, "lint", str(d))
    assert counted in r.stdout, r.stdout
