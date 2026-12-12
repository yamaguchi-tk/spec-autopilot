"""評価役の指摘の再現（R9）。SessionStart の hook は止めないが、状態を読めなかったことを出力に残す。
守る glob（test_min_*.py）の外のファイル。"""
import json
import os
import subprocess
import sys

from test_min_fixtures import PLUGIN, approved, edit_state, make_spec, repo  # noqa: F401（repo は fixture）

SESSION_START = PLUGIN / "hooks" / "session_start.py"


def session_start(root, payload=None):
    r = subprocess.run([sys.executable, str(SESSION_START)], input=json.dumps(payload or {"cwd": str(root)}), cwd=root,
                       capture_output=True, text=True, env=dict(os.environ))
    assert r.returncode == 0
    return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]


def test_session_start_names_the_spec_and_the_error_when_reviews_is_not_a_list(repo):
    d = approved(repo)
    edit_state(d, reviews=5)
    text = session_start(repo)
    assert d.name in text and "状態を読めなかった（TypeError" in text
    assert len(text) <= 800


def test_session_start_names_the_spec_when_state_json_is_cut_off(repo):
    d = make_spec(repo)
    (d / "state.json").write_text('{"phase": "building", "approved_at": 1', encoding="utf-8")
    text = session_start(repo)
    assert d.name in text and "state.json" in text and "読めなかった（JSONDecodeError" in text
    assert len(text) <= 800


def test_session_start_keeps_listing_the_other_specs_when_one_is_broken(repo):
    good = approved(repo)
    bad = make_spec(repo, name="2026-01-02-broken")
    (bad / "state.json").write_text("[", encoding="utf-8")
    text = session_start(repo)
    assert good.name in text and "lock=" in text and bad.name in text


def test_session_start_reports_the_exception_when_it_cannot_decide(repo):
    text = session_start(repo, {"cwd": 5})
    assert "状態を読めなかった（" in text and len(text) <= 800
