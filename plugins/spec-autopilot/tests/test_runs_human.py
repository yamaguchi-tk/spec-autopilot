"""docs/specs/2026-12-16-finish-without-nudges の 7 本目の PR の R1〜R4。人に戻った回数と理由、承認の後の人の発言の数を、実行の記録から数える。"""
import json
import os
import subprocess
import sys
import time

import pytest

from test_min_fixtures import PLUGIN, SESSION, approve, approved, edit_state, green, locked, out, repo, run, runs, say, state  # repo は fixture
from test_runs_report import BASE, add_spec, five, has, line_of, nm, report, row, write

OTHER = "another-session-0002"


def prompt(root, text="進めて", session=SESSION, cwd=None):
    r = subprocess.run([sys.executable, str(PLUGIN / "hooks" / "user_prompt.py")], input=json.dumps({"session_id": session, "cwd": str(cwd or root), "prompt": text}),
                       cwd=root, capture_output=True, text=True, env=dict(os.environ))
    assert (r.returncode, r.stdout, r.stderr) == (0, "", "")  # 出力は会話に入るので、何も出さない


# ---- R1: 承認の後の人の発言を記録する ----

@pytest.mark.parametrize("phase", ["building", "merged", "blocked"])
def test_r1_a_statement_after_the_approval_leaves_a_row_without_its_text(repo, phase):
    d = locked(repo)
    edit_state(d, phase=phase)
    prompt(repo, "秘密の文")
    rows = runs("prompt")
    assert len(rows) == 1 and rows[0]["spec"] == d.name and rows[0]["approved_at"] == state(d)["approved_at"]
    assert "秘密の文" not in json.dumps(rows, ensure_ascii=False)


def test_r1_a_statement_does_not_change_the_state_of_the_spec(repo):
    d = locked(repo)
    before = (d / "state.json").read_bytes()
    prompt(repo)
    assert len(runs("prompt")) == 1 and (d / "state.json").read_bytes() == before


def test_r1_only_the_statements_of_the_session_that_runs_the_spec_are_counted(repo):
    d = locked(repo)
    prompt(repo, session=OTHER)
    edit_state(d, phase="done")
    prompt(repo)
    edit_state(d, phase="building")
    prompt(repo, "<task-notification>\nx\n</task-notification>")
    assert runs("prompt") == []
    prompt(repo)
    assert len(runs("prompt")) == 1


# ---- R2: runs が人の発言の数を出す ----

def test_r2_runs_prints_the_number_of_statements_after_the_approval(repo):
    d = locked(repo)
    for _ in range(3):
        prompt(repo)
    assert run(repo, "block", str(d), "--reason", "許可が要る").returncode == 0
    line = line_of(report(repo), d.name)
    assert "人の発言 3" in line and "block 1（理由: 許可が要る）" in line


def test_r2_statements_of_every_approval_are_added(repo):
    d = approved(repo)
    prompt(repo)
    assert run(repo, "block", str(d), "--reason", "x").returncode == 0
    prompt(repo)
    assert approve(repo, d).returncode == 0
    prompt(repo)
    assert run(repo, "block", str(d), "--reason", "y").returncode == 0
    line = line_of(report(repo), d.name)
    assert "人の発言 3" in line and "block 2（理由: x / y）" in line


def test_r2_a_spec_without_statements_prints_0(repo):
    d = approved(repo)
    assert run(repo, "block", str(d), "--reason", "x").returncode == 0
    line = line_of(report(repo), d.name)
    assert "人の発言 0" in line and "記録なし" not in line


def test_r2_an_approval_of_an_older_version_has_no_record(repo):
    add_spec(repo, nm(0))
    write(row(nm(0), "done", 10, BASE, repo))
    assert "人の発言 記録なし" in line_of(report(repo), nm(0))


def test_r2_a_spec_whose_first_approval_has_no_record_prints_at_least(repo):
    add_spec(repo, nm(0))
    second = BASE + 5000
    write(row(nm(0), "block", 10, BASE, repo, reason="x"), row(nm(0), "approve", 0, second, repo),
          row(nm(0), "prompt", 1, second, repo), row(nm(0), "prompt", 2, second, repo), row(nm(0), "done", 10, second, repo))
    assert "人の発言 2 以上" in line_of(report(repo), nm(0))


def test_r2_a_spec_that_has_not_ended_is_not_listed(repo):
    d = approved(repo)
    prompt(repo)
    assert d.name not in report(repo)


# ---- R3: 再開した spec の分数 ----

def test_r3_the_minutes_of_a_resumed_spec_leave_out_the_wait_for_the_answer(repo):
    add_spec(repo, nm(0), "200")
    write(row(nm(0), "done", 190, BASE, repo), row(nm(0), "resume", 110, BASE, repo, waited_min=100), row(nm(0), "block", 10, BASE, repo, reason="x"))
    line = line_of(report(repo), nm(0))
    assert has(line, nm(0), 90) and not has(line, nm(0), 10) and not has(line, nm(0), 190)


def test_r3_a_spec_blocked_twice_adds_both_waits(repo):
    add_spec(repo, nm(0), "200")
    write(row(nm(0), "block", 10, BASE, repo, reason="x"), row(nm(0), "resume", 40, BASE, repo, waited_min=30),
          row(nm(0), "block", 60, BASE, repo, reason="y"), row(nm(0), "resume", 80, BASE, repo, waited_min=20),
          row(nm(0), "done", 97, BASE, repo))
    line = line_of(report(repo), nm(0))
    assert has(line, nm(0), 47) and "block 2" in line


def test_r3_a_resumed_spec_that_has_not_ended_keeps_the_minutes_to_the_block(repo):
    add_spec(repo, nm(0), "200")
    write(row(nm(0), "block", 11, BASE, repo, reason="x"), row(nm(0), "resume", 41, BASE, repo, waited_min=30))
    assert has(line_of(report(repo), nm(0)), nm(0), 11)


def test_r3_the_real_commands_write_the_rows_that_are_read(repo):
    d = green(repo)
    edit_state(d, approved_at=time.time() - 6000)
    assert run(repo, "block", str(d), "--reason", "x").returncode == 0
    edit_state(d, blocked={"reason": "x", "at": time.time() - 3000})
    say(d, offset=60)
    r = run(repo, "resume", str(d))
    assert r.returncode == 0, out(r)
    assert run(repo, "block", str(d), "--reason", "y").returncode == 0
    assert has(line_of(report(repo), d.name), d.name, 50)


# ---- R4: 予算超えで欠陥と言わない ----

def test_r4_over_budget_is_printed_but_is_not_called_a_defect(repo):
    five(repo, [40, 40, 40, 40, 40])
    text = report(repo)
    assert "予算超え 5 / 5" in text and "欠陥" not in text


def test_r4_the_summary_prints_how_often_it_returned_to_the_person(repo):
    five(repo, [10, 10, 10, 10, 10])
    write(row(nm(0), "block", 20, BASE, repo, reason="a"), row(nm(0), "block", 21, BASE, repo, reason="b"), row(nm(2), "block", 20, BASE + 2000, repo, reason="c"))
    assert "block 3 回（2 本）" in report(repo)
