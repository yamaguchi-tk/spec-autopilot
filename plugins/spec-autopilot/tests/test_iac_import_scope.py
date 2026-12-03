"""iac-import を選んだ spec は、範囲を「PR まで」にし、戻し方を removed ブロックの手順にする（revert で取り込んだ資源を消さないため）。"""
import pytest

from test_autopilot import GOOD_SPEC, repo  # noqa: F401（repo は fixture）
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



def test_iac_import_needs_iac_beside_it(repo):
    """iac-import は取り込みの差分だけを書くので、plan の手順と認証を決める iac と並べる。"""
    r = lint(repo, IMPORT.replace("- playbook: iac、iac-import\n", "- playbook: iac-import\n"))
    assert r.returncode == 1 and "iac-import" in r.stdout and "iac と並べ" in r.stdout
