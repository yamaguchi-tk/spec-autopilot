"""目的の spec の子の区切りのメモ（親の spec のディレクトリの handoff.md）を、status が知らせることを確かめる。"""
import sys

from test_autopilot import PLUGIN

sys.path.insert(0, str(PLUGIN / "scripts"))
import goal  # noqa: E402


def child(tmp_path, parent_line="- 親 spec: 2026-01-01-parent"):
    (tmp_path / "2026-01-01-parent").mkdir()
    d = tmp_path / "2026-01-02-child"
    d.mkdir()
    (d / "spec.md").write_text(f"# c\n\n## 制約\n\n{parent_line}\n", encoding="utf-8")
    return d


def test_status_line_points_to_the_memo_when_it_exists(tmp_path):
    d = child(tmp_path)
    memo = tmp_path / "2026-01-01-parent" / "handoff.md"
    memo.write_text("- 次: status の残りから\n", encoding="utf-8")
    assert goal.handoff_lines(d) == [f"引き継ぎのメモ: {memo}（読んでから続ける）"]


def test_no_line_without_the_memo(tmp_path):
    assert goal.handoff_lines(child(tmp_path)) == []


def test_no_line_without_a_parent(tmp_path):
    assert goal.handoff_lines(child(tmp_path, "- playbook: feature")) == []


def test_no_line_when_spec_is_missing(tmp_path):
    assert goal.handoff_lines(tmp_path) == []
