"""人の発言の数と分数（7 本目の PR の評価役の指摘の再現）。"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from test_min_fixtures import SESSION, approve, approved, edit_state, green, implemented, locked, repo, reviewed, run, runs, say, spec_text, state  # repo は fixture
from test_runs_human import OTHER, prompt
from test_runs_report import BASE, add_spec, has, line_of, nm, report, row, write


def test_a_statement_is_counted_wherever_the_session_is(repo, tmp_path):
    """本体で開いた会話が、worktree の spec を絶対パスの命令で進める形（実際の会話の記録で 62 件）。"""
    wt = repo / ".claude" / "worktrees" / "wt"
    subprocess.run(["git", "worktree", "add", "-q", "-b", "wt", str(wt)], cwd=repo, check=True)
    d = approved(wt)
    prompt(repo)
    prompt(wt)
    prompt(repo, cwd=tmp_path)  # git の外
    prompt(repo, cwd=tmp_path / "gone")
    assert [r["spec"] for r in runs("prompt")] == [d.name] * 4


def test_a_command_with_a_relative_path_is_remembered_as_the_same_spec(repo):
    d = approved(repo)
    run(repo, "check", str(d.relative_to(repo)))
    run(repo, "check", str(d) + "/")
    prompt(repo)
    assert len(runs("prompt")) == 1


def test_every_spec_the_session_runs_is_counted_and_a_broken_one_hides_nothing(repo):
    gone, broken, mine = (approved(repo, name=f"2026-01-0{i}-x") for i in (1, 2, 3))
    (gone / "state.json").unlink()
    (broken / "state.json").write_text("[" * 200_000, encoding="utf-8")
    prompt(repo)
    assert [r["spec"] for r in runs("prompt")] == [mine.name]


def test_a_session_that_lost_the_spec_is_not_counted(repo):
    d = locked(repo)
    run(repo, "check", str(d), env={"CLAUDE_CODE_SESSION_ID": OTHER})
    prompt(repo, session=SESSION)
    assert runs("prompt") == []
    prompt(repo, session=OTHER)
    assert len(runs("prompt")) == 1 and state(d)["session"] == OTHER


def test_a_command_that_cannot_remember_the_spec_still_runs(repo):
    d = approved(repo)
    f = Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "sessions" / f"{SESSION}.specs"
    f.unlink()
    f.mkdir()
    r = run(repo, "lock", str(d))
    assert r.returncode == 0 and "NOTE" in r.stdout and "Traceback" not in r.stderr


def test_a_partly_recorded_spec_without_statements_prints_at_least_0(repo):
    add_spec(repo, nm(0))
    write(row(nm(0), "block", 5, BASE, repo, reason="x"), row(nm(0), "approve", 0, BASE + 5000, repo), row(nm(0), "block", 9, BASE + 5000, repo, reason="y"))
    assert "人の発言 0 以上" in line_of(report(repo), nm(0))


def test_an_older_approval_that_only_merged_is_not_hidden(repo):
    add_spec(repo, nm(0))
    write(row(nm(0), "merged", 5, BASE, repo), row(nm(0), "approve", 0, BASE + 5000, repo), row(nm(0), "prompt", 1, BASE + 5000, repo),
          row(nm(0), "block", 9, BASE + 5000, repo, reason="y"))
    line = line_of(report(repo), nm(0))
    assert "人の発言 1 以上" in line and has(line, nm(0), 9)


def test_the_idle_time_after_done_is_not_counted_even_after_a_resume(repo):
    add_spec(repo, nm(0), "200")
    write(row(nm(0), "block", 10, BASE, repo, reason="x"), row(nm(0), "resume", 40, BASE, repo, waited_min=30),
          row(nm(0), "done", 60, BASE, repo), row(nm(0), "block", 100, BASE, repo, reason="y"))
    assert has(line_of(report(repo), nm(0)), nm(0), 30)


def test_saying_something_before_any_command_is_not_an_error(repo):
    say(approved(repo))
    prompt(repo, session="never-ran-a-command")
    assert runs("prompt") == []


def test_an_older_approval_that_left_no_row_is_not_hidden(repo):
    """前の版で承認し、block もマージもしないまま、新しい版で承認し直した spec。前の承認の行は 1 つも無い。"""
    d = approved(repo)
    edit_state(d, approved_at=BASE)
    (Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "runs.jsonl").unlink()
    assert approve(repo, d).returncode == 0
    prompt(repo)
    assert run(repo, "block", str(d), "--reason", "x").returncode == 0
    assert "人の発言 1 以上" in line_of(report(repo), d.name)
    assert approve(repo, d).returncode == 0  # 2 回目の承認し直しの後も、欠けは消えない
    assert run(repo, "block", str(d), "--reason", "y").returncode == 0
    assert "人の発言 1 以上" in line_of(report(repo), d.name)


@pytest.mark.parametrize("name", ["改\n行", "u\u2028x", "x\x85y", " 空白 "])
def test_a_path_with_line_breaks_is_remembered_once(repo, name):
    d = approved(repo, name=name)
    f = Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "sessions" / f"{SESSION}.specs"
    before = f.read_bytes()
    run(repo, "check", str(d))
    assert f.read_bytes() == before
    prompt(repo)
    log = (Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "runs.jsonl").read_text(encoding="utf-8")  # runs() は splitlines で、この名前の行を割る
    assert log.count('"kind": "prompt"') == 1


def test_a_broken_record_of_the_specs_is_mended_by_the_next_command(repo):
    d = approved(repo)
    f = Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "sessions" / f"{SESSION}.specs"
    f.write_bytes(b"\xff\xfe")
    run(repo, "check", str(d))
    prompt(repo)
    assert len(runs("prompt")) == 1


def test_a_reason_with_a_line_separator_does_not_hide_the_block(repo):
    d = approved(repo)
    assert run(repo, "block", str(d), "--reason", "許可が\u2028要る").returncode == 0
    text = report(repo)
    assert "block 1" in line_of(text, d.name) and "飛ばした" not in text


def test_the_idle_time_between_done_and_a_later_block_is_not_counted(repo):
    """done の後に止めて、再開して、また終わった spec（fable-advisor の指摘の再現）。動いていたのは 10 + 20 + 20 分。"""
    add_spec(repo, nm(0), "200")
    write(row(nm(0), "block", 10, BASE, repo, reason="x"), row(nm(0), "resume", 40, BASE, repo, waited_min=30), row(nm(0), "done", 60, BASE, repo),
          row(nm(0), "block", 100, BASE, repo, reason="y"), row(nm(0), "resume", 130, BASE, repo, waited_min=30), row(nm(0), "done", 150, BASE, repo))
    assert has(line_of(report(repo), nm(0)), nm(0), 50)


def test_an_approval_without_a_session_says_that_statements_are_not_recorded(repo):
    """会話の ID が無い環境（人の発言を数えられない）で、advisor の可で承認した spec。"""
    d = approved(repo)
    (d / "state.json").unlink()
    (Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "runs.jsonl").unlink()
    (d / "advisor.md").write_text("承認: 可\n", encoding="utf-8")
    later = (d / "spec.md").stat().st_mtime + 5
    os.utime(d / "advisor.md", (later, later))
    r = run(repo, "approve", str(d), "--by-advisor", env={"CLAUDE_CODE_SESSION_ID": ""})
    assert r.returncode == 0, r.stdout + r.stderr
    run(repo, "block", str(d), "--reason", "x", env={"CLAUDE_CODE_SESSION_ID": ""})
    assert "人の発言 記録なし" in line_of(report(repo), d.name)


def ended_pr(repo):
    """範囲が「PR まで」で、check が通って終わった spec。"""
    d = green(repo, text=spec_text(scope="PR まで"))
    assert run(repo, "check", str(d)).returncode == 0 and len(runs("done")) == 1
    return d


def test_a_spec_up_to_the_pr_records_the_end_again_after_a_resume(repo):
    """「PR まで」の spec が、終わった後に止まり、再開して、また終わる（本物の命令）。"""
    d = ended_pr(repo)
    assert run(repo, "block", str(d), "--reason", "x").returncode == 0
    prompt(repo)  # 止まっている間の返事は数える
    say(d, offset=60)
    assert run(repo, "resume", str(d)).returncode == 0
    prompt(repo)
    assert len(runs("prompt")) == 2
    assert run(repo, "check", str(d)).returncode == 0
    assert [r["kind"] for r in runs() if r["kind"] in ("done", "block", "resume")] == ["done", "block", "resume", "done"]


def test_statements_after_the_end_of_a_spec_up_to_the_pr_are_not_counted(repo):
    ended_pr(repo)
    prompt(repo)
    assert runs("prompt") == []


def test_blocks_at_the_same_time_leave_one_row(repo, monkeypatch):
    """2 本の block が、どちらも止まる前の state を読んだ後に書く形。"""
    d = locked(repo)
    code = ("import sys, time; sys.path.insert(0, sys.argv[1]); import autopilot, core; load = core.load_state\n"
            "def slow(d):\n    s = load(d); time.sleep(0.5); return s\n"
            "core.load_state = slow; sys.exit(autopilot.main(['block', sys.argv[2], '--reason', 'x']))")
    scripts = Path(__file__).resolve().parents[1] / "scripts"
    with ThreadPoolExecutor(4) as pool:
        rcs = list(pool.map(lambda _: subprocess.run([sys.executable, "-c", code, str(scripts), str(d)], cwd=repo, capture_output=True).returncode, range(4)))
    assert sorted(rcs) == [0, 1, 1, 1] and len(runs("block")) == 1


def ok(repo, *args):
    r = run(repo, *args)
    assert r.returncode == 0, r.stdout + r.stderr


def to_the_end(repo, d, scope, stage):
    """stage（lock・merge・done のどこまで済んだか）から、その範囲の終わりまで本物の命令で進める。"""
    if stage == "lock":
        implemented(repo, d)
        reviewed(repo, d)
    if stage == "lock" or scope == "PR まで":
        ok(repo, "check", str(d))
    if scope == "マージまで":
        if stage == "lock":
            ok(repo, "merge", str(d))
        (d / "qa.md").write_text("- B1: 満たす — ok\n", encoding="utf-8")
        later = (d / "qa.md").stat().st_mtime + 60
        os.utime(d / "qa.md", (later, later))
        ok(repo, "qa", str(d))


@pytest.mark.parametrize("scope, stage", [("PR まで", "lock"), ("PR まで", "done"), ("マージまで", "lock"), ("マージまで", "merge"), ("マージまで", "done")])
def test_a_resumed_spec_records_its_end_and_counts_until_then(repo, scope, stage):
    d = locked(repo, text=spec_text(scope=scope))
    if stage == "merge":
        implemented(repo, d)
        reviewed(repo, d)
        ok(repo, "check", str(d))
        ok(repo, "merge", str(d))
    elif stage == "done":
        to_the_end(repo, d, scope, "lock")
    ok(repo, "block", str(d), "--reason", "x")
    say(d, offset=60)
    ok(repo, "resume", str(d))
    prompt(repo)
    assert len(runs("prompt")) == 1
    to_the_end(repo, d, scope, stage)
    prompt(repo)
    assert len(runs("prompt")) == 1
    kinds = [r["kind"] for r in runs() if r["kind"] in ("done", "block", "resume")]
    assert kinds == (["done"] if stage == "done" else []) + ["block", "resume", "done"]


def test_statements_after_merging_an_ended_spec_again_are_counted(repo):
    d = locked(repo)
    to_the_end(repo, d, "マージまで", "lock")
    ok(repo, "merge", str(d))
    prompt(repo)
    assert len(runs("prompt")) == 1


def test_a_spec_blocked_after_its_end_by_an_older_version_records_the_end_again(repo):
    """前の版の block は done_at を消さない。"""
    d = ended_pr(repo)
    done_at = state(d)["done_at"]
    ok(repo, "block", str(d), "--reason", "x")
    edit_state(d, done_at=done_at)
    say(d, offset=60)
    ok(repo, "resume", str(d))
    ok(repo, "check", str(d))
    assert len(runs("done")) == 2
