"""人の発言の数と分数（7 本目の PR の評価役の指摘の再現）。"""
import os
import subprocess
from pathlib import Path

from test_min_fixtures import SESSION, approved, locked, repo, run, runs, say, state  # repo は fixture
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
