"""振り分け役 commands/autopilot.md の配線（hr-6b-router）。

大きさの上限、phase の表の行き先、stages の全ファイルが名指しされることを確かめる。
文の有無だけを見るテストは置かない。
"""
import re
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
ROUTER = PLUGIN / "commands" / "autopilot.md"
REF_RE = r"(?:references|commands)/[A-Za-z0-9_/.-]+\.md"
PHASES = ["discovery", "queued", "building", "wait", "blocked", "done"]


def _text(p):
    return p.read_text(encoding="utf-8")


def _table_rows(text):
    return [l for l in text.splitlines() if l.startswith("| ") and "references/" in l]


def test_router_stays_within_150_lines_and_16000_bytes():
    assert len(_text(ROUTER).splitlines()) <= 150
    assert len(ROUTER.read_bytes()) <= 16000


def test_router_phase_table_covers_six_phases_and_light_and_every_path_exists():
    rows = _table_rows(_text(ROUTER))
    for phase in PHASES:
        assert any(r.split("|")[1].count(phase) for r in rows), f"phase の行が無い: {phase}"
    assert any("light" in r.split("|")[1] for r in rows), "軽量フローの行が無い"
    missing = sorted({p for r in rows for p in re.findall(REF_RE, r) if not (PLUGIN / p).is_file()})
    assert not missing, f"表が指す実在しないファイル: {missing}"


def test_router_keeps_the_stage_headings():
    text = _text(ROUTER)
    for head in ["## 0. 準備", "## A. 壁打ち", "## B. 合意", "## C. 自走", "## 中断・引き継ぎ・compaction の後の再開", "## L. 軽量フロー（人との spec 合意を省く）", "## 人に戻るとき"]:
        assert f"\n{head}\n" in text, head


def test_every_stage_file_is_named_by_the_router():
    named = set(re.findall(REF_RE, _text(ROUTER)))
    files = sorted((PLUGIN / "references" / "stages").glob("*.md"))
    unnamed = [str(p.relative_to(PLUGIN)) for p in files if str(p.relative_to(PLUGIN)) not in named]
    assert not unnamed, f"名指しされないファイル: {unnamed}"


def test_iac_playbook_points_at_the_build_stage_file_that_exists():
    iac = _text(PLUGIN / "references" / "playbooks" / "iac.md")
    assert "references/stages/c-build.md" in iac
    assert "commands/autopilot.md` の C の安全規則" not in iac
