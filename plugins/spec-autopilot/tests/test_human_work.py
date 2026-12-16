"""docs/specs/2026-12-16-finish-without-nudges の 2 本目の PR の R1〜R3。承認の前に、人にしかできない作業と許可を `## 自走の範囲` の `- 人の作業:` に書かせる。"""
import os
import re
import sys
import time
from pathlib import Path

import pytest

from test_min_fixtures import commit, edit_state, locked, make_spec, out, repo, reviewed, run, say, spec_text, state  # repo は fixture

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ruler

LINE = re.compile(r"^- 人の作業:.*\n", re.M)
BAD = {"行が無い": "", "空": "- 人の作業:\n", "空白だけ": "- 人の作業:   \n", "理由の無いなし": "- 人の作業: なし\n", "理由が空": "- 人の作業: なし（）\n", "理由が空白": "- 人の作業: なし（ ）\n"}
GOOD = {"理由のあるなし": "- 人の作業: なし（手元だけで確かめる。入口は試した）\n", "作業": "- 人の作業: 試験用のチャネルで承認のボタンを 1 回押す。本番の表に 1 行書く許可\n"}


def with_line(line):
    return LINE.sub("", spec_text()).rstrip("\n") + "\n" + line


def approve_by(repo, d, by):
    if by == "--by-advisor":
        (d / "advisor.md").write_text("承認: 可\n", encoding="utf-8")
        later = time.time() + 100
        os.utime(d / "advisor.md", (later, later))
        return run(repo, "approve", str(d), by)
    say(d)
    return run(repo, "approve", str(d), by, "human")


def assert_told_how_to_write(r):
    assert r.returncode == 1, out(r)
    assert "ERROR" in out(r) and "- 人の作業:" in out(r) and "なし（" in out(r) and "Traceback" not in out(r), out(r)


@pytest.mark.parametrize("by", ["--by", "--by-advisor"])
@pytest.mark.parametrize("line", BAD.values(), ids=BAD.keys())
def test_r1_approve_refuses_a_spec_without_the_human_work_line(repo, line, by):
    d = make_spec(repo, text=with_line(line))
    assert_told_how_to_write(approve_by(repo, d, by))
    assert not (d / "state.json").exists()


@pytest.mark.parametrize("by", ["--by", "--by-advisor"])
@pytest.mark.parametrize("line", GOOD.values(), ids=GOOD.keys())
def test_r1_approve_accepts_the_work_or_none_with_a_reason(repo, line, by):
    d = make_spec(repo, text=with_line(line))
    r = approve_by(repo, d, by)
    assert r.returncode == 0, out(r)
    assert state(d)["phase"] == "building"


def test_r1_the_line_outside_the_scope_section_does_not_count(repo):
    text = with_line("").replace("## 目的\n", "## 目的\n- 人の作業: なし（理由）\n")
    assert_told_how_to_write(approve_by(repo, make_spec(repo, text=text), "--by"))


@pytest.mark.parametrize("line", BAD.values(), ids=BAD.keys())
def test_r2_lint_shows_how_to_write_the_human_work_line(repo, line):
    assert_told_how_to_write(run(repo, "lint", str(make_spec(repo, text=with_line(line)))))


@pytest.mark.parametrize("line", GOOD.values(), ids=GOOD.keys())
def test_r2_lint_passes_and_shows_the_human_work(repo, line):
    r = run(repo, "lint", str(make_spec(repo, text=with_line(line))))
    assert r.returncode == 0 and line.strip() in out(r), out(r)


def approved_by_the_previous_version(repo):
    """人の作業の行が無いまま前の版で承認・lock した進行中の spec。"""
    d = locked(repo)
    f = d / "spec.md"
    f.write_text(LINE.sub("", f.read_text(encoding="utf-8")), encoding="utf-8")
    sha = ruler.agreement_sha(f.read_text(encoding="utf-8"))
    edit_state(d, agreement_sha256=sha, human_agreement_sha256=sha)
    return d


def test_r3_a_spec_in_progress_without_the_line_still_goes_through_lock_check_merge_and_qa(repo):
    d = approved_by_the_previous_version(repo)
    (d / "advisor.md").write_text("承認: 可\n", encoding="utf-8")
    later = time.time() + 100
    os.utime(d / "advisor.md", (later, later))
    r = run(repo, "lock", str(d))
    assert r.returncode == 0, out(r)
    commit(repo, {"impl.py": "x = 2\n"}, "実装")
    reviewed(repo, d)
    for sub in ("check", "merge"):
        r = run(repo, sub, str(d))
        assert r.returncode == 0, out(r)
    (d / "qa.md").write_text("- B1: 満たす\n", encoding="utf-8")
    os.utime(d / "qa.md", (later, later))
    r = run(repo, "qa", str(d))
    assert r.returncode == 0 and state(d)["phase"] == "done", out(r)
