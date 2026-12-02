"""取り込みの spec のロールバック: `手順:` の行（範囲が PR まで）と、目的の spec の子がロールバックの行だけ親と違ってよいこと。"""
import sys
import time

import pytest

from test_autopilot import GOOD_SPEC, PLUGIN, repo, run, state  # noqa: F401
from test_advisor_approval import both_ran, out
from test_goal_child import child_spec, parent_goal, queue_by_advisor

sys.path.insert(0, str(PLUGIN / "scripts"))
import deploy  # noqa: E402

REMOVED = "- ロールバック: 手順: removed ブロックで state から外す PR をマージする"


def test_procedure_rollback_is_accepted_when_the_scope_is_pr():
    text = GOOD_SPEC.replace("- ロールバック:", REMOVED)
    assert not [e for e in deploy.scope_lint(text)[0] if "ロールバック" in e]


@pytest.mark.parametrize("scope", ["マージまで", "マージ・デプロイ・QA まで"])
def test_procedure_rollback_is_refused_when_the_agent_merges(scope):
    text = GOOD_SPEC.replace("- ロールバック:", REMOVED).replace("- 範囲: PR まで", f"- 範囲: {scope}")
    assert [e for e in deploy.scope_lint(text)[0] if "ロールバック" in e]


def test_child_may_differ_from_the_parent_only_in_the_rollback_row(repo):
    parent = parent_goal(repo)
    d = child_spec(repo, parent)
    p = d / "spec.md"
    p.write_text(p.read_text(encoding="utf-8").replace("- ロールバック:", REMOVED), encoding="utf-8")
    time.sleep(0.02)  # 相談役の記録の時刻はミリ秒に切り捨てるので、spec.md の mtime より前にならないよう離す
    both_ran(asked=d)
    r = queue_by_advisor(repo, d)
    assert r.returncode == 0, out(r)
    assert state(d)["phase"] == "queued"


@pytest.mark.parametrize("row", ["- ロールバック: コマンド: echo x", "- ロールバック: revert の PR をマージし、デプロイの完了を確かめる"])
def test_child_whose_rollback_row_is_not_a_procedure_must_match_the_parent(repo, row):
    parent = parent_goal(repo)
    d = child_spec(repo, parent)
    p = d / "spec.md"
    p.write_text(p.read_text(encoding="utf-8").replace("- ロールバック:", row), encoding="utf-8")
    time.sleep(0.02)
    both_ran(asked=d)
    r = queue_by_advisor(repo, d)
    assert r.returncode == 1 and "親の承認のときと違う" in r.stdout, out(r)


def test_child_with_a_procedure_rollback_and_another_changed_row_is_refused(repo):
    parent = parent_goal(repo)
    d = child_spec(repo, parent, scope_line="- 通知: デスクトップ")
    p = d / "spec.md"
    p.write_text(p.read_text(encoding="utf-8").replace("- ロールバック:", REMOVED), encoding="utf-8")
    time.sleep(0.02)
    both_ran(asked=d)
    r = queue_by_advisor(repo, d)
    assert r.returncode == 1 and "親の承認のときと違う" in r.stdout, out(r)


def test_child_is_compared_with_the_parent_rollback_row_as_approved(repo):
    """親の承認の後に親のロールバックの行を書き換えても、子は承認のときの親の節と照らす（今の親の行で通さない）。"""
    parent = parent_goal(repo)
    pp = parent / "spec.md"
    pp.write_text(pp.read_text(encoding="utf-8").replace("- ロールバック:", "- ロールバック: コマンド: echo x"), encoding="utf-8")
    d = child_spec(repo, parent)
    p = d / "spec.md"
    p.write_text(p.read_text(encoding="utf-8").replace("- ロールバック:", REMOVED), encoding="utf-8")
    time.sleep(0.02)
    both_ran(asked=d)
    r = queue_by_advisor(repo, d)
    assert r.returncode == 1 and "親の承認のときと違う" in r.stdout, out(r)
