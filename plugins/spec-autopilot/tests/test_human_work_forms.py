"""人の作業の行の書き方の揺れと、前の版で承認した spec の承認し直し、setup の追記（PR の評価役の指摘の再現）。"""
import subprocess

import pytest

from test_human_work import approve_by, approved_by_the_previous_version, assert_told_how_to_write, with_line
from test_min_fixtures import PLUGIN, git, make_spec, out, repo, run, state  # repo は fixture

NO_REASON = ["なし。", "なし　", "なし（）。", "なし（", "無し", "無し（）", "`なし`", "-", "。", "なし 理由", "なし（。）", "**なし**", "「なし」", "**なし**（）",
             "<人にしかできない作業と許可>", "なし（<理由>）", "なし（<何を試したか>）"]
WITH_REASON = ["なし（手元だけで動く）。", "なし(手元だけで動く)", "`なし（手元だけで動く）`", "無し（手元だけで動く）", "なし （入口は試した（読むだけ））", "ログインを 1 回", "表 `<id>` に 1 行書く許可"]


@pytest.mark.parametrize("value", NO_REASON)
def test_none_without_a_reason_or_a_placeholder_is_refused(repo, value):
    d = make_spec(repo, text=with_line(f"- 人の作業: {value}\n"))
    assert_told_how_to_write(run(repo, "lint", str(d)))
    for by in ("--by", "--by-advisor"):
        assert_told_how_to_write(approve_by(repo, d, by))
    assert not (d / "state.json").exists()


@pytest.mark.parametrize("value", WITH_REASON)
def test_work_or_none_with_a_reason_is_accepted_in_every_form(repo, value):
    d = make_spec(repo, text=with_line(f"- 人の作業: {value}\n"))
    assert run(repo, "lint", str(d)).returncode == 0
    assert approve_by(repo, d, "--by").returncode == 0


def test_a_spec_approved_by_the_previous_version_can_be_approved_again_after_a_block(repo):
    d = approved_by_the_previous_version(repo)
    assert run(repo, "block", str(d), "--reason", "人に聞く").returncode == 0
    r = approve_by(repo, d, "--by")
    assert r.returncode == 0 and state(d)["phase"] == "building", out(r)


def test_changing_the_agreement_of_such_a_spec_asks_for_the_line(repo):
    d = approved_by_the_previous_version(repo)
    f = d / "spec.md"
    f.write_text(f.read_text(encoding="utf-8").replace("動作 B1", "動作 B1 を変えた"), encoding="utf-8")
    before = (d / "state.json").read_bytes()
    assert_told_how_to_write(approve_by(repo, d, "--by"))
    assert (d / "state.json").read_bytes() == before


def test_setup_keeps_the_last_ignore_line_that_has_no_newline(repo):
    text = (PLUGIN / "commands" / "setup.md").read_text(encoding="utf-8")
    line = next(l for l in text.splitlines() if l.startswith("printf ") and "info/exclude" in l)
    f = repo / git(repo, "rev-parse", "--git-path", "info/exclude")
    f.write_text("mine.txt", encoding="utf-8")
    for _ in range(2):
        subprocess.run(["sh", "-c", line], cwd=repo, check=True)
    rows = [r for r in f.read_text(encoding="utf-8").splitlines() if r]
    assert rows[0] == "mine.txt" and len(rows) == 5 and len(set(rows)) == 5
