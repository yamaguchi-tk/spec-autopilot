"""tasks.md・qa.md のコメントの読み方: 行の頭から始まり行の終わりで閉じるコメント（複数行も）だけを外す。
行の途中にある 1 行のコメントは外さず、タスクの行・結果の行の形をそのまま check と同じに読む（Issue 182 の評価役の指摘）。"""
import subprocess
import sys

import pytest

from test_autopilot import PLUGIN, implementer_ran, repo  # noqa: F401
from test_overnight import GIT, full_spec, night

sys.path.insert(0, str(PLUGIN / "scripts"))
import morning  # noqa: E402
import overnight  # noqa: E402

TASK_CASES = [
    # 入力, checked_tasks の (checked, 未了の数), task_rows
    ("<!-- 例 -->- [x] T1: 例 [R1, R2]\n- [ ] T1: 規則 [R1, R2]\n", (set(), 1), {"T1": ["R1", "R2"]}),
    ("- [x] T1: a [R1] <!-- メモ -->\n", (set(), 0), {}),
    ("<!-- - [x] T2: 例 [R9] -->\n- [ ] T2: b [R2]\n", (set(), 1), {"T2": ["R2"]}),
    ("- [x] T1: a [R1]\n- [ ] T2: b [R2, R3]\n", ({"T1"}, 1), {"T1": ["R1"], "T2": ["R2", "R3"]}),
    ("<!--\n- [x] T9: 例 [R9]\n-->\n  <!-- 例 -->  \n- [x] T1: a [R1]\n", ({"T1"}, 0), {"T1": ["R1"]}),
]


@pytest.mark.parametrize("text,checked,rows", TASK_CASES, ids=["comment_then_checked_task_on_the_same_line", "trailing_one_line_comment",
                                                                 "whole_line_comment", "no_comment", "multiline_and_indented_whole_line_comment"])
def test_tasks_md_comment_rows_are_read_as_before(tmp_path, text, checked, rows):
    (tmp_path / "tasks.md").write_text(text, encoding="utf-8")
    assert overnight.checked_tasks(tmp_path) == checked
    assert morning.task_rows(tmp_path) == rows


def test_qa_md_row_with_a_trailing_one_line_comment_is_not_a_result_row(tmp_path):
    (tmp_path / "qa.md").write_text("| R1 | fail | x |\n| R1 | pass | y | <!-- メモ -->\n", encoding="utf-8")
    assert morning._qa_rows(tmp_path) == {"R1": ("fail", "x")}


def test_qa_md_rows_around_whole_line_and_multiline_comments_are_read(tmp_path):
    (tmp_path / "qa.md").write_text("<!-- 結果は pass / fail -->\n| R1 | pass | y |\n<!--\n| R2 | pass | 例 |\n-->\n", encoding="utf-8")
    assert morning._qa_rows(tmp_path) == {"R1": ("pass", "y")}


def test_handoff_stops_when_a_one_line_comment_is_glued_to_a_checked_example_before_the_task(repo):
    d = full_spec(repo)
    (d / "tasks.md").write_text("- [ ] T1: 規則 [R1, R2]\n", encoding="utf-8")
    subprocess.run([*GIT, "commit", "-q", "--allow-empty", "-m", "base"], cwd=repo, check=True)
    assert night(repo, "dispatch", str(d), "--task", "T1").returncode == 0
    implementer_ran()
    (repo / "core.js").write_text("x\n", encoding="utf-8")
    subprocess.run([*GIT, "add", "core.js"], cwd=repo, check=True)
    subprocess.run([*GIT, "commit", "-q", "-m", "impl"], cwd=repo, check=True)
    (d / "tasks.md").write_text("<!-- 例 -->- [x] T1: 例 [R1, R2]\n- [ ] T1: 規則 [R1, R2]\n", encoding="utf-8")
    r = night(repo, "handoff", str(d), "--task", "T1")
    assert r.returncode == 1 and "T1 が tasks.md で [x] になっていない" in r.stdout
