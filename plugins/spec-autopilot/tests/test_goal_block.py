"""目的の spec で、親・子の spec.md が作業ツリーに無くなった後（既定のブランチへ切り替えた後）も、goal の記録で判定が続くこと（#290・#292）。
spec.md は子のブランチでだけ追われる。切り替えは spec.md を消すことで再現する（state.json は git が追わないので残る）。"""
import errno
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

from test_advisor_approval import both_ran, out
from test_autopilot import CLI, context, init_spec, repo, run, session_start, state, user_says  # noqa: F401
from test_overnight import night
from test_goal_child import child_spec, parent_goal, queue_by_advisor
from test_goal_stop import demand, goal_with_children, human_row, set_phase, stop
from test_light import light
from test_lineup import line
from test_advisor_approval import subagent_ran, touch_spec


def leave_branch(*dirs):
    """spec.md が追われていない側のブランチへ切り替えた後の作業ツリー。"""
    for d in dirs:
        (d / "spec.md").unlink()


def test_child_is_approved_after_the_parent_spec_md_is_gone(repo):
    parent = parent_goal(repo)
    d = child_spec(repo, parent, reqs="R1")
    leave_branch(parent)
    both_ran(asked=d)
    r = queue_by_advisor(repo, d)
    assert r.returncode == 0, out(r)
    assert state(d)["phase"] == "queued"


def test_goal_command_lists_the_parent_requirements_after_the_parent_spec_md_is_gone(repo):
    parent, _ = goal_with_children(repo, ("c1", "R1", "done"))
    leave_branch(parent)
    r = run(repo, "goal", str(parent))
    assert "R1: " in r.stdout and "c1（done）" in r.stdout and "R2: 子なし" in r.stdout, out(r)
    assert "読めない" not in r.stdout


def test_stop_demands_the_requirement_without_a_child_after_the_parent_spec_md_is_gone(repo, tmp_path):
    parent, _ = goal_with_children(repo, ("c1", "R1", "done"))
    leave_branch(parent)
    reason = demand(repo, tmp_path)
    assert "R2" in reason and "読めない" not in reason


def queued_children(repo, parent):
    """相談役 2 本の記録で承認した子 c1（R1）・c2（R2）。"""
    c1, c2 = child_spec(repo, parent, "c1", "R1"), child_spec(repo, parent, "c2", "R2")
    time.sleep(0.02)
    both_ran(asked=c1)
    assert queue_by_advisor(repo, c1).returncode == 0
    time.sleep(0.02)
    both_ran(asked=c2)
    assert queue_by_advisor(repo, c2).returncode == 0
    return c1, c2


def test_blocked_child_keeps_its_requirement_after_the_child_spec_md_is_gone(repo, tmp_path):
    parent = parent_goal(repo)
    c1, c2 = queued_children(repo, parent)
    set_phase(c1, "blocked")
    set_phase(c2, "done")
    leave_branch(c1)
    r = run(repo, "goal", str(parent))
    assert f"R1: {c1.name}（blocked）" in r.stdout and "子なし" not in r.stdout, out(r)
    assert stop(repo, tmp_path, human_row()).get("decision") != "block"


def test_second_child_needs_its_own_consultation_after_the_first_child_spec_md_is_gone(repo):
    parent = parent_goal(repo)
    first, second = child_spec(repo, parent, "first", "R1"), child_spec(repo, parent, "second", "R2")
    time.sleep(0.02)
    both_ran(asked=first)
    assert queue_by_advisor(repo, first).returncode == 0
    leave_branch(first)
    r = queue_by_advisor(repo, second)
    assert r.returncode == 1 and "fable-advisor" in r.stdout, out(r)
    assert state(second)["phase"] == "discovery"


def block_with_rollback_note(d, no_rollback):
    set_phase(d, "blocked")
    s = state(d)
    if no_rollback:
        s["blocked"]["no_rollback"] = "本番の設定を戻していない"
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")


@pytest.mark.parametrize("no_rollback, demands", [(True, False), (False, True)])
def test_stop_does_not_demand_a_child_while_a_blocked_child_left_production_unreverted(repo, tmp_path, no_rollback, demands):
    parent, (c1,) = goal_with_children(repo, ("c1", "R1", "done"))
    block_with_rollback_note(c1, no_rollback)
    assert (stop(repo, tmp_path, human_row()).get("decision") == "block") == demands


def test_stop_does_not_demand_a_child_while_a_spec_of_this_session_waits_for_confirmation(repo, tmp_path):
    goal_with_children(repo, ("c1", "R1", "done"))
    assert "R2" in demand(repo, tmp_path)
    other = init_spec(repo, "other")
    user_says(repo)
    assert run(repo, "approve", str(other), "--by", "OK").returncode == 0
    assert run(repo, "wait", str(other), "--reason", "apply の確認").returncode == 0
    assert stop(repo, tmp_path, human_row()).get("decision") != "block"


def blocked_first_child_left_behind(repo):
    """相談役 2 段で承認して block した子 c1 を残し、子のブランチの外（spec.md の無い作業ツリー）へ切り替えた後。"""
    parent = parent_goal(repo)
    c1, _ = queued_children(repo, parent)
    set_phase(c1, "blocked")
    leave_branch(c1)
    return c1


def test_status_of_a_blocked_child_runs_from_state_json_after_the_child_spec_md_is_gone(repo):
    c1 = blocked_first_child_left_behind(repo)
    r = run(repo, "status", str(c1))
    assert r.returncode == 0, out(r)
    assert f"{c1}: phase=blocked" in r.stdout and "人に戻した: R1（x）" in r.stdout and "spec.md が作業ツリーに無い" in r.stdout, out(r)
    assert "Traceback" not in r.stderr


def test_session_start_reports_the_blocked_child_instead_of_unreadable_after_the_child_spec_md_is_gone(repo):
    c1 = blocked_first_child_left_behind(repo)
    text = context(session_start(repo))
    assert f"{c1}: phase=blocked" in text and "人に戻した: R1（x）" in text, text
    assert f"{c1}: state.json か成果物が読めない" not in text


def test_status_of_a_blocked_child_with_its_spec_md_prints_the_state(repo):
    c1, _ = queued_children(repo, parent_goal(repo))
    set_phase(c1, "blocked")
    r = run(repo, "status", str(c1))
    assert r.returncode == 0, out(r)
    assert f"{c1}: phase=blocked" in r.stdout and "人に戻した: R1（x）" in r.stdout, out(r)
    assert "spec.md が作業ツリーに無い" not in r.stdout


def test_stop_demands_only_the_requirement_without_a_child_while_a_blocked_child_spec_md_is_gone(repo, tmp_path):
    c1 = child_spec(repo, parent_goal(repo), "c1", "R1")
    both_ran(asked=c1)
    assert queue_by_advisor(repo, c1).returncode == 0
    set_phase(c1, "blocked")
    leave_branch(c1)
    reason = demand(repo, tmp_path)
    assert "子の無い親の要件: R2。" in reason and "R1" not in reason and "読めない" not in reason


DETACHED_COMMANDS = [
    ("resume",),
    ("approve", "--by", "再承認", "--by-advisor"),
    ("lint",),
    ("block", "--req", "R1", "--reason", "x", "--evidence", "y"),
    ("wait", "--reason", "x"),
    ("fail", "--req", "R1", "--from", "review", "--evidence", "y"),
    ("review", "--high", "R1"),
    ("rework", "--req", "R1", "--adr", "docs/adr/x.md"),
    ("size",),
    ("check",),
    ("done",),
    ("adopt",),
]


@pytest.mark.parametrize("cmd", DETACHED_COMMANDS, ids=[c[0] for c in DETACHED_COMMANDS])
def test_commands_that_read_spec_md_refuse_in_one_line_without_changing_state_after_the_child_spec_md_is_gone(repo, cmd):
    c1 = blocked_first_child_left_behind(repo)
    both_ran(asked=c1)
    before = (c1 / "state.json").read_bytes()
    r = run(repo, cmd[0], str(c1), *cmd[1:])
    assert r.returncode != 0 and "Traceback" not in r.stderr, out(r)
    assert "spec.md が作業ツリーに無い" in r.stdout + r.stderr and "ブランチへ切り替えて" in r.stdout + r.stderr, out(r)
    assert (c1 / "state.json").read_bytes() == before


def test_lineup_next_starts_the_queued_second_child_and_leaves_the_blocked_child_after_their_spec_md_is_gone(repo):
    from test_lineup import line
    parent = parent_goal(repo)
    c1, c2 = queued_children(repo, parent)
    set_phase(c1, "blocked")
    leave_branch(parent, c1)
    r = line(repo, "next")
    assert r.returncode == 0 and "Traceback" not in r.stderr, out(r)
    assert state(c2)["phase"] == "building", out(r)
    assert state(c1)["phase"] == "blocked"


NIGHT_COMMANDS = [
    ("report",),
    ("notify",),
    ("ready", "--pr", "1"),
    ("agent", "--role", "review"),
    ("await", "--kind", "ci", "--pr", "1"),
    ("merged", "--pr", "1"),
    ("applied", "--at", "2026-01-01T00:00:00Z"),
    ("qa", "--evidence", "x", "--smoke", "pass"),
    ("park", "--kind", "other", "--op", "x", "--reason", "y", "--req", "R1"),
    ("handoff", "--task", "T1"),
    ("dispatch", "--task", "T1"),
    ("rolled-back", "--evidence", "x", "--reason", "y"),
    ("raise", "--role", "review", "--reason", "x"),
    ("lens", "--name", "x", "--found", "0", "--reproduced", "0", "--fixed", "0"),
]


@pytest.mark.parametrize("cmd", NIGHT_COMMANDS, ids=[c[0] for c in NIGHT_COMMANDS])
def test_overnight_commands_refuse_in_one_line_without_changing_state_after_the_child_spec_md_is_gone(repo, cmd):
    """overnight.py の dir を取るサブコマンドは、spec.md の無い spec のディレクトリを入口で既定で断る（朝の報告・知らせの出し直しの traceback）。"""
    c1 = blocked_first_child_left_behind(repo)
    files = {p.name: p.read_bytes() for p in c1.iterdir()}
    r = night(repo, cmd[0], str(c1), *cmd[1:])
    assert r.returncode == 1 and "Traceback" not in r.stdout + r.stderr, out(r)
    assert r.stderr.startswith("ERROR: ") and len(r.stderr.splitlines()) == 1, out(r)
    assert "spec.md が作業ツリーに無い" in r.stderr and "ブランチへ切り替えて" in r.stderr, out(r)
    assert {p.name: p.read_bytes() for p in c1.iterdir()} == files


# 入口の判定に Path.is_file を使うと、python 3.12・3.13 は権限の無いディレクトリで PermissionError を投げる（3.14 は False を返す）
PYTHONS = {**{f"python3.{v}": p for v in (12, 13) if (p := shutil.which(f"python3.{v}"))},
           f"python{sys.version_info[0]}.{sys.version_info[1]}": sys.executable}


@pytest.mark.skipif(hasattr(os, "geteuid") and os.geteuid() == 0, reason="root は権限の誤りにならない")
@pytest.mark.parametrize("exe", list(PYTHONS.values()), ids=list(PYTHONS))
def test_every_command_on_an_unreadable_spec_dir_ends_with_the_permission_error_without_traceback(repo, tmp_path, exe):
    """権限の無い spec のディレクトリ（state.json だけ・chmod 0）には、どのサブコマンドも権限の誤りを 1 行で出して終わる（Issue 195）。
    spec.md が作業ツリーに無いとは案内しない。"""
    d = tmp_path / "locked"
    d.mkdir()
    (d / "state.json").write_text("{}\n", encoding="utf-8")
    env = {**os.environ, "CLAUDE_CODE_SESSION_ID": "s1"}
    for cmd in [*DETACHED_COMMANDS, ("status",), ("goal",)]:
        os.chmod(d, 0)
        try:
            r = subprocess.run([exe, str(CLI), cmd[0], str(d), *cmd[1:]], cwd=repo, capture_output=True, text=True, env=env, timeout=60)
        finally:
            os.chmod(d, 0o755)
        assert r.returncode != 0 and "Traceback" not in r.stdout + r.stderr, (cmd, out(r))
        assert "権限が無い" in r.stderr or "Permission" in r.stdout, (cmd, out(r))
        assert "作業ツリーに無い" not in r.stdout + r.stderr, (cmd, out(r))
    assert (d / "state.json").read_text(encoding="utf-8") == "{}\n"


def lone_state_dir(tmp_path, phase):
    """state.json だけの spec のディレクトリ（spec.md が作業ツリーに無い）。"""
    d = tmp_path / "lone"
    d.mkdir()
    (d / "state.json").write_text(json.dumps({"phase": phase}) + "\n", encoding="utf-8")
    return d


def assert_refused_in_one_line(r, d, before):
    assert r.returncode != 0 and "Traceback" not in r.stdout + r.stderr, out(r)
    assert r.stderr.startswith("ERROR: ") and len(r.stderr.splitlines()) == 1, out(r)
    assert "spec.md が作業ツリーに無い" in r.stderr, out(r)
    assert (d / "state.json").read_bytes() == before


def test_light_approve_refuses_a_spec_dir_without_spec_md_in_one_line_without_changing_state(repo, tmp_path):
    d = lone_state_dir(tmp_path, "discovery")
    before = (d / "state.json").read_bytes()
    assert_refused_in_one_line(light(repo, "approve", str(d), "--source", "x"), d, before)


def test_lineup_hold_refuses_a_spec_dir_without_spec_md_in_one_line_without_changing_state(repo, tmp_path):
    d = lone_state_dir(tmp_path, "building")
    before = (d / "state.json").read_bytes()
    assert_refused_in_one_line(line(repo, "hold", str(d), "--pr", "1"), d, before)


SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
RAISE_COMMAND = ("raise", "--role", "review", "--reason", __import__("ladder").REVIEW_REASON)  # NIGHT_COMMANDS の --reason x は引数の検査で先に断られ、入口の分岐を通らない
LOCKED_COMMANDS = [("overnight.py", *c) for c in NIGHT_COMMANDS if c[0] != "raise"] + [("overnight.py", *RAISE_COMMAND), ("light.py", "approve", "--source", "x"), ("lineup.py", "hold", "--pr", "1")]


@pytest.mark.skipif(hasattr(os, "geteuid") and os.geteuid() == 0, reason="root は権限の誤りにならない")
@pytest.mark.parametrize("exe", list(PYTHONS.values()), ids=list(PYTHONS))
def test_overnight_light_and_lineup_commands_on_an_unreadable_spec_dir_end_with_the_permission_error_without_traceback(repo, tmp_path, exe):
    """権限の無い spec のディレクトリ（chmod 0）。overnight.py・light.py・lineup.py の dir を取るサブコマンドは、権限の 1 行で終わる。"""
    d = tmp_path / "locked"
    d.mkdir()
    (d / "state.json").write_text("{}\n", encoding="utf-8")
    env = {**os.environ, "CLAUDE_CODE_SESSION_ID": "s1"}
    for script, cmd, *rest in LOCKED_COMMANDS:
        os.chmod(d, 0)
        try:
            r = subprocess.run([exe, str(SCRIPTS / script), cmd, str(d), *rest], cwd=repo, capture_output=True, text=True, env=env, timeout=60)
        finally:
            os.chmod(d, 0o755)
        assert r.returncode != 0 and "Traceback" not in r.stdout + r.stderr, (script, cmd, out(r))
        assert r.stderr.startswith("ERROR: ") and "権限が無い" in r.stderr and len(r.stderr.splitlines()) == 1, (script, cmd, out(r))
    assert (d / "state.json").read_text(encoding="utf-8") == "{}\n"


def refused_child_left_behind(repo):
    """親の R1 を受け持つ子 c1 が、相談役の否の後で断られ（phase は discovery のまま）、子のブランチの外へ切り替えた後。R2 の子 c2 は done。"""
    parent = parent_goal(repo)
    c1, c2 = child_spec(repo, parent, "c1", "R1"), child_spec(repo, parent, "c2", "R2")
    set_phase(c2, "done")
    subagent_ran("fable-advisor", "承認: 否\n", asked=c1)
    touch_spec(c1)
    both_ran(asked=c1)
    r = queue_by_advisor(repo, c1)
    assert r.returncode == 1 and "lineup.py next" in r.stdout, out(r)
    assert state(c1)["phase"] == "discovery"
    leave_branch(c1)
    return parent, c1


def test_goal_command_counts_the_child_the_advisor_refused_as_the_owner_of_its_requirement_after_its_spec_md_is_gone(repo):
    parent, c1 = refused_child_left_behind(repo)
    r = run(repo, "goal", str(parent))
    assert f"R1: {c1.name}（discovery）" in r.stdout and "R1: 子なし" not in r.stdout, out(r)


def test_stop_does_not_demand_the_requirement_of_the_child_the_advisor_refused_after_its_spec_md_is_gone(repo, tmp_path):
    refused_child_left_behind(repo)
    assert stop(repo, tmp_path, human_row()).get("decision") != "block"


MISSING_COMMANDS = [("autopilot.py", *c) for c in DETACHED_COMMANDS] + [("overnight.py", *c) for c in NIGHT_COMMANDS if c[0] != "raise"] + [
    ("overnight.py", *RAISE_COMMAND),
    ("light.py", "approve", "--source", "x"), ("lineup.py", "hold", "--pr", "1")]
OWN_ERROR = {("autopilot.py", "lint"), ("autopilot.py", "size")}  # 前から自分の ERROR を 1 行で出すサブコマンド


def run_cli(repo, cmd, path):
    env = {**os.environ, "CLAUDE_CODE_SESSION_ID": "s1"}
    return subprocess.run([sys.executable, str(CLI.parent / cmd[0]), cmd[1], str(path), *cmd[2:]], cwd=repo, capture_output=True, text=True, env=env, timeout=60)


def assert_missing_line(r, cmd):
    lines = (r.stdout + r.stderr).splitlines()
    assert r.returncode != 0 and "Traceback" not in r.stdout + r.stderr, out(r)
    assert len(lines) == 1 and lines[0].startswith("ERROR: "), out(r)
    if cmd[:2] not in OWN_ERROR:
        assert "state.json が無い" in r.stderr, out(r)


@pytest.mark.parametrize("cmd", MISSING_COMMANDS, ids=[f"{c[0]}-{c[1]}" for c in MISSING_COMMANDS])
def test_commands_on_a_dir_without_state_json_end_in_one_line_without_traceback(repo, tmp_path, cmd):
    """state.json の無いディレクトリ（打ち間違いのパスなど。Issue 298）には、どの CLI も 1 行の ERROR で終わり、ディレクトリに何も書かない。
    lint・size は前から自分の ERROR を出し、ほかは state.json が無いことを出す。"""
    d = tmp_path / "missing"
    d.mkdir()
    assert_missing_line(run_cli(repo, cmd, d), cmd)
    assert list(d.iterdir()) == []


@pytest.mark.parametrize("cmd", MISSING_COMMANDS, ids=[f"{c[0]}-{c[1]}" for c in MISSING_COMMANDS])
def test_commands_on_a_file_path_end_in_one_line_without_traceback(repo, tmp_path, cmd):
    """ディレクトリの代わりにファイル（spec.md など）を渡しても、どの CLI も 1 行の ERROR で終わり、ファイルを変えない。"""
    f = tmp_path / "spec.md"
    f.write_text("# x\n", encoding="utf-8")
    assert_missing_line(run_cli(repo, cmd, f), cmd)
    assert f.read_text(encoding="utf-8") == "# x\n"


@pytest.mark.parametrize("exc", [FileNotFoundError, NotADirectoryError])
@pytest.mark.parametrize("make_dir", [True, False], ids=["state.json のある dir", "dir を取らない"])
def test_enter_reraises_missing_path_errors_outside_a_dir_without_state_json(tmp_path, make_dir, exc):
    """state.json のあるディレクトリと、ディレクトリを取らないサブコマンドの FileNotFoundError・NotADirectoryError は、1 行にせずそのまま投げる。"""
    import argparse
    import state as st
    if make_dir:
        (tmp_path / "state.json").write_text("{}\n", encoding="utf-8")
        (tmp_path / "spec.md").write_text("# x\n", encoding="utf-8")
    a = argparse.Namespace(cmd="x", **({"dir": str(tmp_path)} if make_dir else {}))

    def boom(_):
        code = errno.ENOENT if exc is FileNotFoundError else errno.ENOTDIR
        raise exc(code, os.strerror(code), str(tmp_path / "other.txt"))
    with pytest.raises(exc):
        st.enter(boom, a)


OTHER_TREE_COMMANDS = [c for c in MISSING_COMMANDS if c[:2] not in OWN_ERROR | {("autopilot.py", "block")}]  # block は state.json より先に spec.md の要件を見て自分の 1 行で断る


@pytest.mark.parametrize("cmd", OTHER_TREE_COMMANDS, ids=[f"{c[0]}-{c[1]}" for c in OTHER_TREE_COMMANDS])
def test_commands_on_a_spec_dir_of_another_worktree_name_the_worktree_not_the_path(repo, tmp_path, cmd):
    """spec.md はあるが state.json は無い spec のディレクトリ（spec を init していない作業ツリー）では、パスの打ち間違いではなく作業ツリーを案内する。"""
    d = tmp_path / "other-worktree"
    d.mkdir()
    (d / "spec.md").write_text("# x\n", encoding="utf-8")
    r = run_cli(repo, cmd, d)
    lines = (r.stdout + r.stderr).splitlines()
    assert r.returncode != 0 and "Traceback" not in r.stdout + r.stderr, out(r)
    assert len(lines) == 1 and "がこの作業ツリーに無い" in r.stderr and "パスを確かめる" not in r.stderr, out(r)
    assert sorted(p.name for p in d.iterdir()) == ["spec.md"]


@pytest.mark.parametrize("cmd", [("autopilot.py", "lint"), ("autopilot.py", "goal"), ("autopilot.py", "status")], ids=["lint", "goal", "status"])
def test_lint_goal_and_status_on_a_spec_dir_of_another_worktree_print_the_missing_line(repo, tmp_path, cmd):
    """spec.md はあるが state.json は無いディレクトリ（Issue 306）。lint・goal・status も、enter と同じ state.missing_line の 1 行で終わる。"""
    import state as st
    d = tmp_path / "other-worktree"
    d.mkdir()
    (d / "spec.md").write_text("# x\n", encoding="utf-8")
    r = run_cli(repo, cmd, d)
    assert r.returncode != 0 and (r.stdout + r.stderr).splitlines() == [st.missing_line(str(d))], out(r)


def test_stop_does_not_demand_next_nor_a_new_child_for_queued_children_whose_spec_md_is_gone(repo, tmp_path):
    """Issue 370: spec.md の無い queued の子は lineup.py next が待たせる。Stop hook は next も、目的の spec の残り（子を作る）も求めない。
    相談役で承認した子（state.json に parent がある）で確かめる。"""
    parent = parent_goal(repo)
    c1, c2 = queued_children(repo, parent)
    leave_branch(c1, c2)
    res = stop(repo, tmp_path, human_row())
    assert res.get("decision") != "block", res


def test_stop_does_not_demand_a_new_child_for_a_child_the_person_queued_whose_spec_md_is_gone(repo, tmp_path):
    """人が承認した子（state.json に parent が無く、spec.md が無いと親とのつながりが読めない）でも、子を作らせない。"""
    parent = parent_goal(repo)
    c1, c2 = child_spec(repo, parent, "c1", "R1"), child_spec(repo, parent, "c2", "R2")
    time.sleep(0.02)
    user_says(repo, prompt="OK")
    for d in (c1, c2):
        assert run(repo, "approve", str(d), "--by", "OK", "--queue").returncode == 0
    leave_branch(c1, c2)
    res = stop(repo, tmp_path, human_row())
    assert res.get("decision") != "block", res


def test_stop_does_not_demand_the_requirement_without_a_child_while_a_queued_child_spec_md_is_gone(repo, tmp_path):
    """相談役で承認した子（state.json の parent で要件を読める）でも、spec.md が無い queued の間は、子の無い要件 R2 の求めも出さない。
    残りの数え方は、人が承認した子の spec.md が無いと、その子を黙って飛ばす（#376）。それを直すまで、待ちの間は求めない側に倒す。"""
    parent = parent_goal(repo)
    c1 = child_spec(repo, parent, "c1", "R1")
    time.sleep(0.02)
    both_ran(asked=c1)
    assert queue_by_advisor(repo, c1).returncode == 0
    leave_branch(c1)
    res = stop(repo, tmp_path, human_row())
    assert res.get("decision") != "block", res


@pytest.mark.parametrize("gone", [False, True])
def test_stop_waits_on_a_queued_child_without_spec_md_even_when_its_dependency_is_blocked(repo, tmp_path, gone):
    """依る spec が block で着手できない queued の子 c1 は、spec.md があれば待ちに数えず子の無い要件 R2 を求め（対照）、
    spec.md が無ければ、依る spec を見る前に待ちに数えて求めない。"""
    parent = parent_goal(repo)
    c0 = child_spec(repo, parent, "c0", "R1")
    both_ran(asked=c0)
    assert queue_by_advisor(repo, c0).returncode == 0
    c1 = child_spec(repo, parent, "c1", "R1", extra=f"\n- 依る spec: {c0.name}")
    (c1 / "spec.md").write_text((c1 / "spec.md").read_text(encoding="utf-8").replace("- 大きさ: S", "- 大きさ: M"), encoding="utf-8")
    time.sleep(0.02)
    both_ran(asked=c1)
    r = queue_by_advisor(repo, c1)
    assert r.returncode == 0, out(r)
    set_phase(c0, "blocked")
    if gone:
        leave_branch(c1)
    res = stop(repo, tmp_path, human_row())
    if gone:
        assert res.get("decision") != "block", res
    else:
        assert res.get("decision") == "block" and "R2" in res["reason"], res
