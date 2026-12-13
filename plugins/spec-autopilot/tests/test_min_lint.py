"""R1・R10: `autopilot.py lint` の節と番号の検査、0.1.x の形の spec の断り。"""
import pytest

from test_min_fixtures import NAME, OLD_SPEC, approve, make_spec, out, repo, run, say, spec_text, state  # noqa: F401（repo は fixture）


def test_lint_passes_a_spec_with_the_four_sections_and_a_ruler_row_per_requirement(repo):
    d = make_spec(repo)
    r = run(repo, "lint", str(d))
    assert r.returncode == 0, out(r)
    assert "ERROR" not in out(r)


@pytest.mark.parametrize("name", ["目的", "要件", "物差し", "自走の範囲"])
def test_lint_names_each_missing_section_and_returns_1(repo, name):
    text = spec_text()
    start = text.index(f"## {name}\n")
    end = text.find("\n## ", start + 1)
    text = text[:start] + (text[end + 1:] if end != -1 else "")
    d = make_spec(repo, text=text)
    r = run(repo, "lint", str(d))
    assert r.returncode == 1
    assert "ERROR" in out(r) and f"## {name}" in out(r)


def test_lint_names_the_requirement_without_a_ruler_row(repo):
    d = make_spec(repo, text=spec_text().replace("- R2: なし（目で見る）\n", ""))
    r = run(repo, "lint", str(d))
    assert r.returncode == 1
    assert "ERROR" in out(r) and "R2" in out(r) and "物差し" in out(r)
    assert "R1 の行が無い" not in out(r)


def test_lint_gives_no_error_or_note_for_a_large_spec(repo):
    rows = [f"R{i}" for i in range(1, 21)]
    text = spec_text(rows=rows).replace("## 自走の範囲", "## 制約\n- 大きさ: S\n\n## 自走の範囲")
    d = make_spec(repo, text=text)
    r = run(repo, "lint", str(d))
    assert r.returncode == 0, out(r)
    assert "ERROR" not in out(r) and "NOTE" not in out(r)


@pytest.mark.parametrize("cmd", ["lint", "approve", "check"])
def test_old_format_spec_is_refused_with_the_0_1_55_tag_and_a_rewrite(repo, cmd):
    d = make_spec(repo, text=OLD_SPEC)
    (d / "state.json").write_text('{"phase": "building", "approved_at": 1.0, "approved_by": "human", "spec_sha256": "x"}\n', encoding="utf-8")
    say(d)
    args = ["--by", "human"] if cmd == "approve" else []
    r = run(repo, cmd, str(d), *args)
    assert r.returncode == 1
    assert "ERROR" in out(r) and "0.1.55 の tag で終えるか、新しい形で書き直す" in out(r)
    assert state(d).get("approved_at") == 1.0  # 断った後も state.json を書き換えない


@pytest.mark.parametrize("space", ["\u3000", "\u00a0"])
def test_lint_treats_unicode_spaces_after_the_colon_as_separators(repo, space):
    ok = make_spec(repo, text=spec_text().replace("- 例: なし", f"- 例:{space}なし"))
    assert run(repo, "lint", str(ok)).returncode == 0
    blank = make_spec(repo, text=spec_text().replace("- 例: なし", f"- 例:{space}"))
    r = run(repo, "lint", str(blank))
    assert r.returncode == 1 and "- 例:" in out(r)
