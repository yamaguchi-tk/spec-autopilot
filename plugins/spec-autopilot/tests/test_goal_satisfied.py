"""autopilot.py goal <親> --satisfied R<n> --by "<どこで満たしたか>"（別の PR で満たした要件を記録して親を done にする）を、入口（CLI）から通して確かめる。"""
import os
import subprocess
import sys

import pytest

from test_autopilot import CLI, PLUGIN, repo, run, state, user_says  # noqa: F401
from test_goal_child import parent_goal
from test_goal_done import family, rows

sys.path.insert(0, str(PLUGIN / "scripts"))
import autopilot  # noqa: E402
import goal  # noqa: E402
from session import record_spec, recorded_specs  # noqa: E402


def decided(repo, parent, *args):
    """人が「別の PR で満たした」と決めた発言の後で、goal を打つ。"""
    user_says(repo, prompt="R2 は PR 1 で満たした")
    return run(repo, "goal", str(parent), *args)


def recorded_family(repo, children):
    """family に、親と子をこのセッション（s1）の記録に足したもの。"""
    parent, ds = family(repo, children)
    for d in (parent, *ds):
        record_spec(d, "s1")
    return parent, ds


def recorded():
    return [p.name for p in recorded_specs("s1")]


def test_goal_satisfied_marks_the_parent_done_and_records_the_pr(repo):
    parent, (a, b) = family(repo, [("done", "R1"), ("queued", "R2")])
    r = decided(repo, parent, "--satisfied", "R2", "--by", "PR 1")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "別の PR で満たした（PR 1）" in r.stdout
    s = state(parent)
    assert s["phase"] == "done" and isinstance(s["done_at"], float)
    (entry,) = s["satisfied_elsewhere"]
    assert entry["req"] == "R2" and entry["by"] == "PR 1" and isinstance(entry["at"], float)
    (row,) = rows()
    assert row["kind"] == "done" and row["spec"] == parent.name


def test_goal_satisfied_accepts_a_requirement_no_child_takes(repo):
    parent, _ = family(repo, [("done", "R1")])
    r = decided(repo, parent, "--satisfied", "R2", "--by", "PR 1")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(parent)["phase"] == "done" and state(parent)["satisfied_elsewhere"][0]["req"] == "R2"


def test_goal_satisfied_takes_several_requirements_and_masks_the_local_path_in_by(repo):
    parent, _ = family(repo, [("queued", "R1"), ("queued", "R2")])
    r = decided(repo, parent, "--satisfied", "R1", "--satisfied", "R2", "--by", f"{repo}/docs の PR 1")
    assert r.returncode == 0, r.stdout + r.stderr
    got = state(parent)["satisfied_elsewhere"]
    assert [e["req"] for e in got] == ["R1", "R2"] and all(e["by"] == "<repo>/docs の PR 1" for e in got)
    assert str(repo) not in r.stdout


def test_goal_satisfied_still_refuses_the_other_requirements_and_leaves_the_session_record(repo):
    parent, (a, b) = recorded_family(repo, [("queued", "R1、R2"), ("queued", "R2")])
    before = recorded()
    r = decided(repo, parent, "--satisfied", "R2", "--by", "PR 1")
    assert r.returncode == 1 and "ERROR" in r.stdout and a.name in r.stdout and "R1" in r.stdout
    s = state(parent)
    assert s["phase"] == "discovery" and "satisfied_elsewhere" not in s and rows() == []
    assert recorded() == before and a.name in recorded() and b.name in recorded()  # R1 も受け持つ子 a も、取り下げない


def test_goal_satisfied_withdraws_the_not_done_child_from_the_session_record_and_keeps_its_files(repo):
    parent, (a, b) = recorded_family(repo, [("done", "R1"), ("queued", "R2")])
    assert b.name in recorded() and a.name in recorded()
    r = decided(repo, parent, "--satisfied", "R2", "--by", "PR 1")
    assert r.returncode == 0, r.stdout + r.stderr
    assert b.name in r.stdout and "取り下げ" in r.stdout
    assert b.name not in recorded() and parent.name not in recorded()
    assert (b / "spec.md").is_file() and state(b)["phase"] == "queued"


def test_goal_satisfied_withdraws_a_child_that_takes_only_satisfied_requirements_and_keeps_the_done_one(repo):
    parent, (a, b) = recorded_family(repo, [("done", "R1"), ("queued", "R2、R3")])
    spec = (parent / "spec.md").read_text(encoding="utf-8")
    (parent / "spec.md").write_text(spec.replace("\n## 非目標", "- R3: 三つ目。\n\n## 非目標", 1), encoding="utf-8")
    r = decided(repo, parent, "--satisfied", "R2", "--satisfied", "R3", "--by", "PR 1")
    assert r.returncode == 0, r.stdout + r.stderr
    assert b.name in r.stdout and b.name not in recorded()
    assert a.name in recorded() and a.name not in r.stdout.split("取り下げ")[-1]  # done の子は取り下げの対象ではない


def test_goal_satisfied_refuses_without_a_human_prompt_after_the_goal_approval(repo):
    parent, _ = family(repo, [("done", "R1"), ("queued", "R2")])
    before = (parent / "state.json").read_bytes()
    r = run(repo, "goal", str(parent), "--satisfied", "R2", "--by", "PR 1")
    assert r.returncode != 0 and "人の発言" in r.stdout + r.stderr
    assert (parent / "state.json").read_bytes() == before and rows() == []


def test_goal_satisfied_refuses_a_requirement_the_parent_does_not_have(repo):
    parent, _ = family(repo, [("done", "R1"), ("done", "R2")])
    before = (parent / "state.json").read_bytes()
    r = decided(repo, parent, "--satisfied", "R9", "--by", "PR 1")
    assert r.returncode == 1 and "ERROR" in r.stdout and "R9" in r.stdout
    assert (parent / "state.json").read_bytes() == before and rows() == []


def test_goal_satisfied_without_by_stops_on_the_arguments(repo):
    parent, _ = family(repo, [("done", "R1"), ("queued", "R2")])
    before = (parent / "state.json").read_bytes()
    r = decided(repo, parent, "--satisfied", "R2")
    assert r.returncode == 2 and "--by" in r.stderr
    assert (parent / "state.json").read_bytes() == before


# #247 の low の直し。範囲: goal の --by だけを引数の誤りで止める・goal.at の OverflowError を読めないとみなす・child_errors の否を数える起点を goal_at で読む（読めない at は 0 から全部数える）・--satisfied は門が使った goal.at とロックの中の goal.at が同じときだけ通す。
# 想定する脅威: 事故（手で壊した state.json・打ち間違えた引数）だけ。やらないこと: 門の基準（goal.at）と goal.remaining の判定を変えない。
def test_goal_by_without_satisfied_stops_on_the_arguments(repo):
    """--satisfied の無い --by は、黙って捨てずに引数の誤りで止める。"""
    parent, _ = family(repo, [("done", "R1"), ("queued", "R2")])
    before = (parent / "state.json").read_bytes()
    r = decided(repo, parent, "--by", "PR 1")
    assert r.returncode == 2 and "--by は --satisfied と一緒に使う" in r.stderr
    assert (parent / "state.json").read_bytes() == before and rows() == []


def test_goal_without_satisfied_points_to_the_satisfied_path_when_a_child_is_not_done(repo):
    parent, _ = family(repo, [("done", "R1"), ("queued", "R2")])
    r = run(repo, "goal", str(parent))
    assert r.returncode == 1 and "--satisfied" in r.stdout and "--by" in r.stdout


def test_two_satisfied_goal_calls_at_once_write_one_done_row(repo):
    parent, _ = family(repo, [("done", "R1"), ("queued", "R2")])
    user_says(repo, prompt="R2 は PR 1 で満たした")
    env = {**os.environ, "CLAUDE_CODE_SESSION_ID": "s1"}
    cmd = [sys.executable, str(CLI), "goal", str(parent), "--satisfied", "R2", "--by", "PR 1"]
    ps = [subprocess.Popen(cmd, cwd=repo, env=env, stdout=subprocess.PIPE, text=True) for _ in range(4)]
    assert [p.wait() for p in ps] == [0, 0, 0, 0]
    assert len(rows()) == 1 and len(state(parent)["satisfied_elsewhere"]) == 1


def test_main_passes_satisfied_and_by_to_goal_cmd(monkeypatch):
    seen = []
    monkeypatch.setattr(goal, "cmd", lambda a: seen.append(a) or 0)
    assert autopilot.main(["goal", "no-such-dir", "--satisfied", "R1", "--satisfied", "R2", "--by", "PR 1"]) == 0
    assert seen[0].satisfied == ["R1", "R2"] and seen[0].by == "PR 1"
    assert autopilot.main(["goal", "no-such-dir"]) == 0
    assert seen[1].satisfied is None and seen[1].by is None


def set_goal_at(parent, *drop_or_set):
    """親の state.json の goal.at を消す（引数なし）か、渡した値に差し替える（NaN も書ける）。"""
    s = state(parent)
    s["goal"].pop("at")
    if drop_or_set:
        s["goal"]["at"] = drop_or_set[0]
    (parent / "state.json").write_text(__import__("json").dumps(s, ensure_ascii=False), encoding="utf-8")


UNREADABLE_AT = [(), (None,), ("abc",), ("123",), (True,), ([1],), (float("nan"),), (float("inf"),), (10 ** 400,), (-(10 ** 402),)]


@pytest.mark.parametrize("at", UNREADABLE_AT, ids=["missing", "null", "text", "numeric-text", "bool", "list", "nan", "inf", "huge-int", "huge-negative-int"])
def test_goal_satisfied_refuses_a_parent_whose_goal_at_is_unreadable_even_after_a_human_prompt(repo, at):
    """R3: goal.at が読めない親は、前の発言（承認の前のもの）を「承認の後の発言」に数えさせず、--satisfied を断る。"""
    parent, _ = family(repo, [("done", "R1"), ("queued", "R2")])
    set_goal_at(parent, *at)
    before = (parent / "state.json").read_bytes()
    r = run(repo, "goal", str(parent), "--satisfied", "R2", "--by", "PR 1")
    assert r.returncode != 0 and "goal.at" in r.stdout + r.stderr
    r = decided(repo, parent, "--satisfied", "R2", "--by", "PR 1")
    assert r.returncode != 0 and "goal.at" in r.stdout + r.stderr
    assert (parent / "state.json").read_bytes() == before and state(parent)["phase"] == "discovery" and rows() == []


def test_goal_without_satisfied_still_works_when_goal_at_is_missing(repo):
    parent, _ = family(repo, [("done", "R1"), ("done", "R2")])
    set_goal_at(parent)
    r = run(repo, "goal", str(parent))
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(parent)["phase"] == "done"


def test_goal_satisfied_refuses_a_relative_parent_path_without_a_human_prompt(repo):
    parent, _ = family(repo, [("done", "R1"), ("queued", "R2")])
    before = (parent / "state.json").read_bytes()
    r = run(repo, "goal", str(parent.relative_to(repo)), "--satisfied", "R2", "--by", "PR 1")
    assert r.returncode != 0 and "人の発言" in r.stdout + r.stderr
    assert (parent / "state.json").read_bytes() == before and state(parent)["phase"] == "discovery" and rows() == []


def test_goal_satisfied_refuses_when_the_goal_at_differs_from_the_one_the_gate_used(repo, capsys):
    """門（main）が使った目的の承認の時刻と、ロックの中で読んだ goal.at が違えば（間に approve --goal が書いた）、--satisfied を断る。"""
    parent, _ = family(repo, [("done", "R1"), ("queued", "R2")])
    at = state(parent)["goal"]["at"]
    before = (parent / "state.json").read_bytes()
    ns = __import__("argparse").Namespace
    for gate_at in (None, at - 1):
        assert goal.cmd(ns(dir=str(parent), satisfied=["R2"], by="PR 1", gate_at=gate_at)) != 0
        said = capsys.readouterr().out  # R4: 門の後に変わった場合と、門の時点で読めなかった場合のどちらにも当たる文
        assert "確かめたときに使った時刻と違う" in said and "書き換えた" in said and "読めなかった" in said
        assert (parent / "state.json").read_bytes() == before and rows() == []
    assert goal.cmd(ns(dir=str(parent), satisfied=["R2"], by="PR 1", gate_at=at)) == 0
    assert state(parent)["phase"] == "done"


def test_main_gives_goal_cmd_the_goal_at_the_gate_used(repo, monkeypatch):
    parent, _ = family(repo, [("done", "R1"), ("queued", "R2")])
    user_says(repo, prompt="R2 は PR 1 で満たした")
    seen = []
    monkeypatch.setattr(goal, "cmd", lambda a: seen.append(a) or 0)
    monkeypatch.chdir(repo)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "s1")
    assert autopilot.main(["goal", str(parent), "--satisfied", "R2", "--by", "PR 1"]) == 0
    assert seen[0].gate_at == state(parent)["goal"]["at"]
