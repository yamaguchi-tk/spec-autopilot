"""docs/specs/2026-12-12-run-report の受入テスト（R1〜R5）。

R1: done・block・merged の行は state.json の approved_at を持つ。
R2〜R5: `autopilot.py runs` が runs.jsonl から spec ごとの分数・予算超え・block を数える。
runs.jsonl は SPEC_AUTOPILOT_HOME の下に直接書く（tmp。手本は test_min_runlog.py と test_min_fixtures.py）。
"""
import json
import os
import re
import subprocess
import time
from pathlib import Path

from test_min_fixtures import approved, edit_state, green, out, repo, run, runs, state  # noqa: F401（repo は fixture）

WORDS = ["alpha", "bravo", "charlie", "delta", "echo", "foxtrot", "golf", "hotel"]
BASE = 1_700_000_000.0


def nm(i):
    return f"2026-12-01-{WORDS[i]}"


def add_spec(root, name, budget="30", where=None):
    """docs/specs/<name>/spec.md を書く（commit しない）。budget が None なら予算の行を書かない。"""
    d = Path(where or root) / "docs" / "specs" / name
    d.mkdir(parents=True, exist_ok=True)
    line = f"- 予算: {budget} 分\n" if budget is not None else ""
    (d / "spec.md").write_text(f"# {name}\n\n## 制約\n{line}- 大きさ: M\n", encoding="utf-8")


def row(spec, kind, minutes, approved_at, root, version="0.2.0", **extra):
    r = {"kind": kind, "at": approved_at + minutes * 60, "spec": spec, "repo": str(Path(root).resolve()),
         "version": version, "active_min": minutes, "approved_at": approved_at}
    r.update(extra)
    return r


def write(*items):
    """runs.jsonl に追記する。dict は JSON の 1 行に、str はそのまま 1 行にする。"""
    f = Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "runs.jsonl"
    f.parent.mkdir(parents=True, exist_ok=True)
    with f.open("a", encoding="utf-8") as fh:
        for x in items:
            fh.write((x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)) + "\n")


def report(root, *args):
    r = run(root, "runs", *args)
    assert r.returncode == 0, out(r)
    return r.stdout


def line_of(text, name):
    lines = [x for x in text.splitlines() if name in x]
    assert len(lines) == 1, f"{name} の行が 1 行でない: {lines!r}\n{text}"
    return lines[0]


def has(line, name, n):
    """name を除いた行に、整数 n（n か n.0）が単独の数として入っているか。"""
    return re.search(rf"(?<![\d.]){n}(?:\.0)?(?![\d.])", line.replace(name, "")) is not None


def five(root, minutes, budget="30"):
    """spec 5 本（承認の早い順に alpha から）。それぞれ done の行 1 本と予算の行を持つ。"""
    for i, m in enumerate(minutes):
        add_spec(root, nm(i), budget)
        write(row(nm(i), "done", m, BASE + i * 1000, root))
    return [nm(i) for i in range(len(minutes))]


# ---- R1 ----

def test_r1_done_row_has_the_approved_at_of_state_json(repo):
    d = green(repo)
    rows = runs("done")
    assert len(rows) == 1 and isinstance(rows[0]["approved_at"], float)
    assert rows[0]["approved_at"] == state(d)["approved_at"]


def test_r1_block_row_written_by_the_block_command_has_the_approved_at_of_state_json(repo):
    d = approved(repo)
    edit_state(d, approved_at=time.time() - 600)
    assert run(repo, "block", str(d), "--reason", "R1 を満たす方法が無い").returncode == 0
    rows = runs("block")
    assert len(rows) == 1 and rows[0]["approved_at"] == state(d)["approved_at"]


def test_r1_block_row_written_by_the_second_high_review_has_the_approved_at_of_state_json(repo):
    d = approved(repo)
    run(repo, "review", str(d), "--high", "1")
    run(repo, "review", str(d), "--high", "3")
    rows = runs("block")
    assert len(rows) == 1 and rows[0]["approved_at"] == state(d)["approved_at"]


def test_r1_merged_row_has_the_approved_at_of_state_json(repo):
    d = green(repo)
    r = run(repo, "merge", str(d))
    assert r.returncode == 0, out(r)
    rows = runs("merged")
    assert len(rows) == 1 and rows[0]["approved_at"] == state(d)["approved_at"]


# ---- R2 ----

def test_r2_reads_version_0_2_0_and_0_10_0_and_skips_0_1_55(repo):
    for i, v in enumerate(["0.1.55", "0.2.0", "0.10.0"]):
        add_spec(repo, nm(i))
        write(row(nm(i), "done", 10, BASE + i, repo, version=v))
    text = report(repo)
    assert nm(0) not in text
    assert nm(1) in text and nm(2) in text


def test_r2_skips_rows_without_approved_at(repo):
    add_spec(repo, nm(0))
    add_spec(repo, nm(1))
    old = row(nm(0), "done", 10, BASE, repo)
    del old["approved_at"]
    write(old, row(nm(1), "done", 10, BASE, repo))
    text = report(repo)
    assert nm(0) not in text and nm(1) in text


def test_r2_reads_only_done_and_block_rows(repo):
    for i in range(3):
        add_spec(repo, nm(i))
    write(row(nm(0), "merged", 10, BASE, repo), row(nm(1), "done", 10, BASE, repo), row(nm(2), "block", 10, BASE, repo, reason="x"))
    text = report(repo)
    assert nm(0) not in text and nm(1) in text and nm(2) in text


def test_r2_reads_rows_whose_repo_is_the_root_or_under_it_and_skips_the_others(repo, tmp_path):
    under = repo / ".claude" / "worktrees" / "w1"
    sibling = Path(str(repo.resolve()) + "-other")  # root の名前で始まるが、下ではない
    elsewhere = tmp_path / "elsewhere"
    for i in range(4):
        add_spec(repo, nm(i))
    write(row(nm(0), "done", 10, BASE, repo), row(nm(1), "done", 10, BASE, under),
          row(nm(2), "done", 10, BASE, sibling), row(nm(3), "done", 10, BASE, elsewhere))
    text = report(repo)
    assert nm(0) in text and nm(1) in text
    assert nm(2) not in text and nm(3) not in text


def test_r2_reads_the_root_rows_when_run_from_a_linked_worktree(repo, tmp_path):
    wt = tmp_path / "linked"
    subprocess.run(["git", "worktree", "add", "-q", "-b", "wt", str(wt)], cwd=repo, check=True)
    add_spec(repo, nm(0))
    write(row(nm(0), "done", 10, BASE, repo))
    r = run(wt, "runs")
    assert r.returncode == 0, out(r)
    assert nm(0) in r.stdout


def test_r2_skips_lines_that_are_not_json_objects_and_prints_how_many(repo):
    add_spec(repo, nm(0))
    write("これは JSON ではない", row(nm(0), "done", 10, BASE, repo), "[1, 2, 3]")
    text = report(repo)
    assert nm(0) in text
    skipped = [x for x in text.splitlines() if "飛ばし" in x]
    assert skipped and re.search(r"(?<![\d.])2(?![\d.])", skipped[0])


def test_r2_says_runs_jsonl_is_missing_and_exits_0(repo):
    r = run(repo, "runs")
    assert r.returncode == 0, out(r)
    assert "無い" in r.stdout and "runs.jsonl" in r.stdout


# ---- R3 ----

def test_r3_takes_the_earliest_row_per_approval_and_adds_the_approvals(repo):
    add_spec(repo, nm(0), "200")
    first, second = BASE, BASE + 5000
    # ファイルの順は時刻の順でない。承認ごとに、at の最も早い行だけを取る
    write(row(nm(0), "done", 25, second, repo),
          row(nm(0), "done", 20, second, repo),
          row(nm(0), "block", 10, first, repo, reason="一度目の理由"))
    line = line_of(report(repo), nm(0))
    assert has(line, nm(0), 30)
    assert not has(line, nm(0), 55) and not has(line, nm(0), 45)


def test_r3_does_not_add_a_block_row_written_after_done_to_the_minutes_but_counts_it_as_a_block(repo):
    add_spec(repo, nm(0), "200")
    write(row(nm(0), "done", 20, BASE, repo),
          row(nm(0), "block", 80, BASE, repo, at=BASE + 20 * 60 + 5, reason="done の後の理由"))
    text = report(repo)
    line = line_of(text, nm(0))
    assert has(line, nm(0), 20) and not has(line, nm(0), 100) and not has(line, nm(0), 80)
    assert "done の後の理由" in line


def test_r3_does_not_add_a_later_done_row_of_the_same_approval_after_a_block(repo):
    add_spec(repo, nm(0), "200")
    write(row(nm(0), "block", 12, BASE, repo, reason="止まった"), row(nm(0), "done", 50, BASE, repo))
    line = line_of(report(repo), nm(0))
    assert has(line, nm(0), 12) and not has(line, nm(0), 62)


# ---- R4 ----

def test_r4_lists_specs_in_the_order_of_the_first_approval_one_line_each_with_minutes_budget_and_over(repo):
    for i in range(3):
        add_spec(repo, nm(i), budget=str(30 + i))
    # 承認の順（charlie → alpha → bravo）は名前の順と食い違わせる
    write(row(nm(2), "done", 40, BASE + 100, repo), row(nm(0), "done", 33, BASE + 200, repo), row(nm(1), "done", 20, BASE + 300, repo))
    text = report(repo)
    assert text.index(nm(2)) < text.index(nm(0)) < text.index(nm(1))
    over, within = line_of(text, nm(2)), line_of(text, nm(1))
    assert has(over, nm(2), 40) and has(over, nm(2), 32) and "予算超え" in over
    assert has(within, nm(1), 20) and has(within, nm(1), 31) and "予算超え" not in within


def test_r4_prints_the_reasons_of_the_block_rows_of_the_spec(repo):
    add_spec(repo, nm(0))
    write(row(nm(0), "block", 5, BASE, repo, reason="理由その一"),
          row(nm(0), "block", 7, BASE + 1000, repo, reason="理由その二"),
          row(nm(0), "done", 9, BASE + 1000, repo))
    line = line_of(report(repo), nm(0))
    assert "理由その一" in line and "理由その二" in line
    assert re.search(r"block 2(?!\d)", line)


def test_r4_reads_the_budget_from_the_spec_of_the_repo_field_before_the_root(repo):
    wt = repo / ".claude" / "worktrees" / "w1"
    add_spec(repo, nm(0), "90")
    add_spec(repo, nm(0), "20", where=wt)
    write(row(nm(0), "done", 50, BASE, wt))
    line = line_of(report(repo), nm(0))
    assert has(line, nm(0), 20) and not has(line, nm(0), 90) and "予算超え" in line


def test_r4_falls_back_to_the_spec_of_the_root_when_the_worktree_is_gone(repo):
    gone = repo / ".claude" / "worktrees" / "gone"
    add_spec(repo, nm(0), "30")
    write(row(nm(0), "done", 40, BASE, gone))
    line = line_of(report(repo), nm(0))
    assert has(line, nm(0), 30) and "予算超え" in line


def test_r4_marks_a_spec_without_a_budget_line_and_does_not_judge_it(repo):
    add_spec(repo, nm(0), None)
    write(row(nm(0), "done", 500, BASE, repo))
    text = report(repo)
    assert "予算なし" in line_of(text, nm(0))
    assert "予算超え 0 / 0（判定できない 1）" in text


def test_r4_marks_a_spec_whose_spec_md_cannot_be_read_and_does_not_judge_it(repo):
    write(row(nm(0), "done", 500, BASE, repo))
    text = report(repo)
    assert "spec を読めない" in line_of(text, nm(0))
    assert "予算超え 0 / 0（判定できない 1）" in text


def test_r4_lists_specs_until_n_budgeted_ones_are_found_and_stops_there(repo):
    add_spec(repo, nm(0), None)
    write(row(nm(0), "done", 10, BASE, repo))
    for i in range(1, 6):
        add_spec(repo, nm(i), "30")
        write(row(nm(i), "done", 40, BASE + i * 1000, repo))
    text = report(repo, "--first", "3")
    for i in range(4):  # 予算なしの 1 本は並べるが数えない。判定できた 3 本は bravo〜delta
        assert nm(i) in text
    assert nm(4) not in text and nm(5) not in text
    assert "予算超え 3 / 3（判定できない 1）" in text


# ---- R5 ----

def test_r5_prints_the_defect_line_when_5_are_judged_and_3_are_over(repo):
    five(repo, [40, 40, 40, 10, 10])
    text = report(repo)
    assert "予算超え 3 / 5（判定できない 0）" in text
    assert "`/autopilot` の欠陥として直す" in text
    assert "まだ 5 本に届かない" not in text


def test_r5_does_not_print_the_defect_line_when_2_of_5_are_over(repo):
    five(repo, [40, 40, 10, 10, 10])
    text = report(repo)
    assert "予算超え 2 / 5（判定できない 0）" in text
    assert "欠陥として直す" not in text and "まだ 5 本に届かない" not in text


def test_r5_says_not_yet_when_4_are_judged_even_if_3_are_over(repo):
    names = five(repo, [40, 40, 40, 10])
    add_spec(repo, nm(4), None)  # 予算なしは判定できない
    write(row(nm(4), "done", 99, BASE + 4000, repo))
    text = report(repo)
    assert len(names) == 4
    assert "予算超え 3 / 4（判定できない 1）" in text
    assert "まだ 5 本に届かない" in text
    assert "欠陥として直す" not in text


def test_r5_prints_the_defect_line_only_for_first_5(repo):
    five(repo, [40, 40, 40, 10, 10])
    text = report(repo, "--first", "3")
    assert "予算超え 3 / 3（判定できない 0）" in text
    assert "欠陥として直す" not in text and "まだ 3 本に届かない" not in text


def test_r5_prints_the_median_of_the_judged_minutes_and_the_number_of_specs_with_a_block(repo):
    add_spec(repo, nm(5), None)  # 予算を判定できない spec。分数も block も数えない
    write(row(nm(5), "done", 999, BASE - 1000, repo), row(nm(5), "block", 1, BASE - 1000, repo, reason="数えない"))
    names = five(repo, [50, 10, 40, 20, 5], budget="100")  # 中央値は 20、平均は 25
    write(row(names[0], "block", 3, BASE, repo, at=BASE + 50 * 60 + 5, reason="止まった一"),  # done の後の block。分数に足さない
          row(names[3], "block", 4, BASE + 3000, repo, at=BASE + 3000 + 20 * 60 + 5, reason="止まった二"))
    text = report(repo)
    assert "予算超え 0 / 5（判定できない 1）" in text
    summary = [x for x in text.splitlines() if not any(n in x for n in WORDS) and not any(nm(i) in x for i in range(6))]
    median = [x for x in summary if "中央値" in x]
    assert median and has(median[0], "", 20) and not has(median[0], "", 25) and not has(median[0], "", 999)
    blocks = [x for x in summary if "block" in x]
    assert blocks and re.search(r"(?<![\d.])2(?![\d.])", blocks[0])
