"""autopilot.py の lint・impact・check・evidence_problem と premises.py の check を、複雑度を下げる前の実装
（autopilot_before.py・premises_before.py、着手の commit c9a21f7 の写し）と突き合わせる。
同じ入力に、戻り値（エラーと NOTE の順を含む）と、上げる例外の型と文が同じになることを確かめる。"""
import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import autopilot  # noqa: E402
import autopilot_before  # noqa: E402
import premises  # noqa: E402
import premises_before  # noqa: E402
from test_autopilot import (  # noqa: E402,F401（repo は fixture）
    EXISTING_SECTIONS, GOOD_SPEC, approved, commit_files, existing_repo, existing_spec, head, init_spec, make_done, repo, run, state, write_files,
)


def outcome(fn, *args, **kw):
    """戻り値、または上げた例外の型と文。"""
    try:
        return ("return", fn(*args, **kw))
    except (Exception, SystemExit) as e:
        return ("raise", type(e).__name__, str(e))


def same(now, before, *args, **kw):
    got, want = outcome(now, *args, **kw), outcome(before, *args, **kw)
    assert got == want
    return got


# --- lint ---

def swap(old, new):
    return lambda text: text.replace(old, new)


NEW_REPO_SPECS = {
    "good": swap("", ""),
    "no_goals_section": swap("## 非目標\n- 対戦\n\n", ""),
    "no_requirements": swap("- R1: 横 1 列がそろったとき、ゲームはその列を消す。\n- R2: ゲームオーバーのとき、Enter で再開できる。\n", ""),
    "unreadable_requirement_line": swap("- R2: ゲームオーバー", "- 要件2 ゲームオーバー\n- R2: ゲームオーバー"),
    "duplicate_requirement": swap("- R2: ゲームオーバー", "- R1: ゲームオーバー"),
    "qa_row_missing_for_r2": swap("| R2 | 手元で実物 | ブラウザで操作 | 再開後に盤面が空になる |\n", ""),
    "no_budget": swap("- 予算: 30 分\n", ""),
    "empty_premise": swap("- 目的に届く: 列を消して再開できれば、休憩中に遊べる\n- 運用: なし（手元のブラウザで開くだけで、配る手順が無い）\n"
                          "- 普通のやり方: 落ち物のゲームは、そろった列を消して上を詰める\n- 過去: なし（新しく作る repo）\n"
                          "- 前提: なし（新しく作るので、頼る既存の振る舞いが無い）\n", "\n"),
    "premise_row_missing": swap("- 過去: なし（新しく作る repo）\n", ""),
    "premise_row_unreadable": swap("- 過去: なし（新しく作る repo）\n", "- 過去: なし\n"),
    "premise_path_in_a_new_repo": swap("- 前提: なし（新しく作るので、頼る既存の振る舞いが無い）", "- 前提: 盤面は src/board.js が持つ\n  - path: src/board.js:3"),
    "premise_without_how": swap("- 前提: なし（新しく作るので、頼る既存の振る舞いが無い）", "- 前提: 盤面は src/board.js が持つ"),
    "operation_note_unconfirmed": swap("- 運用: なし（手元のブラウザで開くだけで、配る手順が無い）", "- 運用: 手元で開く\n  - 未確認: 人に聞いていない"),
    "size_line_unreadable": swap("- 大きさ: S", "- 大きさ: X"),
    "unknown_playbook": swap("- playbook: feature", "- playbook: nothing"),
    "own_adr_word_in_body": swap("休憩中に遊べるゲームが欲しい。", "休憩中に遊べるゲームが欲しい。docs/adr/2026-01-01-game.md を見る。"),
    "vague_word": swap("その列を消す。", "その列を適切に消す。"),
    "unknown_scope": swap("- 範囲: PR まで", "- 範囲: 謎"),
    "model_section_unreadable": lambda t: t + "\n## モデル\n- 実装: nothing\n",
    "method_table_missing": swap("| R2 | 盤面の状態を作り直す関数を Enter に結ぶ | 全部 |\n", ""),
    "after_spec_declared": lambda t: swap("- 大きさ: S", "- 大きさ: M")(swap("- playbook: feature", "- playbook: feature\n- 依る spec: 2026-01-01-other")(t)),  # 依る spec のある S は R1 の ERROR で写しと食い違うので M にする
}
LINT_OPTIONS = {
    "default": {},
    "at_approve": {"at_approve": True},
    "preflight_and_ahead": {"preflight": True, "ahead": 90},
    "base_off": {"base": False},
}


@pytest.mark.parametrize("opts", LINT_OPTIONS)
@pytest.mark.parametrize("name", NEW_REPO_SPECS)
def test_lint_new_repo_matches_the_original(repo, name, opts, monkeypatch):
    """物差しの節の検査（ruler.lint）は写しに無い新しい機能なので、ここでは外して比べる（test_ruler.py が見る）。"""
    monkeypatch.setattr(autopilot.ruler, "lint", lambda text, reqs: [])
    d = init_spec(repo)
    (d / "spec.md").write_text(NEW_REPO_SPECS[name](GOOD_SPEC), encoding="utf-8")
    same(autopilot.lint, autopilot_before.lint, d, **LINT_OPTIONS[opts])


def set_phase(d, phase):
    s = state(d)
    s["phase"] = phase
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")


@pytest.mark.parametrize("phase", ["discovery", "queued", "building"])
def test_lint_with_an_after_spec_reads_the_phase_the_same(repo, phase):
    d = init_spec(repo)
    (d / "spec.md").write_text(GOOD_SPEC.replace("- 大きさ: S", "- 大きさ: M").replace("- playbook: feature", "- playbook: feature\n- 依る spec: 2026-01-01-other"), encoding="utf-8")
    set_phase(d, phase)
    same(autopilot.lint, autopilot_before.lint, d)
    same(autopilot.lint, autopilot_before.lint, d, base=None, at_approve=True)


@pytest.mark.parametrize("phase", ["discovery", "building"])
def test_lint_size_L_differs_from_the_original_only_by_the_split_error_becoming_a_note(repo, phase):
    """L を止めていた写しとの違いは、L の ERROR が stacked PR の NOTE に変わることだけ（ほかの ERROR と NOTE は同じ順）。"""
    d = init_spec(repo)
    (d / "spec.md").write_text(GOOD_SPEC.replace("- 大きさ: S", "- 大きさ: L"), encoding="utf-8")
    set_phase(d, phase)
    now, before = autopilot.lint(d), autopilot_before.lint(d)
    assert (phase == "discovery") == any(e.startswith(autopilot_before.SPLIT_L) for e in before[0])
    assert now[0] == [e for e in before[0] if not e.startswith(autopilot_before.SPLIT_L)]
    assert any(n.startswith(autopilot.SPLIT_PR) for n in now[1])


def test_lint_raises_the_same_when_spec_md_is_missing_or_state_is_broken(repo):
    d = init_spec(repo)
    (d / "state.json").write_text("{", encoding="utf-8")
    same(autopilot.lint, autopilot_before.lint, d)
    same(autopilot.lint, autopilot_before.lint, d, base=False)
    (d / "spec.md").unlink()
    same(autopilot.lint, autopilot_before.lint, d)


def impact_lines(extra="", drop=()):
    rows = [
        "- 変える: `src/board.js:12`（`clearLines`）",
        "- 呼び出し元: `src/game.js:40`",
        "- 同じ入力: なし",
        "- 回帰テスト: npm test -- board game",
    ]
    return "\n".join(r for r in rows if not any(r.startswith(f"- {k}:") for k in drop)) + "\n" + extra


EXISTING_IMPACTS = {
    "good": "",
    "unreadable_line": "- 変える: src/board.js（clearLines）\n",
    "changed_name_not_in_the_file": "- 変える: `src/board.js:1`（`nope`）\n",
    "changed_whole_file": "- 変える: `src/board.js`（全体）\n",
    "changed_path_missing": "- 変える: `src/nope.js:1`（`x`）\n",
    "new_path_already_exists": "- 新規: src/board.js\n",
    "new_path": "- 新規: src/new.js\n",
    "caller_path_missing": "- 呼び出し元: src/nope.js:1\n",
    "other_impl": "- 別の実装: src/game.js:1\n",
    "other_impl_missing": "- 別の実装: src/nope.js:1\n",
    "input_names_found": "- 同じ入力: clearLines、`src.js`\n",
    "input_name_missing": "- 同じ入力: nowhereName\n",
    "input_none_and_names": "- 同じ入力: nowhereName\n",
    "caller_none_and_path": "- 呼び出し元: なし\n",
    "free_and_memo_lines": "- 手本: src/game.js:1\n  - メモ: 補足\n",
}


@pytest.mark.parametrize("commit", [True, False])
@pytest.mark.parametrize("name", EXISTING_IMPACTS)
def test_impact_matches_the_original(repo, name, commit):
    existing_repo(repo)
    start = head(repo)
    text = impact_lines(EXISTING_IMPACTS[name])
    if name == "input_none_and_names":
        text = text.replace("- 同じ入力: なし\n", "- 同じ入力: なし\n- 同じ入力: clearLines\n")
    got = same(autopilot.impact, autopilot_before.impact, repo, start, text, commit=commit)
    assert got[0] == "return"


@pytest.mark.parametrize("drop", [("変える",), ("呼び出し元",), ("同じ入力",), ("変える", "呼び出し元", "同じ入力")])
def test_impact_reports_the_missing_required_rows_in_the_original_order(repo, drop):
    existing_repo(repo)
    start = head(repo)
    got = same(autopilot.impact, autopilot_before.impact, repo, start, impact_lines(drop=drop))
    assert got[1][1]  # ERROR が 1 つ以上ある


def test_impact_raises_the_same_when_git_cannot_run(repo, tmp_path):
    text = impact_lines()
    same(autopilot.impact, autopilot_before.impact, tmp_path / "nowhere", "0" * 40, text)
    same(autopilot.impact, autopilot_before.impact, tmp_path, "0" * 40, text)  # git の repo ではない


EXISTING_SPECS = {
    "no_size_line": dict(size=""),
    "size_S_without_a_prototype": dict(),
    "size_M_declared": dict(size="- 大きさ: M"),
    "size_unreadable": dict(size="- 大きさ: X"),
    "size_S_but_two_files_changed": dict(changed={"src/board.js": "x\n", "src/game.js": "y\n"}),
    "size_M_and_two_files_changed": dict(size="- 大きさ: M", changed={"src/board.js": "x\n", "src/game.js": "y\n"}),
    "impact_row_unreadable": dict(impact="- 変える: src/board.js\n"),
    "impact_path_missing": dict(impact="- 変える: `src/nope.js:1`（`x`）\n"),
    "premise_paths_file_dir_missing": dict(premise="- 前提: 盤面は board.js が持つ\n  - path: src/board.js:3、src/nope.js、src"),
}


@pytest.mark.parametrize("opts", LINT_OPTIONS)
@pytest.mark.parametrize("name", EXISTING_SPECS)
def test_lint_existing_repo_matches_the_original(repo, name, opts):
    c = EXISTING_SPECS[name]
    d = existing_spec(repo, size=c.get("size", "- 大きさ: S"), impact=c.get("impact", ""))
    if "premise" in c:
        p = d / "spec.md"
        p.write_text(p.read_text(encoding="utf-8").replace("- 前提: なし（新しく作るので、頼る既存の振る舞いが無い）", c["premise"]), encoding="utf-8")
    if "changed" in c:
        write_files(repo, c["changed"])
    same(autopilot.lint, autopilot_before.lint, d, **LINT_OPTIONS[opts])


@pytest.mark.parametrize("cut", ["影響範囲", "変えない挙動", "回帰テスト"])
def test_lint_existing_repo_reports_missing_sections_in_the_original_order(repo, cut):
    existing_repo(repo)
    d = init_spec(repo)
    text = GOOD_SPEC + EXISTING_SECTIONS
    text = {"影響範囲": text.replace("## 影響範囲", "## 範囲"), "変えない挙動": text.replace("## 変えない挙動", "## 挙動"),
            "回帰テスト": text.replace("- 回帰テスト: npm test -- board game\n", "")}[cut]
    (d / "spec.md").write_text(text, encoding="utf-8")
    got = same(autopilot.lint, autopilot_before.lint, d)
    assert got[1][0]


def test_lint_existing_repo_with_a_broken_ADR_matches_the_original(repo):
    d = existing_spec(repo)
    (repo / "docs" / "adr" / "2026-01-01-game.md").write_text("# ADR\n", encoding="utf-8")
    same(autopilot.lint, autopilot_before.lint, d)
    (repo / "docs" / "adr" / "2026-01-01-game.md").unlink()
    same(autopilot.lint, autopilot_before.lint, d)


# --- premises.check ---

BASE_PREMISE = """- 目的に届く: 列を消せば遊べる
- 運用: なし（配る手順が無い）
- 普通のやり方: 列を消す
- 過去: なし（新しく作る repo）
- 前提: なし（頼る振る舞いが無い）
"""
PREMISES = {
    "all_none": BASE_PREMISE,
    "empty": "",
    "claim_with_path_file": BASE_PREMISE.replace("- 前提: なし（頼る振る舞いが無い）", "- 前提: A\n  - path: src/board.js:3"),
    "claim_with_path_list_and_notes": BASE_PREMISE.replace("- 前提: なし（頼る振る舞いが無い）", "- 前提: A\n  - path: `src/board.js:3-9`（x）、src/game.js、./src/../src.js\n  - メモ: m"),
    "claim_with_path_missing": BASE_PREMISE.replace("- 前提: なし（頼る振る舞いが無い）", "- 前提: A\n  - path: src/nope.js"),
    "claim_with_path_directory": BASE_PREMISE.replace("- 前提: なし（頼る振る舞いが無い）", "- 前提: A\n  - path: src"),
    "claim_with_command_url_unconfirmed": BASE_PREMISE.replace("- 前提: なし（頼る振る舞いが無い）", "- 前提: A\n  - コマンド: `ls` → ok\n  - URL: https://example.com/\n  - 未確認: 後で"),
    "claim_without_how": BASE_PREMISE.replace("- 前提: なし（頼る振る舞いが無い）", "- 前提: A"),
    "claim_followed_by_another_claim": BASE_PREMISE.replace("- 前提: なし（頼る振る舞いが無い）", "- 前提: A\n- 前提: B\n  - 未確認: x"),
    "how_before_any_claim": "  - path: src/board.js\n" + BASE_PREMISE,
    "human_words_under_a_claim": BASE_PREMISE.replace("- 前提: なし（頼る振る舞いが無い）", "- 前提: A\n  - 人の発言: 「そう」"),
    "human_words_then_path_under_a_claim": BASE_PREMISE.replace("- 前提: なし（頼る振る舞いが無い）", "- 前提: A\n  - 未確認: x\n  - 人の発言: 「そう」\n  - path: src/nope.js"),
    "operation_with_human_words": BASE_PREMISE.replace("- 運用: なし（配る手順が無い）", "- 運用: 手元\n  - 人の発言: 「それで」"),
    "operation_unconfirmed": BASE_PREMISE.replace("- 運用: なし（配る手順が無い）", "- 運用: 手元\n  - 未確認: 聞いていない"),
    "operation_without_source": BASE_PREMISE.replace("- 運用: なし（配る手順が無い）", "- 運用: 手元"),
    "operation_with_path": BASE_PREMISE.replace("- 運用: なし（配る手順が無い）", "- 運用: 手元\n  - path: src/board.js\n  - path: src/nope.js"),
    "unreadable_lines": BASE_PREMISE + "- 目的に届く:\n- 変な行\n  - path: 空白 の パス\n",
    "row_missing": BASE_PREMISE.replace("- 過去: なし（新しく作る repo）\n", ""),
}


@pytest.mark.parametrize("commit", [True, False])
@pytest.mark.parametrize("name", PREMISES)
def test_premises_check_matches_the_original(repo, name, commit):
    existing_repo(repo)
    got = same(premises.check, premises_before.check, repo, head(repo), PREMISES[name], commit=commit)
    assert got[0] == "return"


@pytest.mark.parametrize("name", ["claim_with_path_file", "claim_with_path_missing", "claim_with_path_directory", "operation_with_path"])
@pytest.mark.parametrize("start", [None, "", "0" * 40, "not-a-sha"])
def test_premises_check_with_an_unusable_start_matches_the_original(repo, name, start):
    existing_repo(repo)
    same(premises.check, premises_before.check, repo, start, PREMISES[name])


@pytest.mark.parametrize("name", ["claim_with_path_file", "claim_with_path_missing", "claim_with_path_directory"])
def test_premises_check_where_git_fails_matches_the_original(repo, tmp_path, name):
    existing_repo(repo)
    start = head(repo)
    got = same(premises.check, premises_before.check, tmp_path / "nowhere", start, PREMISES[name])  # OSError
    assert any("確かめられない" in e for e in got[1][0])
    got = same(premises.check, premises_before.check, tmp_path, start, PREMISES[name])  # git の repo ではない（RuntimeError）
    assert any("確かめられない" in e for e in got[1][0])


# --- check ---

def rewrite(path, fn):
    path.write_text(fn(path.read_text(encoding="utf-8")), encoding="utf-8")


def patch_state(d, **kw):
    s = state(d)
    s.update(kw)
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")


QA_HEAD = "# QA の結果\n\n| 要件 | 結果 | 証拠 |\n|---|---|---|\n"
CORE_PASS = "| R1 | pass | core.test.js::clears a full line |\n"
CMD_PASS = "| R2 | pass | cmd: playwright でEnterを押し盤面が空になった |\n"


def write_qa(d, body):
    (d / "qa.md").write_text(QA_HEAD + body, encoding="utf-8")


def write_tasks(d, body):
    (d / "tasks.md").write_text("# タスク\n\n" + body, encoding="utf-8")


CHECKS = {
    "traced_and_done": lambda repo, d: None,
    "phase_is_discovery": lambda repo, d: patch_state(d, phase="discovery"),
    "phase_is_done": lambda repo, d: patch_state(d, phase="done"),
    "phase_is_blocked": lambda repo, d: patch_state(d, phase="blocked"),
    "spec_md_missing": lambda repo, d: (d / "spec.md").unlink(),
    "spec_md_changed_after_approval": lambda repo, d: rewrite(d / "spec.md", lambda t: t.replace("- 予算: 30 分", "- 予算: 31 分")),
    "adr_missing": lambda repo, d: (repo / "docs" / "adr" / "2026-01-01-game.md").unlink(),
    "adr_line_unreadable": lambda repo, d: rewrite(d / "spec.md", lambda t: t.replace("- ADR: docs/adr/2026-01-01-game.md", "- ADR: x")),
    "task_not_done": lambda repo, d: write_tasks(d, "- [ ] T1: 規則 [R1, R2]\n"),
    "no_tasks": lambda repo, d: write_tasks(d, ""),
    "task_line_unreadable": lambda repo, d: write_tasks(d, "- [x] T1: 規則 [R1, R2]\n- ふつうの行\n"),
    "req_without_a_task": lambda repo, d: write_tasks(d, "- [x] T1: 規則 [R1]\n"),
    "tasks_md_too_big": lambda repo, d: write_tasks(d, "- [x] T1: 規則 [R1, R2]\n" + "x" * autopilot.MAX_ARTIFACT_BYTES),
    "tasks_md_line_too_long": lambda repo, d: write_tasks(d, "- [x] T1: 規則 [R1, R2]\n- [x] T2: " + "x" * 4100 + " [R1]\n"),
    "qa_missing_r2": lambda repo, d: write_qa(d, CORE_PASS),
    "qa_duplicate_r1": lambda repo, d: write_qa(d, CORE_PASS + CORE_PASS + CMD_PASS),
    "qa_line_unreadable": lambda repo, d: write_qa(d, CORE_PASS + CMD_PASS + "| 変な行\n"),
    "qa_unverified_with_a_reason": lambda repo, d: write_qa(d, CORE_PASS + "| R2 | unverified | 手元で動かせない |\n"),
    "qa_unverified_without_a_reason": lambda repo, d: write_qa(d, CORE_PASS + "| R2 | unverified |  |\n"),
    "qa_fail": lambda repo, d: write_qa(d, "| R1 | fail | x |\n" + CMD_PASS),
    "qa_pass_with_a_missing_test": lambda repo, d: write_qa(d, "| R1 | pass | core.test.js::no such test |\n" + CMD_PASS),
    "qa_pass_with_a_missing_file": lambda repo, d: write_qa(d, "| R1 | pass | nope.test.js::x |\n" + CMD_PASS),
    "qa_pass_with_an_unreadable_form": lambda repo, d: write_qa(d, "| R1 | pass | 動いた |\n" + CMD_PASS),
    "qa_pass_with_empty_cmd": lambda repo, d: write_qa(d, "| R1 | pass | cmd: |\n" + CMD_PASS),
    "qa_md_too_big": lambda repo, d: write_qa(d, CORE_PASS + CMD_PASS + "x" * autopilot.MAX_ARTIFACT_BYTES),
    "qa_md_line_too_long": lambda repo, d: write_qa(d, CORE_PASS + CMD_PASS + "| R3 | pass | " + "x" * 4100 + " |\n"),
    "qa_md_missing": lambda repo, d: (d / "qa.md").unlink(),
    "tasks_md_missing": lambda repo, d: (d / "tasks.md").unlink(),
    "no_review_recorded": lambda repo, d: patch_state(d, reviews=[]),
    "last_review_has_high": lambda repo, d: patch_state(d, reviews=[{"at": 1.0, "high": ["R1"]}]),
    "streak_without_rework": lambda repo, d: patch_state(d, streak={"R1": 5}),
    "streak_after_max_reworks": lambda repo, d: patch_state(d, streak={"R1": 5}, reworks={"R1": [{"at": 1}] * autopilot.MAX_REWORKS}),
    "streak_parked": lambda repo, d: patch_state(d, streak={"R1": 5}, parked=[{"req": "R1"}]),
    "no_merge_recorded_in_a_merge_scope": lambda repo, d: rewrite(d / "spec.md", lambda t: t.replace("- 範囲: PR まで", "- 範囲: マージまで")),
}


@pytest.mark.parametrize("stage", ["all", "pr"])
@pytest.mark.parametrize("name", CHECKS)
def test_check_matches_the_original(repo, name, stage):
    d = approved(repo)
    make_done(repo, d)
    CHECKS[name](repo, d)
    got = same(autopilot.check, autopilot_before.check, d, stage=stage)
    assert got[0] in ("return", "raise")


def test_check_passes_the_same_on_a_traced_spec(repo):
    d = approved(repo)
    make_done(repo, d)
    got = same(autopilot.check, autopilot_before.check, d)
    assert got == ("return", ([], []))


def test_check_reports_unverified_as_a_note(repo):
    d = approved(repo)
    make_done(repo, d)
    write_qa(d, CORE_PASS + "| R2 | unverified | 手元で動かせない |\n")
    got = same(autopilot.check, autopilot_before.check, d)
    assert got[1][1] == ["R2 は unverified（手元で動かせない）。PR 本文に書き、充足を主張しない"]


def test_check_with_a_not_utf8_artifact_raises_the_same(repo):
    d = approved(repo)
    make_done(repo, d)
    (d / "qa.md").write_bytes(b"\xff\xfe\x00")
    same(autopilot.check, autopilot_before.check, d)
    (d / "tasks.md").write_bytes(b"\xff\xfe\x00")
    same(autopilot.check, autopilot_before.check, d)


def test_check_with_a_broken_state_raises_the_same(repo):
    d = approved(repo)
    (d / "state.json").write_text("{", encoding="utf-8")
    same(autopilot.check, autopilot_before.check, d)


# --- evidence_problem ---

TEST_FILE = "test('clears a full line', () => {})\ntest('keeps rows', () => {})\n"
EVIDENCES = [
    "core.test.js::clears a full line",
    "core.test.js::keeps rows・core.test.js::clears a full line",
    "core.test.js::keeps rows、::clears a full line",
    "core.test.js::keeps rows と cmd: npm test",
    "core.test.js::clears a full line。加えて cmd: x",
    "core.test.js::clears a full line。core.test.js::x",
    "core.test.js::clears a full line（注記）",
    "core.test.js::clears a full line[param-1]",
    "core.test.js::keeps rows::clears a full line",
    "core.test.js::no such test",
    "core.test.js::keeps rows・core.test.js::no such test",
    "core.test.js::",
    "core.test.js",
    "::clears a full line",
    "nope.test.js::x",
    "dir::x",
    "big.txt::x",
    "bin.test.js::x",
    "locked.test.js::x",
    "cmd: npm test",
    "cmd:",
    "cmd:   ",
    "manual: 目で見た",
    "manual:",
    "core.test.js::keeps rows と manual:",
    "",
    "  ",
    "。",
    "（注記だけ）",
    "`core.test.js`::keeps rows",
    "core.test.js::keeps rows ・",
    "core.test.js::keeps rows と",
    "tests/a.js::x・tests/b.js::y",
]


@pytest.fixture
def evidence_root(tmp_path):
    (tmp_path / "core.test.js").write_text(TEST_FILE, encoding="utf-8")
    (tmp_path / "dir").mkdir()
    (tmp_path / "big.txt").write_text("x" * (autopilot.MAX_EVIDENCE_FILE + 1), encoding="utf-8")
    (tmp_path / "bin.test.js").write_bytes(b"\xff\xfe x")
    locked = tmp_path / "locked.test.js"
    locked.write_text("x", encoding="utf-8")
    locked.chmod(0)
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "a.js").write_text("x", encoding="utf-8")
    yield tmp_path
    locked.chmod(0o644)


@pytest.mark.parametrize("evidence", EVIDENCES)
def test_evidence_problem_matches_the_original(evidence_root, evidence):
    now, before = {"texts": {}, "found": set(), "scanned": 0}, {"texts": {}, "found": set(), "scanned": 0}
    got, want = outcome(autopilot.evidence_problem, evidence_root, evidence, now), outcome(autopilot_before.evidence_problem, evidence_root, evidence, before)
    assert got == want
    assert now == before  # 読んだファイル・見つけた名前・走査したバイト数も同じ
    assert outcome(autopilot.evidence_problem, evidence_root, evidence) == outcome(autopilot_before.evidence_problem, evidence_root, evidence)


def test_evidence_problem_stops_when_the_scan_budget_is_spent(evidence_root, monkeypatch):
    monkeypatch.setattr(autopilot, "MAX_EVIDENCE_SCAN", 40)
    monkeypatch.setattr(autopilot_before, "MAX_EVIDENCE_SCAN", 40)
    evidence = "core.test.js::clears a full line・core.test.js::keeps rows"
    got = outcome(autopilot.evidence_problem, evidence_root, evidence)
    assert got == outcome(autopilot_before.evidence_problem, evidence_root, evidence)
    assert "多すぎる" in got[1]


def test_evidence_problem_reads_each_file_and_name_once_per_seen(evidence_root):
    for fn in (autopilot.evidence_problem, autopilot_before.evidence_problem):
        seen = {"texts": {}, "found": set(), "scanned": 0}
        assert fn(evidence_root, "core.test.js::keeps rows", seen) is None
        assert fn(evidence_root, "core.test.js::keeps rows", seen) is None
        assert seen["scanned"] == len(TEST_FILE) and seen["found"] == {("core.test.js", "keeps rows")}
