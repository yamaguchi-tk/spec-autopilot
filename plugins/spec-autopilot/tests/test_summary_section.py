"""spec の `## 要点` の節（docs/specs/2026-12-14-spec-summary-section/spec.md の R1〜R5 の受入テスト）。

spec.md は tmp の repo にこのファイルで組み立てる（test_min_fixtures.py の spec_text は使わない）。
守るファイル（tests/test_summary_section.py）に入る。
"""
import re
import sys

import pytest

from test_min_fixtures import PLUGIN, head, make_spec, out, repo, run, say, state  # noqa: F401（repo は fixture）

sys.path.insert(0, str(PLUGIN / "scripts"))
import ruler

NAMES = ("できあがるもの", "できないこと", "例")
SUMMARY = {"できあがるもの": "要点の節が入った spec", "できないこと": "文の質の判定", "例": "空の行は lint が止める"}
AGREE = "## 課題\n今は足せない。\n\n## 期待する動作\n- B1: 動作 B1\n\n## QA 方法\n- B1: 手順 B1\n\n## 先に決めること\n- なし（保存先も公開する名前も作らない）\n\n"
RULER = "- R1: なし（目で見る）\n- 守る: tests/accept_r*.py\n- 逃げ道の許可: なし\n"
SCOPE = "- 範囲: マージまで\n- QA の環境: 手元の一時の repo\n- QA の書き込み先: なし\n- 人の作業: なし（手元だけで確かめる）\n"


def summary_lines(values=None):
    values = {**SUMMARY, **(values or {})}
    return "".join(f"- {name}:{values[name]}\n" for name in NAMES if values[name] is not None)


def spec(summary="", scope=SCOPE, extra_before=""):
    """summary は `## 要点` の節の中身（空文字なら節ごと無い）。節の順は ADR の行・要点・目的・合意のほかの節・要件・物差し・自走の範囲。"""
    head_part = "# demo\n\n- ADR: docs/adr/demo.md\n\n" + (f"## 要点\n{summary}\n" if summary else "")
    return f"{head_part}## 目的\n足す。\n{extra_before}\n{AGREE}## 要件\n- R1: 要件 R1\n\n## 物差し\n{RULER}\n## 自走の範囲\n{scope}"


def good(values=None):
    return spec(summary_lines({k: f" {v}" for k, v in SUMMARY.items()} | (values or {})))


def lines(r):
    return out(r).splitlines()


@pytest.mark.parametrize("cmd", ["lint", "approve"])
def test_r1_spec_without_the_summary_section_is_refused_naming_the_section(repo, cmd):
    d = make_spec(repo, text=spec())
    say(d)
    r = run(repo, cmd, str(d), *(["--by", "human"] if cmd == "approve" else []))
    assert r.returncode == 1, out(r)
    assert any(line.startswith("ERROR") and "## 要点" in line for line in lines(r)), out(r)
    assert not (d / "state.json").exists()  # 断った approve は承認を記録しない


@pytest.mark.parametrize("cmd", ["lint", "approve"])
def test_r1_spec_with_the_summary_section_passes(repo, cmd):
    d = make_spec(repo, text=good())
    say(d)
    r = run(repo, cmd, str(d), *(["--by", "human"] if cmd == "approve" else []))
    assert r.returncode == 0, out(r)
    assert "ERROR" not in out(r)


@pytest.mark.parametrize("cmd", ["lint", "approve"])
@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("how", ["no_line", "empty", "blanks_only", "tab_only"])
def test_r2_missing_or_blank_summary_line_is_refused_naming_that_line(repo, cmd, name, how):
    value = {"no_line": None, "empty": "", "blanks_only": "   ", "tab_only": " \t"}[how]
    d = make_spec(repo, text=spec(summary_lines({k: f" {v}" for k, v in SUMMARY.items()} | {name: value})))
    say(d)
    r = run(repo, cmd, str(d), *(["--by", "human"] if cmd == "approve" else []))
    assert r.returncode == 1, out(r)
    errors = [line for line in lines(r) if line.startswith("ERROR")]
    assert any(name in line for line in errors), out(r)
    for other in NAMES:  # 中身のある行は名指さない
        if other != name:
            assert not any(other in line for line in errors), out(r)
    assert not (d / "state.json").exists()


def test_r2_a_summary_line_outside_the_summary_section_does_not_count(repo):
    elsewhere = "".join(f"- {n}: 目的の中\n" for n in NAMES)
    d = make_spec(repo, text=spec("- できあがるもの: 要点の節にある\n", extra_before=elsewhere))
    r = run(repo, "lint", str(d))
    assert r.returncode == 1, out(r)
    errors = [line for line in lines(r) if line.startswith("ERROR")]
    assert any("できないこと" in line for line in errors) and any("例" in line for line in errors), out(r)
    assert not any("できあがるもの" in line for line in errors), out(r)


def test_r3_lint_prints_the_three_summary_lines_and_the_scope_body_after_ok_without_comments(repo):
    scope = ("- 範囲: マージまで\n<!-- 一行コメントXYZ -->\n- QA の環境: 手元の一時の repo\n"
             "<!-- 複数行の\nコメントPQR -->\n- QA の書き込み先: なし\n- 人の作業: なし（手元だけで確かめる）\n")
    d = make_spec(repo, text=good().replace("## 自走の範囲\n" + SCOPE, "## 自走の範囲\n" + scope))
    r = run(repo, "lint", str(d))
    assert r.returncode == 0, out(r)
    rows = lines(r)
    ok = next(i for i, line in enumerate(rows) if line.startswith("OK"))
    tail = rows[ok + 1:]
    wanted = [f"- {name}: {SUMMARY[name]}" for name in NAMES] + SCOPE.splitlines()
    positions = [next((i for i, line in enumerate(tail) if line.strip() == w), None) for w in wanted]
    assert None not in positions, (wanted, tail)
    assert positions == sorted(positions), tail  # 要点の 3 行、自走の範囲の順
    assert "XYZ" not in out(r) and "PQR" not in out(r) and "<!--" not in out(r)
    assert "足す。" not in out(r)  # 要点と自走の範囲の外（目的）は出さない


def test_r4_template_has_the_summary_section_between_the_adr_line_and_the_purpose_with_the_lint_names(repo):
    text = (PLUGIN / "templates" / "spec.md").read_text(encoding="utf-8")
    adr, summary, purpose = (re.search(p, text, re.M) for p in (r"^- ADR:", r"^## 要点[ \t]*$", r"^## 目的[ \t]*$"))
    assert adr and summary and purpose, "雛形に ADR の行・`## 要点`・`## 目的` がそろっていない"
    assert adr.start() < summary.start() < purpose.start()
    body = text[summary.end():purpose.start()]
    assert re.findall(r"^- ([^:\n]+):", re.sub(r"<!--.*?-->", "", body, flags=re.S), re.M) == list(NAMES)
    # 雛形の 3 行と人の作業を埋めた spec を lint が通す（名前が lint の求める名前と同じ）
    filled = re.sub(r"^(- (?:%s):).*$" % "|".join((*NAMES, "人の作業")), r"\1 x", text, flags=re.M)
    d = make_spec(repo, text=filled)
    r = run(repo, "lint", str(d))
    assert r.returncode == 0, out(r)
    assert "ERROR" not in out(r)


def test_r5_check_does_not_stop_a_building_spec_for_a_missing_summary_section(repo):
    d = make_spec(repo, text=spec())
    tip = head(repo)
    (d / "state.json").write_text(
        '{"phase": "building", "approved_at": 1.0, "approved_by": "human", "agreement_sha256": "%s", "start": "%s", '
        '"reviews": [{"high": 0, "head": "%s"}]}\n' % (ruler.agreement_sha((d / "spec.md").read_text(encoding="utf-8")), tip, tip), encoding="utf-8")
    r = run(repo, "check", str(d))
    assert "要点" not in out(r), out(r)
    assert r.returncode == 0, out(r)
    assert state(d)["green"]["sha"] == tip
