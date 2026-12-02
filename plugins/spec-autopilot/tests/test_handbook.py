"""phase と段のファイルの対応（scripts/handbook.py）。status が出す `次に読む:` の行き先が、振り分け役の phase の表と同じかを確かめる。"""
import os
import re
import sys
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLUGIN / "scripts"))
import handbook  # noqa: E402

ROUTER = PLUGIN / "commands" / "autopilot.md"
STAGES = PLUGIN / "references" / "stages"
NO_REQ = "# t\n\n## 要件\n\n## 非目標\n- なし\n"
WITH_REQ = "# t\n\n## 要件\n- R1: 列を消す。\n\n## 非目標\n- なし\n"


def spec(tmp_path, text):
    (tmp_path / "spec.md").write_text(text, encoding="utf-8")
    return tmp_path


@pytest.mark.parametrize("phase,light,text,expected", [
    ("discovery", False, NO_REQ, "prepare-a.md"),
    ("discovery", False, WITH_REQ, "b-agree.md"),
    ("queued", False, WITH_REQ, "c-build.md"),
    ("building", False, WITH_REQ, "c-build.md"),
    ("queued", True, WITH_REQ, "light.md"),
    ("building", True, WITH_REQ, "light.md"),
    ("wait", False, WITH_REQ, "return.md"),
    ("blocked", False, WITH_REQ, "return.md"),
    ("wait", True, WITH_REQ, "return.md"),
    ("blocked", True, WITH_REQ, "return.md"),
    ("done", False, WITH_REQ, "c-after-done.md"),
    ("done", True, WITH_REQ, "c-after-done.md"),
])
def test_next_file_follows_phase_requirement_lines_and_light(tmp_path, phase, light, text, expected):
    d = spec(tmp_path, text)
    path = handbook.next_file(d, {"phase": phase, "light": light})
    assert path == STAGES / expected and path.is_file()
    assert handbook.next_line(d, {"phase": phase, "light": light}) == f"次に読む: {path}"


def test_unknown_phase_points_to_the_router(tmp_path):
    d = spec(tmp_path, WITH_REQ)
    assert handbook.next_file(d, {"phase": "parked"}) == ROUTER
    assert handbook.next_file(d, {}) == ROUTER


def test_requirement_line_inside_a_comment_or_another_section_does_not_count(tmp_path):
    d = spec(tmp_path, "# t\n\n## 要件\n<!-- - R1: 例 -->\n\n## 非目標\n- R1: ここは要件の節ではない\n")
    assert handbook.next_file(d, {"phase": "discovery"}) == STAGES / "prepare-a.md"


def test_discovery_without_spec_md_starts_from_the_prepare_stage(tmp_path):
    assert handbook.next_file(tmp_path, {"phase": "discovery"}) == STAGES / "prepare-a.md"


@pytest.mark.skipif(hasattr(os, "geteuid") and os.geteuid() == 0, reason="root は権限の誤りにならない")
def test_discovery_with_an_unreadable_spec_md_raises_instead_of_pointing_to_the_prepare_stage(tmp_path):
    d = spec(tmp_path, WITH_REQ)
    (d / "spec.md").chmod(0)
    try:
        with pytest.raises(PermissionError):
            handbook.next_file(d, {"phase": "discovery"})
    finally:
        (d / "spec.md").chmod(0o644)


def router_rows():
    rows = []
    for line in ROUTER.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip("|").split("|")]
        if line.startswith("|") and len(cells) == 2 and "references/stages/" in cells[1]:
            rows.append((cells[0], PLUGIN / re.search(r"references/stages/[\w-]+\.md", cells[1]).group(0)))
    return rows


def test_destinations_match_the_router_phase_table(tmp_path):
    rows = router_rows()
    assert len(rows) == 6
    seen = set()
    for cell, path in rows:
        phases = re.findall(r"discovery|queued|building|wait|blocked|done", cell)
        assert phases, cell
        light = "軽量フロー" in cell
        d = spec(tmp_path, NO_REQ if "まだ無い" in cell else WITH_REQ)
        for phase in phases:
            assert handbook.next_file(d, {"phase": phase, "light": light}) == path, (cell, phase)
            seen.add(phase)
    assert seen == {"discovery", "queued", "building", "wait", "blocked", "done"}


def test_follow_line_per_phase(tmp_path):
    d = spec(tmp_path, WITH_REQ)
    assert "C の手順" in handbook.follow(d, {"phase": "building"})
    assert "resume" in handbook.follow(d, {"phase": "wait", "wait": {"reason": "確認"}}) and "確認" in handbook.follow(d, {"phase": "wait", "wait": {"reason": "確認"}})
    assert "lineup.py next" in handbook.follow(d, {"phase": "queued"})
    assert "今は待つ: 先の spec" in handbook.follow(d, {"phase": "queued", "waiting_on": {"reason": "先の spec"}})
    assert "壁打ち中" in handbook.follow(d, {"phase": "discovery"})
    assert "approve" in handbook.follow(d, {"phase": "done"}) and str(d) in handbook.follow(d, {"phase": "done"})
    assert handbook.follow(d, {"phase": "parked"}) == "完了"
