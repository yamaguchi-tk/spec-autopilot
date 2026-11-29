"""ladder.py の report_lines・cmd_setup を、複雑度を下げる前の実装（ladder_before.py、着手の commit f0c8ca4 の写し）と突き合わせる。
同じ入力に、戻り値・標準出力・標準エラー・SystemExit の文・書いた設定のファイルの中身が同じになることを確かめる。"""
import argparse
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ladder  # noqa: E402
import ladder_before  # noqa: E402

SESSION = "11111111-2222-3333-4444-555555555555"


def up(role, req, frm, to, at, reason="作り直し"):
    return {"role": role, "req": req, "from": frm, "to": to, "at": at, "reason": reason}


def rv(at, *high):
    return {"at": at, "high": list(high)}


# 名前: (raises, reviews, rows)
REPORT = {
    "empty_raises": ([], [rv(5)], {"T1": ["R1"]}),
    "empty_raises_rows_none": ([], [], None),
    "review_raise_only": ([up("review", None, "opus-high", "opus-xhigh", 1, "判定が決まらない")], [rv(5)], None),
    "impl_raise_passed_after_review": ([up("impl", "R1", "sonnet-high", "opus-medium", 1)], [rv(5)], {"T1": ["R1"]}),
    "impl_raise_without_review_after": ([up("impl", "R1", "sonnet-high", "opus-medium", 10)], [rv(5)], {"T1": ["R1"]}),
    "impl_raise_no_reviews": ([up("impl", "R1", "sonnet-high", "opus-medium", 1)], [], {"T1": ["R1"]}),
    "last_review_has_high": ([up("impl", "R1", "sonnet-high", "opus-medium", 1)], [rv(5), rv(6, "R1")], {"T1": ["R1"]}),
    "earlier_review_high_last_clean": ([up("impl", "R1", "sonnet-high", "opus-medium", 1)], [rv(5, "R1"), rv(6)], {"T1": ["R1"]}),
    "req_not_in_any_task_row": ([up("impl", "R2", "sonnet-high", "opus-medium", 1)], [rv(5)], {"T1": ["R1"]}),
    "rows_none": ([up("impl", "R1", "sonnet-high", "opus-medium", 1), up("impl", "R2", "sonnet-high", "opus-medium", 2)], [rv(5, "R2")], None),
    "two_reqs_one_task_one_high": ([up("impl", "R1", "sonnet-high", "opus-medium", 1), up("impl", "R2", "sonnet-high", "opus-medium", 2)], [rv(5, "R2")], {"T1": ["R1", "R2"], "T2": ["R3"]}),
    "two_tasks_mixed_and_review_raise": ([up("impl", "R1", "sonnet-high", "opus-medium", 1), up("review", None, "opus-high", "opus-xhigh", 2, "判定が決まらない"),
                                          up("impl", "R3", "opus-medium", "opus-xhigh", 3, "原因調査")], [rv(5, "R3")], {"T1": ["R1"], "T2": ["R3"]}),
    "string_times": ([up("impl", "R1", "a", "b", "1.5")], [rv("2.5")], {"T1": ["R1"]}),
    "same_req_raised_twice": ([up("impl", "R1", "a", "b", 1), up("impl", "R1", "b", "c", 7)], [rv(5), rv(8)], {"T1": ["R1"]}),
}


@pytest.mark.parametrize("name", REPORT)
def test_report_lines_match_the_original(name):
    raises, reviews, rows = REPORT[name]
    assert ladder.report_lines(raises, reviews, rows) == ladder_before.report_lines(raises, reviews, rows)


def test_report_lines_pin_the_shape():
    raises, reviews, rows = REPORT["two_reqs_one_task_one_high"]
    assert ladder.report_lines(raises, reviews, rows) == [
        "- 段を上げたタスク: 1（上げた後のレビューで通った割合 0%）",
        "  - R1 sonnet-high→opus-medium（作り直し）",
        "  - R2 sonnet-high→opus-medium（作り直し）",
    ]


def args(**kw):
    base = dict(impl=None, review=None, advisor=None, checker=None, spec_checker=None, reset=None, session=False)
    return argparse.Namespace(**{**base, **kw})


def run_setup(mod, home, monkeypatch, capsys, a, session, before):
    """(戻り値 or SystemExit の文, 標準出力, 標準エラー, 置き場の中のファイル名と中身) を、置き場の path と時刻入りの退避名を伏せて返す。"""
    monkeypatch.setenv("SPEC_AUTOPILOT_HOME", str(home))
    if session is None:
        monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
    else:
        monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", session)
    for rel, text in before.items():
        p = home / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    try:
        got = ("return", mod.cmd_setup(a))
    except SystemExit as e:
        got = ("exit", e.code)
    out = capsys.readouterr()
    norm = lambda s: re.sub(r"bad-\d+-\d+", "bad-N", str(s).replace(str(home), "HOME"))
    files = {norm(p.relative_to(home)): p.read_text(encoding="utf-8") for p in sorted(home.rglob("*")) if p.is_file() and not p.name.endswith(".lock")}
    return norm(got), norm(out.out), norm(out.err), files


BAD = "- 実装: nope\n"
MODELS = "- 実装: opus-medium\n- 評価: opus-high\n- 相談: fable-high\n"
OVER = f"sessions/{SESSION}.models.md"
# 名前: (引数, セッション id, 置いておくファイル)
SETUP = {
    "no_args": (args(), None, {}),
    "no_args_with_existing": (args(), SESSION, {"models.md": MODELS}),
    "impl_only": (args(impl="opus-medium"), None, {}),
    "impl_and_review_keep_other_row": (args(review="opus-xhigh"), None, {"models.md": "- 実装: opus-medium\n"}),
    "all_five_roles": (args(impl="fable", review="fable", advisor="opus-high", checker="fable-high", spec_checker="opus-high"), None, {}),
    "advisor_checker_spec_checker_no_session": (args(advisor="fable-high", checker="opus-high", spec_checker="sonnet-high"), None, {}),
    "bad_impl_rung": (args(impl="opus-high"), None, {}),
    "bad_and_good_rungs": (args(impl="nope", review="opus-high", advisor="x"), None, {}),
    "bad_rung_with_session": (args(review="sonnet-high", session=True), SESSION, {}),
    "reset_all": (args(reset="all"), None, {"models.md": MODELS}),
    "reset_all_without_file": (args(reset="all"), None, {}),
    "reset_one_role": (args(reset="評価"), None, {"models.md": MODELS}),
    "reset_last_row_removes_file": (args(reset="実装"), None, {"models.md": "- 実装: fable\n"}),
    "reset_unknown_role": (args(reset="impl"), None, {"models.md": MODELS}),
    "reset_with_given_role": (args(reset="評価", impl="fable"), None, {}),
    "reset_all_with_given_role": (args(reset="all", review="fable"), None, {}),
    "reset_with_bad_given_rung": (args(reset="all", impl="nope"), None, {}),
    "reset_session": (args(reset="all", session=True), SESSION, {OVER: "- 実装: fable\n", "models.md": MODELS}),
    "reset_session_one_role": (args(reset="実装", session=True), SESSION, {OVER: "- 実装: fable\n- 評価: fable\n"}),
    "session_without_id": (args(impl="fable", session=True), None, {}),
    "session_with_bad_id": (args(impl="fable", session=True), "../x", {}),
    "session_reset_without_id": (args(reset="all", session=True), None, {}),
    "session_impl_notes_spec": (args(impl="opus-xhigh", session=True), SESSION, {}),
    "session_review_notes_spec": (args(review="fable", session=True), SESSION, {"models.md": MODELS}),
    "session_advisor_swaps": (args(advisor="fable-high", session=True), SESSION, {}),
    "session_advisor_default_stays": (args(advisor="fable-medium", session=True), SESSION, {}),
    "session_checker_and_spec_checker_swap": (args(checker="fable-high", spec_checker="opus-high", session=True), SESSION, {}),
    "session_all_roles": (args(impl="fable", review="fable", advisor="opus-high", checker="opus-high", spec_checker="sonnet-high", session=True), SESSION, {}),
    "session_keeps_existing_override_rows": (args(checker="fable-high", session=True), SESSION, {OVER: "- 実装: fable\n- 相談: fable-high\n"}),
    "bad_config_is_kept_and_rewritten": (args(review="opus-high"), None, {"models.md": BAD + "- 評価: fable\n"}),
    "bad_override_is_kept_and_dropped": (args(advisor="opus-high", session=True), SESSION, {OVER: BAD + "- 評価: fable\n"}),
    "bad_config_with_session_ignored": (args(checker="fable-high", session=True), SESSION, {"models.md": BAD}),
    "bad_config_reset": (args(reset="all"), None, {"models.md": BAD}),
}


@pytest.mark.parametrize("name", SETUP)
def test_cmd_setup_matches_the_original(name, tmp_path, monkeypatch, capsys):
    a, session, before = SETUP[name]
    new = run_setup(ladder, tmp_path / "home", monkeypatch, capsys, a, session, before)
    old = run_setup(ladder_before, tmp_path / "home_old", monkeypatch, capsys, a, session, before)
    # 置き場の path は伏せて比べる（tmp_path の下で home と home_old が違うだけ）
    assert new == old


def test_cmd_setup_pins_the_session_swap_lines(tmp_path, monkeypatch, capsys):
    got = run_setup(ladder, tmp_path / "h", monkeypatch, capsys, args(advisor="fable-high", impl="fable", session=True), SESSION, {})
    assert got[0] == ("return", 0)
    assert "読み替え（相談）: fable-advisor → spec-autopilot:fable-advisor-high" in got[1]
    assert "実装・評価の上書きは、このセッションで後から init する spec にだけ効く" in got[1]
    assert got[3][OVER] == "- 実装: fable\n- 相談: fable-high\n"
