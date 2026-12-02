"""iac-import を選んだ spec は、範囲を「PR まで」にする（revert で取り込んだ資源を消さないため）。"""
import pytest

from test_autopilot import GOOD_SPEC, repo  # noqa: F401（repo は fixture）
from test_stages import lint

IMPORT = GOOD_SPEC.replace("- playbook: feature\n", "- playbook: iac、iac-import\n")


@pytest.mark.parametrize("scope", ["マージまで", "マージ・デプロイ・QA まで"])
def test_iac_import_refuses_a_scope_that_merges(repo, scope):
    r = lint(repo, IMPORT.replace("- 範囲: PR まで", f"- 範囲: {scope}"))
    assert r.returncode == 1 and "iac-import" in r.stdout


def test_iac_import_accepts_the_pr_scope(repo):
    r = lint(repo, IMPORT)
    assert "iac-import" not in r.stdout
