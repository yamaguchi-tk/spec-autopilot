"""iac-import を選んだ spec は、範囲を「PR まで」にし、戻し方を removed ブロックの手順にする（revert で取り込んだ資源を消さないため）。"""
import pytest

from test_autopilot import GOOD_SPEC, repo  # noqa: F401（repo は fixture）
from test_overnight import gh  # noqa: F401（gh は fixture）
from test_stages import lint

STEPS = "- ロールバック: 手順: removed ブロックで state から外す PR をマージする\n"
IMPORT = GOOD_SPEC.replace("- playbook: feature\n", "- playbook: iac、iac-import\n").replace("- ロールバック:\n", STEPS)


@pytest.mark.parametrize("scope", ["マージまで", "マージ・デプロイ・QA まで"])
def test_iac_import_refuses_a_scope_that_merges(repo, scope):
    r = lint(repo, IMPORT.replace("- 範囲: PR まで", f"- 範囲: {scope}"))
    assert r.returncode == 1 and "iac-import" in r.stdout


def test_iac_import_accepts_the_pr_scope_with_the_removed_steps(repo):
    r = lint(repo, IMPORT)
    assert r.returncode == 0, r.stdout + r.stderr


@pytest.mark.parametrize("row", ["- ロールバック:\n", "- ロールバック: revert の PR をマージし、デプロイの完了を確かめる\n"])
def test_iac_import_refuses_a_rollback_that_is_not_the_removed_steps(repo, row):
    r = lint(repo, IMPORT.replace(STEPS, row))
    assert r.returncode == 1 and "iac-import" in r.stdout and "手順:" in r.stdout


def test_ready_refuses_a_pr_that_adds_an_import_block(repo, gh):
    """playbook に iac-import を書かずに取り込む spec でも、マージする範囲なら import ブロックで止める。"""
    import subprocess
    from test_autopilot import make_done
    from test_overnight import GIT, checks, ci_await, full_spec, git_head, night, wait_for_deploy
    d = full_spec(repo)
    (repo / "main.tf").write_text('import {\n  to = aws_s3_bucket.a\n  id = "a"\n}\n', encoding="utf-8")
    subprocess.run(["git", "add", "main.tf"], cwd=repo, check=True)
    subprocess.run([*GIT, "commit", "-qm", "import"], cwd=repo, check=True)
    make_done(repo, d)
    wait_for_deploy(d)
    gh.answers("pr view", [{"out": {"state": "OPEN", "headRefOid": git_head(repo)}}])
    gh.answers("pr checks", [checks("pass")])
    assert ci_await(repo, d).returncode == 0
    r = night(repo, "ready", str(d), "--pr", "7")
    assert r.returncode == 1 and "import" in r.stdout and "PR まで" in r.stdout


def test_ready_does_not_count_an_import_block_that_came_from_the_base(repo, gh):
    """既定のブランチで人がマージした取り込みは、この PR が足したものではない（PR の base との分岐点から数える）。"""
    import subprocess
    from test_autopilot import make_done
    from test_overnight import GIT, checks, ci_await, full_spec, git_head, night, wait_for_deploy
    d = full_spec(repo)
    (repo / "main.tf").write_text('import {\n  to = aws_s3_bucket.a\n  id = "a"\n}\n', encoding="utf-8")
    subprocess.run(["git", "add", "main.tf"], cwd=repo, check=True)
    subprocess.run([*GIT, "commit", "-qm", "merged import on main"], cwd=repo, check=True)
    base = git_head(repo)
    make_done(repo, d)
    wait_for_deploy(d)
    gh.answers("pr view", [{"out": {"state": "OPEN", "headRefOid": git_head(repo), "baseRefOid": base}}])
    gh.answers("pr checks", [checks("pass")])
    assert ci_await(repo, d).returncode == 0
    r = night(repo, "ready", str(d), "--pr", "7")
    assert r.returncode == 0, r.stdout + r.stderr
