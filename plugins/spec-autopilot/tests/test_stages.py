"""QA の方向性の段（手元で実物・デプロイ後・代役）と、段ごとの証拠の要求を、入口（CLI）から確かめる。"""
import json
import re
import subprocess
import time

import pytest

from test_autopilot import GOOD_SPEC, hand_off, init_spec, make_done, real_run, repo, run, state, user_says  # noqa: F401（repo は fixture）
from test_overnight import FULL, checks, deploy_ok, gh, git_head, merged_pr, night, scoped  # noqa: F401（gh は fixture）

R2_ROW = "| R2 | 手元で実物 | ブラウザで操作 | 再開後に盤面が空になる |"


def with_r2(spec, stage, *lines):
    return spec.replace(R2_ROW, R2_ROW.replace("手元で実物", stage) + ("\n\n" + "\n".join(lines) if lines else ""))


def with_purpose(spec, *lines):
    """GOOD_SPEC の `- 目的の確かめ:` の行を、渡した行（無ければ行なし）に差し替える。"""
    bare = re.sub(r"^- 目的の確かめ:.*\n\n?", "", spec, flags=re.M)
    return bare.replace("## 制約", "".join(f"{line}\n" for line in lines) + ("\n" if lines else "") + "## 制約", 1)


def lint(repo, text):
    d = init_spec(repo, f"s{len(list((repo / 'docs' / 'specs').glob('*'))) if (repo / 'docs' / 'specs').exists() else 0}")
    (d / "spec.md").write_text(text, encoding="utf-8")
    return run(repo, "lint", str(d))


def approve(repo, text):
    d = init_spec(repo)
    (d / "spec.md").write_text(text, encoding="utf-8")
    user_says(repo)
    r = run(repo, "approve", str(d), "--by", "OK")
    assert r.returncode == 0, r.stdout + r.stderr
    return d


# --- lint ---

@pytest.mark.parametrize("lines", [
    [],
    ["- 目的の確かめ: R1", "- 目的の確かめ: R2"],
    ["- 目的の確かめ: R9"],
    ["- 目的の確かめ: マージ後（）"],
    ["- 目的の確かめ: 手で見る"],
])
def test_lint_rejects_a_missing_doubled_unknown_or_unreadable_purpose_check(repo, lines):
    r = lint(repo, with_purpose(GOOD_SPEC, *lines))
    assert r.returncode == 1 and "目的の確かめ" in r.stdout, r.stdout


@pytest.mark.parametrize("line", ["- 目的の確かめ: R1", "- 目的の確かめ: マージ後（5 本の run の transcript を数え直す）"])
def test_lint_accepts_a_purpose_check_on_a_requirement_or_after_the_merge(repo, line):
    r = lint(repo, with_purpose(GOOD_SPEC, line))
    assert r.returncode == 0, r.stdout


@pytest.mark.parametrize("stage", ["", "単体", "本番"])
def test_lint_rejects_a_row_without_a_known_stage(repo, stage):
    r = lint(repo, with_r2(GOOD_SPEC, stage))
    assert r.returncode == 1 and "段" in r.stdout


def test_lint_requires_the_reason_for_a_deploy_stage(repo):
    r = lint(repo, with_r2(scoped(FULL), "デプロイ後"))
    assert r.returncode == 1 and "手元でできない理由" in r.stdout
    r = lint(repo, with_r2(scoped(FULL), "デプロイ後", "- 手元でできない理由: R2（bot をローカルで起動できない）"))
    assert r.returncode == 0, r.stdout


def test_lint_requires_the_reason_for_a_stand_in(repo):
    r = lint(repo, with_r2(GOOD_SPEC, "代役"))
    assert r.returncode == 1 and "代役の理由" in r.stdout
    assert lint(repo, with_r2(GOOD_SPEC, "代役", "- 代役の理由: R2（実物が手元にもデプロイ後にも無い）")).returncode == 0


def test_lint_rejects_a_reason_for_an_unknown_requirement(repo):
    r = lint(repo, with_r2(GOOD_SPEC, "代役", "- 代役の理由: R2（x）", "- 代役の理由: R9（x）"))
    assert r.returncode == 1 and "R9" in r.stdout


# --- 要件と作り方の表 ---

TABLE = GOOD_SPEC[GOOD_SPEC.index("## 要件と作り方"):GOOD_SPEC.index("## QA の方向性")]
R2_FULL = "| R2 | 盤面の状態を作り直す関数を Enter に結ぶ | 全部 |"
PARTIAL = "一部（Enter 以外のキーでは再開できない）"
RELAXED = "- 緩めた案: R2（再開は Enter だけに緩める。得るもの: キー設定の画面が要らない。失うもの: 別のキーで再開できない）"


def with_table(*rows, tail=""):
    """GOOD_SPEC の表の節を、渡した行（R2 の行を差し替えるなら R2_FULL を置き換えた行）と tail に差し替える。"""
    head = TABLE.split("| R1 |")[0]
    return GOOD_SPEC.replace(TABLE, head + "\n".join(rows) + "\n\n" + tail + ("\n\n" if tail else ""))


R1_ROW = "| R1 | 規則を純粋な JS に分け、列の判定をそこに置く | 全部 |"


def partial_row(fulfil=PARTIAL):
    return R2_FULL.replace("全部", fulfil)


def test_lint_requires_the_method_table_section_for_every_requirement(repo):
    r = lint(repo, GOOD_SPEC.replace(TABLE, ""))
    assert r.returncode == 1 and "## 要件と作り方" in r.stdout, r.stdout
    r = lint(repo, with_table(R1_ROW))
    assert r.returncode == 1 and "R2" in r.stdout and "要件と作り方" in r.stdout, r.stdout
    assert lint(repo, with_table(R1_ROW, R2_FULL)).returncode == 0


def test_lint_reads_a_method_table_row_whose_method_cell_has_an_escaped_pipe(repo):
    escaped = "| R1 | `a` と `b` を \\| でつないだ文字列の判定を置く | 全部 |"
    assert lint(repo, with_table(escaped, R2_FULL)).returncode == 0
    r = lint(repo, with_table(escaped, R2_FULL.replace("全部", "一部（a \\| b は満たせない）"), tail=RELAXED))
    assert r.returncode == 0 and any("NOTE" in x and "a \\| b は満たせない" in x for x in r.stdout.splitlines()), r.stdout
    r = lint(repo, with_table(escaped))
    assert r.returncode == 1 and "R2 の行が無い" in r.stdout and "R1 の行が無い" not in r.stdout, r.stdout


def test_lint_rejects_a_method_table_row_with_an_unescaped_pipe_in_the_method_cell(repo):
    unescaped = "| R1 | `a | b` で分ける | 全部 |"  # Markdown では 4 つのセル。満たすかは「b` で分ける」で、4 つ目は捨てられる
    r = lint(repo, with_table(unescaped, R2_FULL))
    assert r.returncode == 1 and "R1" in r.stdout, r.stdout


def test_lint_rejects_a_method_table_row_with_four_cells(repo):
    r = lint(repo, with_table("| R1 | a | b | 全部 |", R2_FULL))
    assert r.returncode == 1 and "R1" in r.stdout, r.stdout


def test_lint_rejects_an_escaped_pipe_method_row_whose_fulfil_cell_is_not_all_or_partial(repo):
    r = lint(repo, with_table(R1_ROW, "| R2 | x \\| y を結ぶ | ほぼ |"))
    assert r.returncode == 1 and "R2 の満たすかが読めない" in r.stdout, r.stdout


@pytest.mark.parametrize("fulfil", ["ほぼ", "一部", "一部（）", "一部（ ）", "", "全部（たぶん）"])
def test_lint_rejects_a_fulfil_cell_that_is_neither_all_nor_partial_with_a_reason(repo, fulfil):
    r = lint(repo, with_table(R1_ROW, partial_row(fulfil), tail=RELAXED))
    assert r.returncode == 1 and "R2" in r.stdout and "満たすか" in r.stdout, r.stdout


def test_lint_rejects_a_table_row_for_a_requirement_that_does_not_exist_or_is_doubled(repo):
    r = lint(repo, with_table(R1_ROW, R2_FULL, "| R9 | どこにも無い | 全部 |"))
    assert r.returncode == 1 and "R9" in r.stdout, r.stdout
    r = lint(repo, with_table(R1_ROW, R2_FULL, R2_FULL))
    assert r.returncode == 1 and "R2" in r.stdout and "2 行" in r.stdout, r.stdout


def test_lint_rejects_a_four_cell_row_for_a_requirement_that_does_not_exist(repo):
    r = lint(repo, with_table(R1_ROW, R2_FULL, "| R9 | a | b | 全部 |"))
    assert r.returncode == 1 and "R9 は要件に無い" in r.stdout, r.stdout


def test_lint_rejects_a_second_four_cell_row_for_a_requirement_that_already_has_a_row(repo):
    r = lint(repo, with_table(R1_ROW, R2_FULL, "| R1 | a | b | ほぼ |"))
    assert r.returncode == 1 and "R1 の行が 2 行ある" in r.stdout and "セルが 3 つでない" in r.stdout, r.stdout


def test_lint_rejects_a_row_without_a_trailing_pipe_for_a_requirement_that_does_not_exist(repo):
    r = lint(repo, with_table(R1_ROW, R2_FULL, "| R9 | a | ほぼ"))
    assert r.returncode == 1 and "R9 は要件に無い" in r.stdout, r.stdout


NOT_A_NUMBER = "要件のセルが `R<n>` でない"


def test_lint_rejects_a_row_whose_requirement_cell_is_a_bold_number_that_does_not_exist(repo):
    r = lint(repo, with_table(R1_ROW, R2_FULL, "| **R9** | a | 全部 |"))
    assert r.returncode == 1 and NOT_A_NUMBER in r.stdout and "**R9**" in r.stdout, r.stdout


def test_lint_rejects_a_row_whose_requirement_cell_is_a_code_number_that_does_not_exist(repo):
    r = lint(repo, with_table(R1_ROW, R2_FULL, "| `R9` | a | 全部 |"))
    assert r.returncode == 1 and NOT_A_NUMBER in r.stdout and "`R9`" in r.stdout, r.stdout


@pytest.mark.parametrize("cell", ["*R9*", "~~R9~~", "<b>R9</b>", "[R9](#r9)", "R9.", "R 9", "r9", "　R9", "", "**R1**"])
def test_lint_rejects_any_requirement_cell_that_is_not_a_bare_requirement_number(repo, cell):
    r = lint(repo, with_table(R1_ROW, R2_FULL, f"| {cell} | a | 全部 |"))
    assert r.returncode == 1 and NOT_A_NUMBER in r.stdout, r.stdout


def test_lint_rejects_a_row_without_a_leading_pipe_for_a_requirement_that_does_not_exist(repo):
    r = lint(repo, with_table(R1_ROW, R2_FULL, "R9 | a | 全部 |"))
    assert r.returncode == 1 and "R9 は要件に無い" in r.stdout, r.stdout


def test_lint_rejects_a_row_with_only_the_requirement_cell(repo):
    r = lint(repo, with_table("| R1 |", R2_FULL))
    assert r.returncode == 1 and "R1 の行のセルが 3 つでない" in r.stdout, r.stdout


OTHER_TABLE = "| 要件 | 作り方 | 満たすか |\n|---|---|---|\n| R9 | a | 全部 |"
SECTION_LINES = {
    "prose": (with_table(R1_ROW, R2_FULL, tail="表の外の説明の行"), "読めない行"),
    "row-after-a-blank-line": (with_table(R1_ROW, R2_FULL, tail="| R9 | a | 全部 |"), "読めない行"),
    "fenced-table": (with_table(R1_ROW, R2_FULL, tail="```\n" + OTHER_TABLE + "\n```"), "読めない行"),
    "star-bullet-proposal": (with_table(R1_ROW, R2_FULL, tail=RELAXED.replace("- ", "* ", 1)), "読めない行"),
    "indented-proposal": (with_table(R1_ROW, R2_FULL, tail="  " + RELAXED), "読めない行"),
    "text-after-a-comment": (with_table(R1_ROW, R2_FULL, tail="<!-- x --> | R9 | a | 全部 |"), "読めない行"),
    "no-delimiter": (with_table(R1_ROW, R2_FULL).replace("|---|---|---|\n| R1 | 規則", "| R1 | 規則"), "読めない行"),
    "unclosed-comment": (with_table(R1_ROW, R2_FULL, tail="<!--\n| R9 | a | 全部 |"), "コメントが節の中で閉じていない"),
    "heading-in-a-comment": (with_table(R1_ROW, R2_FULL, tail="<!--\n## x\n-->\n" + OTHER_TABLE), "R9 は要件に無い"),
    "other-header": (with_table(R1_ROW, R2_FULL, tail="| 要件 | 備考 |\n|---|---|\n| R9 | a |"), "表の見出しが"),
    "two-cell-delimiter": (with_table(R1_ROW, R2_FULL).replace("|---|---|---|\n| R1 | 規則", "|---|---|\n| R1 | 規則"), "区切りの行のセルが 3 つでない"),
    "indented-row": (with_table("    " + R1_ROW, R2_FULL), NOT_A_NUMBER),
    "quoted-row": (with_table(R1_ROW, R2_FULL, "> | R9 | a | 全部 |"), NOT_A_NUMBER),
    "second-section": (with_table(R1_ROW, R2_FULL).replace("## QA の方向性", "## 要件と作り方\n" + OTHER_TABLE + "\n\n## QA の方向性", 1),
                       "「## 要件と作り方」の節が 2 つある"),
}


@pytest.mark.parametrize("how", SECTION_LINES)
def test_lint_rejects_a_line_in_the_method_section_that_is_not_the_table_or_a_relaxed_proposal(repo, how):
    spec, word = SECTION_LINES[how]
    r = lint(repo, spec)
    assert r.returncode == 1 and word in r.stdout, r.stdout


def test_lint_reports_a_missing_method_section_when_a_comment_opened_in_the_how_section_wraps_it(repo):
    spec = GOOD_SPEC.replace("canvas で描く。\n", "canvas で描く。\n<!--\n", 1).replace("## QA の方向性\n", "## QA の方向性\n-->\n", 1)
    r = lint(repo, spec)
    assert r.returncode == 1 and "「## 要件と作り方」の節が無い" in r.stdout, r.stdout


def test_lint_reads_only_the_real_method_table_when_a_commented_copy_of_the_heading_comes_first(repo):
    copy = "<!--\n## 要件と作り方\n" + OTHER_TABLE + "\n-->\n"
    r = lint(repo, GOOD_SPEC.replace("canvas で描く。\n", "canvas で描く。\n" + copy, 1))
    assert r.returncode == 0 and "R9" not in r.stdout and "節が 2 つ" not in r.stdout, r.stdout


def test_lint_reads_a_method_table_in_the_other_forms_gfm_reads_as_the_same_table(repo):
    section = "\n".join([
        "## 要件と作り方",
        "<!-- 1 行のコメント -->",
        "<!--",
        "| R9 | 複数行のコメントの中の行は読まない | 全部 |",
        "-->",
        "|要件|作り方|満たすか|",
        "|:---|:---:|---:|",
        "R1 | 先頭と末尾の縦棒の無い行で、`a \\\\| b` の縦棒は前の `\\` で区切らない | 全部",
        "| R2 | `x \\| y` の判定 | " + PARTIAL + " |",
        "",
        RELAXED,
        "",
        "",
    ])
    r = lint(repo, GOOD_SPEC.replace(TABLE, section))
    assert r.returncode == 0 and any("NOTE" in x and "Enter 以外のキーでは再開できない" in x for x in r.stdout.splitlines()), r.stdout


def test_lint_requires_a_relaxed_proposal_for_a_partial_requirement(repo):
    r = lint(repo, with_table(R1_ROW, partial_row()))
    assert r.returncode == 1 and "緩めた案" in r.stdout and "R2" in r.stdout, r.stdout
    r = lint(repo, with_table(R1_ROW, partial_row(), tail="- 緩めた案: R2（再開は Enter だけに緩める。得るもの: 画面が減る）"))
    assert r.returncode == 1 and "緩めた案" in r.stdout, r.stdout  # 失うものが無い
    r = lint(repo, with_table(R1_ROW, partial_row(), tail=RELAXED.replace("R2（", "R9（")))
    assert r.returncode == 1 and "R9" in r.stdout, r.stdout
    assert lint(repo, with_table(R1_ROW, partial_row(), tail=RELAXED)).returncode == 0


def test_lint_does_not_require_a_relaxed_proposal_when_every_requirement_is_fully_met(repo):
    assert lint(repo, with_table(R1_ROW, R2_FULL, tail=RELAXED)).returncode == 0
    r = lint(repo, with_table(R1_ROW, R2_FULL))
    assert r.returncode == 0 and "緩めた案" not in r.stdout, r.stdout


def test_lint_and_approve_print_a_note_with_the_unmet_point_and_the_relaxed_proposal(repo):
    spec = with_table(R1_ROW, partial_row(), tail=RELAXED)
    r = lint(repo, spec)
    assert r.returncode == 0, r.stdout
    note = next(line for line in r.stdout.splitlines() if "NOTE" in line and "R2" in line and "一部" in line)
    assert "Enter 以外のキーでは再開できない" in note and "再開は Enter だけに緩める" in note, r.stdout
    assert "キー設定の画面が要らない" in note and "別のキーで再開できない" in note, r.stdout
    d = init_spec(repo)
    (d / "spec.md").write_text(spec, encoding="utf-8")
    user_says(repo)
    r = run(repo, "approve", str(d), "--by", "OK")
    assert r.returncode == 0, r.stdout + r.stderr
    assert any("NOTE" in line and "R2" in line and "Enter 以外のキーでは再開できない" in line and "再開は Enter だけに緩める" in line
               for line in r.stdout.splitlines()), r.stdout


def test_lint_prints_no_method_note_when_every_requirement_is_fully_met(repo):
    r = lint(repo, with_table(R1_ROW, R2_FULL))
    assert "一部" not in r.stdout, r.stdout


def test_a_full_scope_without_deploy_stages_may_leave_the_qa_and_rollback_rows_empty(repo):
    rows = {"QA の環境": "", "ロールバック": ""}
    assert lint(repo, scoped(FULL, **rows)).returncode == 0
    r = lint(repo, scoped(FULL, **rows, **{"デプロイの起動": ""}))
    assert r.returncode == 1 and "デプロイの起動" in r.stdout  # デプロイの失敗を拾うので、起動は要る
    r = lint(repo, with_r2(scoped(FULL, **rows), "デプロイ後", "- 手元でできない理由: R2（x）"))
    assert r.returncode == 1 and "ロールバック" in r.stdout


# --- check ---

def test_check_requires_the_output_of_a_real_run(repo):
    d = approve(repo, scoped("PR まで"))
    make_done(repo, d)
    (d / "evidence" / "R1.txt").unlink()
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "evidence/R1" in r.stdout


def test_check_requires_the_command_line_in_a_real_run_output(repo):
    d = approve(repo, scoped("PR まで"))
    make_done(repo, d)
    (d / "evidence" / "R1.txt").write_text("ran and saw the expected output\n", encoding="utf-8")
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "R1" in r.stdout and "$ " in r.stdout


def test_a_real_run_output_from_before_a_reapproval_is_refused(repo):
    d = approve(repo, scoped("PR まで"))
    make_done(repo, d)
    assert run(repo, "done", str(d)).returncode == 0
    user_says(repo)
    assert run(repo, "approve", str(d), "--by", "直して").returncode == 0
    (repo / "fix.js").write_text("y\n", encoding="utf-8")
    hand_off(repo, d)
    assert run(repo, "review", str(d), "--high", "none").returncode == 0  # 評価役が R1 の出力を書き直さなかった
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "R1" in r.stdout and "commit" in r.stdout


def test_a_real_run_output_from_a_failed_round_is_refused(repo):
    d = approve(repo, scoped("PR まで"))
    make_done(repo, d)
    assert run(repo, "review", str(d), "--high", "R1").returncode == 0
    assert run(repo, "review", str(d), "--high", "none").returncode == 0  # main の回し直しで閉じたが、出力を書き直していない
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "R1" in r.stdout
    real_run(repo, d, "R1")
    real_run(repo, d, "R2")
    assert run(repo, "check", str(d)).returncode == 0


def commit_after_review(repo, *paths, message="after review"):
    """評価役が返った後の commit（パス指定）。新しい HEAD の sha を返す。"""
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
    subprocess.run([*git, "add", "-f", "--", *paths], cwd=repo, check=True)
    subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", message], cwd=repo, check=True)
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()


def evidence_head(d, rid, commit):
    """R<n> の証拠の頭の `- commit:` を書き直す（評価役が渡された値を頭に書いた形）。"""
    time.sleep(0.02)
    (d / "evidence" / f"{rid}.txt").write_text(f"- commit: {commit}\n$ node core.test.js\n{rid}: ran and saw the expected output\n",
                                               encoding="utf-8")


def reviewed_spec(repo):
    d = approve(repo, scoped("PR まで"))
    make_done(repo, d)
    assert run(repo, "check", str(d)).returncode == 0  # 巡の tip を頭に書いた証拠は、今までどおり通る
    return d


def test_an_evidence_commit_that_differs_from_the_round_tip_only_inside_the_spec_places_is_counted(repo):
    d = reviewed_spec(repo)
    (d / "qa.md").write_text((d / "qa.md").read_text(encoding="utf-8") + "\n", encoding="utf-8")
    (repo / "docs" / "adr" / "2026-01-01-game.md").write_text("# ADR: canvas で描く\n\n- 直し方: 局所の継ぎ足し\n", encoding="utf-8")
    new = commit_after_review(repo, "docs/specs", "docs/adr")
    for rid in ("R1", "R2"):
        evidence_head(d, rid, new)
    r = run(repo, "check", str(d))
    assert r.returncode == 0, r.stdout + r.stderr


def test_an_evidence_commit_that_is_a_branch_name_on_a_spec_only_commit_is_counted(repo):
    d = reviewed_spec(repo)
    (d / "qa.md").write_text((d / "qa.md").read_text(encoding="utf-8") + "\n", encoding="utf-8")
    commit_after_review(repo, "docs/specs")
    subprocess.run(["git", "branch", "evidence-tip"], cwd=repo, check=True)
    for rid in ("R1", "R2"):
        evidence_head(d, rid, "evidence-tip")
    r = run(repo, "check", str(d))
    assert r.returncode == 0, r.stdout + r.stderr


def test_an_evidence_commit_that_changed_a_file_outside_the_spec_places_is_refused(repo):
    d = reviewed_spec(repo)
    (repo / "fix.js").write_text("changed after the review\n", encoding="utf-8")
    new = commit_after_review(repo, "fix.js", "docs/specs")
    for rid in ("R1", "R2"):
        evidence_head(d, rid, new)
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "評価役の巡の tip でない" in r.stdout


def test_an_evidence_commit_that_does_not_exist_is_refused(repo):
    d = reviewed_spec(repo)
    commit_after_review(repo, "docs/specs")
    for rid in ("R1", "R2"):
        evidence_head(d, rid, "deadbeef" * 5)
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "評価役の巡の tip でない" in r.stdout


def test_an_evidence_commit_in_the_shape_of_a_git_option_writes_no_file_and_is_refused(repo, tmp_path):
    d = reviewed_spec(repo)
    commit_after_review(repo, "docs/specs")
    out = tmp_path / "written-by-option.txt"
    for rid in ("R1", "R2"):
        evidence_head(d, rid, f"--output={out}")
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "評価役の巡の tip でない" in r.stdout
    assert not out.exists()


def test_check_does_not_take_an_empty_output(repo):
    d = approve(repo, scoped("PR まで"))
    make_done(repo, d)
    (d / "evidence" / "R1.txt").write_text("", encoding="utf-8")
    assert run(repo, "check", str(d)).returncode == 1


def test_check_requires_an_approved_reason_for_unverified(repo):
    d = approve(repo, scoped("PR まで"))
    make_done(repo, d)
    qa = (d / "qa.md").read_text(encoding="utf-8").replace(
        "| R2 | pass | cmd: playwright でEnterを押し盤面が空になった |", "| R2 | unverified | ブラウザの tool が無い |")
    (d / "qa.md").write_text(qa, encoding="utf-8")
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "unverified の承認" in r.stdout
    assert night(repo, "park", str(d), "--kind", "qa", "--op", "ブラウザで操作", "--reason", "tool が無い",
                 "--req", "R2").returncode == 0
    assert run(repo, "check", str(d)).returncode == 0  # 積んだ要件の unverified は通す（朝の報告に出る）


def test_a_full_scope_without_deploy_stages_is_done_at_the_deploy_without_a_qa(repo, gh):
    d = approve(repo, scoped(FULL))
    make_done(repo, d)
    gh.answers("pr view", [merged_pr(git_head(repo))])
    assert night(repo, "merged", str(d), "--pr", "7").returncode == 0
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "デプロイ" in r.stdout  # デプロイの失敗を拾うため、デプロイの成功は待つ
    gh.answers("run list", [deploy_ok()])
    assert night(repo, "await", str(d), "--kind", "deploy", "--interval", "0").returncode == 0
    assert run(repo, "check", str(d)).returncode == 0  # 要件が全部手元で確かめられたので、デプロイの後の QA を通らない


def test_a_deploy_stage_needs_an_output_written_after_the_deploy(repo, gh, tmp_path):
    d = approve(repo, with_r2(scoped(FULL), "デプロイ後", "- 手元でできない理由: R2（bot をローカルで起動できない）"))
    make_done(repo, d)
    gh.answers("pr view", [merged_pr(git_head(repo))])
    assert night(repo, "merged", str(d), "--pr", "7").returncode == 0
    gh.answers("run list", [deploy_ok()])
    assert night(repo, "await", str(d), "--kind", "deploy", "--interval", "0").returncode == 0
    time.sleep(0.02)
    ev = tmp_path / "qa.txt"
    ev.write_text("x\n", encoding="utf-8")
    assert night(repo, "qa", str(d), "--evidence", str(ev), "--smoke", "pass").returncode == 0
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "evidence/R2" in r.stdout  # R2 の出力はデプロイの前のもの
    (d / "evidence" / "R2.txt").write_text("- commit: m1\n- 結果: Confirmed\n$ post #bot-test\nposted to #bot-test after the deploy\n",
                                           encoding="utf-8")
    assert run(repo, "check", str(d)).returncode == 0


# --- 観点ごとの記録 ---

def test_lens_records_counts_and_the_report_shows_them(repo):
    d = approve(repo, scoped("PR まで"))
    r = night(repo, "lens", str(d), "--name", "IaC の初回の apply", "--found", "3", "--reproduced", "2", "--fixed", "2")
    assert r.returncode == 0, r.stderr
    assert state(d)["lenses"][-1] == {"name": "IaC の初回の apply", "found": 3, "reproduced": 2, "fixed": 2,
                                      "at": state(d)["lenses"][-1]["at"]}
    make_done(repo, d)
    assert "IaC の初回の apply" in night(repo, "report", str(d)).stdout


def test_lens_rejects_counts_that_do_not_add_up(repo):
    d = approve(repo, scoped("PR まで"))
    assert night(repo, "lens", str(d), "--name", "x", "--found", "1", "--reproduced", "2", "--fixed", "0").returncode != 0


# --- 検査の時点で分ける・デプロイの記録・宣言の行・承認の正本 ---

DEPLOYED_R2 = ("デプロイ後", "- 手元でできない理由: R2（bot をローカルで起動できない）")


def set_r2(d, result, evidence):
    qa = (d / "qa.md").read_text(encoding="utf-8").replace(
        "| R2 | pass | cmd: playwright でEnterを押し盤面が空になった |", f"| R2 | {result} | {evidence} |")
    (d / "qa.md").write_text(qa, encoding="utf-8")


def test_the_pr_check_takes_a_deploy_stage_that_waits_for_the_deploy(repo):
    d = approve(repo, with_r2(scoped(FULL), *DEPLOYED_R2))
    make_done(repo, d)
    set_r2(d, "unverified", "デプロイ後に確かめる")
    r = run(repo, "check", str(d), "--stage", "pr")
    assert r.returncode == 0, r.stdout  # 承認の行も park も無くても、PR の前はデプロイ後の要件を待つ


def test_the_pr_check_refuses_a_deploy_stage_marked_pass_before_the_deploy(repo):
    d = approve(repo, with_r2(scoped(FULL), *DEPLOYED_R2))
    make_done(repo, d)
    (d / "evidence" / "R2.txt").write_text("- commit: x\n- 結果: Confirmed\n$ run\nlocal\n", encoding="utf-8")
    r = run(repo, "check", str(d), "--stage", "pr")
    assert r.returncode == 1 and "R2" in r.stdout


def test_a_deploy_stage_pass_without_a_deploy_record_is_refused(repo, gh):
    d = approve(repo, with_r2(scoped(FULL), *DEPLOYED_R2))
    make_done(repo, d)
    (d / "evidence" / "R2.txt").write_text("- commit: m1\n- 結果: Confirmed\n$ run\nlocal\n", encoding="utf-8")
    gh.answers("pr view", [merged_pr(git_head(repo))])
    assert night(repo, "merged", str(d), "--pr", "7").returncode == 0
    assert night(repo, "park", str(d), "--kind", "deploy", "--op", "deploy", "--reason", "範囲の外").returncode == 0
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "R2" in r.stdout and "デプロイ" in r.stdout


@pytest.mark.parametrize("body", ["- commit: m1\n- 結果: Inconclusive\n$ curl x\nok\n", "- commit: zz\n- 結果: Confirmed\n$ curl x\nok\n",
                                  "posted\n",
                                  "- commit: m1\n- 結果: Inconclusive\n$ curl x\n観察 2:\n- 結果: Confirmed\n",  # 頭の外の宣言
                                  "- commit: m1\n- 結果: Confirmed\n- 結果: Inconclusive\n$ curl x\nok\n",  # 宣言が 2 本
                                  "$ curl x\n- commit: m1\n- 結果: Confirmed\nok\n",  # 頭に無い
                                  "- commit: m1\n- 結果: Confirmed\nposted to #bot-test\n"])  # 実行したコマンドの行が無い
def test_a_deploy_stage_pass_needs_the_declared_commit_and_confirmed(repo, gh, tmp_path, body):
    d = approve(repo, with_r2(scoped(FULL), *DEPLOYED_R2))
    make_done(repo, d)
    gh.answers("pr view", [merged_pr(git_head(repo))])
    assert night(repo, "merged", str(d), "--pr", "7").returncode == 0
    gh.answers("run list", [deploy_ok()])
    assert night(repo, "await", str(d), "--kind", "deploy", "--interval", "0").returncode == 0
    time.sleep(0.02)
    ev = tmp_path / "qa.txt"
    ev.write_text("x\n", encoding="utf-8")
    assert night(repo, "qa", str(d), "--evidence", str(ev), "--smoke", "pass").returncode == 0
    (d / "evidence").mkdir(exist_ok=True)
    (d / "evidence" / "R2.txt").write_text(body, encoding="utf-8")
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "R2" in r.stdout


def test_lint_requires_an_approval_line_for_unverified_in_the_criteria(repo):
    text = scoped(FULL).replace("| 再開後に盤面が空になる |", "| unverified（CI で確かめる） |")
    r = lint(repo, text)
    assert r.returncode == 1 and "unverified の承認" in r.stdout
    approved = text.replace("| unverified（CI で確かめる） |", "| unverified（CI で確かめる） |\n\n- unverified の承認: R2（CI で確かめる）")
    r = lint(repo, approved)
    assert r.returncode == 0, r.stdout


def test_lint_requires_an_approval_for_a_deploy_stage_that_the_scope_never_reaches(repo):
    r = lint(repo, with_r2(scoped("マージまで"), *DEPLOYED_R2))
    assert r.returncode == 1 and "unverified の承認" in r.stdout


def test_a_full_scope_without_deploy_stages_still_needs_the_write_target(repo):
    r = lint(repo, scoped(FULL, **{"QA の書き込み先": ""}))
    assert r.returncode == 1 and "QA の書き込み先" in r.stdout


def test_an_old_spec_without_the_stage_column_keeps_the_old_unverified_rule(repo):
    import autopilot
    d = approve(repo, scoped("PR まで"))
    make_done(repo, d)
    spec = (d / "spec.md").read_text(encoding="utf-8")
    old = spec.replace("| 要件 | 段 | 確かめ方 | 合格基準 |", "| 要件 | 確かめ方 | 合格基準 |").replace("|---|---|---|---|", "|---|---|---|")
    old = old.replace("| R1 | 手元で実物 |", "| R1 |").replace("| R2 | 手元で実物 |", "| R2 |")
    (d / "spec.md").write_text(old, encoding="utf-8")
    s = state(d)
    s["spec_sha256"] = autopilot.sha(d)
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")
    set_r2(d, "unverified", "ブラウザの tool が無い")
    r = run(repo, "check", str(d))
    assert r.returncode == 0, r.stdout  # 承認したときの規則（理由つきの unverified は通る）のまま


def test_ran_stays_linear_on_command_lines_without_output():
    """Stop hook の時間の上限（30 秒）に収める。`$ ` の行だけが続く形で二乗にならない。"""
    import stages
    text = "- commit: x\n" + "$ a\n" * 20000
    start = time.process_time()  # 壁時計は負荷で揺れるので、このプロセスの CPU 時間で測る
    assert stages.ran(text) is False
    assert time.process_time() - start < 2
    assert stages.ran(text + "ok\n") is True


def test_head_rows_stay_linear_on_a_long_run_of_spaces_in_a_value():
    import stages
    text = "- commit: x" + " " * 200000 + "y\n$ a\nok\n"
    start = time.process_time()
    assert stages.head_rows(text) == [("commit", "x" + " " * 200000 + "y")]
    assert time.process_time() - start < 2
    assert stages.head_rows("- 結果:  Confirmed \t\n- commit:abc\nx\n- z: 1\n") == [("結果", "Confirmed"), ("commit", "abc")]


# --- 証拠の commit を git で照合するときの縁（T3） ---

def git_calls(monkeypatch, stages, answer):
    """stages が呼ぶ git を代役にし、呼ばれた引数を集める。answer(args) が CompletedProcess か例外を返す。"""
    calls = []

    def fake(args, **kw):
        calls.append(args)
        out = answer(args)
        if isinstance(out, Exception):
            raise out
        return out

    monkeypatch.setattr(stages.subprocess, "run", fake)
    return calls


def done(code, out=""):
    return subprocess.CompletedProcess([], code, stdout=out, stderr="")


def rounds(*shas):
    return [{"at": 1.0 + i, "sha": s, "high": []} for i, s in enumerate(shas)]


def test_a_git_timeout_drops_the_evidence_without_trying_the_older_rounds(monkeypatch):
    import stages
    calls = git_calls(monkeypatch, stages, lambda args: subprocess.TimeoutExpired(args, 5))
    text = "- commit: feedface\n$ a\nok\n"
    assert stages.checked_in_review(text, 10.0, "R1", rounds("a" * 40, "b" * 40, "c" * 40), 0, ".") is False
    assert len(calls) == 1


def test_a_round_without_a_sha_is_skipped_and_an_older_round_is_still_tried(monkeypatch):
    import stages
    old, resolved = "a" * 40, "d" * 40
    reviews = rounds(old) + [{"at": 5.0, "high": []}, {"at": 6.0, "sha": None, "high": []}]

    def answer(args):
        return done(0, resolved + "\n") if args[1] == "rev-parse" else done(0)

    calls = git_calls(monkeypatch, stages, answer)
    assert stages.checked_in_review("- commit: feedface\n$ a\nok\n", 10.0, "R1", reviews, 0, ".") is True
    assert [c[1] for c in calls] == ["rev-parse", "diff"] and calls[1][3:] == [*stages.GATE_DIFF, resolved, old, "--", *__import__("carry").OUTSIDE]


@pytest.mark.parametrize("out", ["--output=x", "abc1234", "a" * 40 + "\n" + "b" * 40, ""])
def test_a_rev_parse_output_that_is_not_one_full_sha_is_never_passed_to_diff(monkeypatch, out):
    import stages
    calls = git_calls(monkeypatch, stages, lambda args: done(0, out + "\n"))
    assert stages.checked_in_review("- commit: feedface\n$ a\nok\n", 10.0, "R1", rounds("a" * 40), 0, ".") is False
    assert all(c[1] == "rev-parse" for c in calls)
