"""docs/specs/2026-12-16-finish-without-nudges の 6 本目の PR の R1。Claude Code が読む frontmatter で、評価役の道具を確かめる。"""
from pathlib import Path

REVIEWER = Path(__file__).resolve().parents[1] / "agents" / "autopilot-reviewer.md"


def frontmatter():
    head = REVIEWER.read_text(encoding="utf-8").split("---\n")[1]
    return dict(line.split(": ", 1) for line in head.splitlines())


def test_r1_the_reviewer_inherits_the_tools_of_the_session():
    assert "tools" not in frontmatter()


def test_r1_only_editing_and_starting_agents_are_taken_away():
    assert sorted(x.strip() for x in frontmatter()["disallowedTools"].split(",")) == ["Agent", "Edit", "NotebookEdit", "Write"]
