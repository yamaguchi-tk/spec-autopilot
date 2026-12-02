"""autopilot.py goal <親>（受け持ちの表と、親の done）を、入口（CLI）から通して確かめる。
親は、要件が全部どれかの子の `- 親の要件:` に挙がり、挙げた子が全部 done のときだけ done になる。"""
import json
import os
import subprocess
import sys
from pathlib import Path

from test_autopilot import CLI, run, state, repo  # noqa: F401
from test_goal_child import child_spec, parent_goal


def set_phase(d, phase):
    s = state(d)
    s["phase"] = phase
    (d / "state.json").write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")


def rows():
    f = Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "runs.jsonl"
    return [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []


def family(repo, children):
    """親と、(phase, 親の要件) ごとの子。"""
    parent = parent_goal(repo)
    ds = []
    for i, (phase, reqs) in enumerate(children):
        d = child_spec(repo, parent, slug=f"child{i}", reqs=reqs)
        set_phase(d, phase)
        ds.append(d)
    return parent, ds


def test_goal_marks_the_parent_done_when_every_requirement_has_a_done_child(repo):
    parent, (a, b) = family(repo, [("done", "R1"), ("done", "R2")])
    r = run(repo, "goal", str(parent))
    assert r.returncode == 0, r.stdout + r.stderr
    assert "R1" in r.stdout and a.name in r.stdout and "R2" in r.stdout and b.name in r.stdout
    s = state(parent)
    assert s["phase"] == "done" and isinstance(s["done_at"], float) and s["goal"]["by"] == "目的 OK"
    (row,) = rows()
    assert row["kind"] == "done" and row["spec"] == parent.name
    assert isinstance(row["active_min"], float)  # 親に approved_at が無いので、目的の承認の時刻から数える


def test_goal_accepts_one_child_that_covers_several_requirements(repo):
    parent, _ = family(repo, [("done", "R1、R2")])
    assert run(repo, "goal", str(parent)).returncode == 0
    assert state(parent)["phase"] == "done"


def test_goal_refuses_while_a_child_is_not_done_and_names_it(repo):
    parent, (a, b) = family(repo, [("done", "R1"), ("queued", "R2")])
    r = run(repo, "goal", str(parent))
    assert r.returncode == 1 and "ERROR" in r.stdout
    assert b.name in r.stdout and "queued" in r.stdout
    assert state(parent)["phase"] == "discovery" and "done_at" not in state(parent)
    assert rows() == []


def test_goal_refuses_a_requirement_no_child_takes(repo):
    parent, _ = family(repo, [("done", "R1")])
    r = run(repo, "goal", str(parent))
    assert r.returncode == 1 and "ERROR" in r.stdout and "R2" in r.stdout and "子が無い" in r.stdout
    assert state(parent)["phase"] == "discovery" and rows() == []


def test_goal_lists_both_a_missing_requirement_and_a_child_that_is_not_done(repo):
    parent, (a,) = family(repo, [("building", "R1")])
    r = run(repo, "goal", str(parent))
    assert r.returncode == 1 and "R2" in r.stdout and "子が無い" in r.stdout and a.name in r.stdout and "building" in r.stdout


def test_goal_ignores_children_of_another_parent_and_a_child_with_a_broken_requirement_line(repo):
    parent, _ = family(repo, [("done", "R1")])
    other = parent_goal(repo, "other")
    stray = child_spec(repo, other, slug="stray", reqs="R2")
    set_phase(stray, "done")
    broken = child_spec(repo, parent, slug="broken", reqs="R2、")
    set_phase(broken, "done")
    r = run(repo, "goal", str(parent))
    assert r.returncode == 1 and "R2" in r.stdout and "子が無い" in r.stdout
    assert state(parent)["phase"] == "discovery"


def test_goal_refuses_a_spec_that_was_not_approved_as_a_goal(repo):
    from test_autopilot import init_spec
    d = init_spec(repo, "plain")
    r = run(repo, "goal", str(d))
    assert r.returncode == 1 and "目的として承認されていない" in r.stdout
    assert state(d)["phase"] == "discovery"


def test_goal_on_a_done_parent_adds_no_second_row(repo):
    parent, _ = family(repo, [("done", "R1、R2")])
    assert run(repo, "goal", str(parent)).returncode == 0
    done_at = state(parent)["done_at"]
    assert run(repo, "goal", str(parent)).returncode == 0
    assert len(rows()) == 1 and state(parent)["done_at"] == done_at


def test_goal_reads_the_children_at_call_time(repo):
    """前の呼び出しの表を持ち回さない: 子が done になった後の呼び出しで通る。"""
    parent, (a,) = family(repo, [("queued", "R1、R2")])
    assert run(repo, "goal", str(parent)).returncode == 1
    set_phase(a, "done")
    assert run(repo, "goal", str(parent)).returncode == 0


def test_two_goal_calls_at_once_write_one_done_row(repo):
    parent, _ = family(repo, [("done", "R1、R2")])
    env = {**os.environ, "CLAUDE_CODE_SESSION_ID": "s1"}
    ps = [subprocess.Popen([sys.executable, str(CLI), "goal", str(parent)], cwd=repo, env=env, stdout=subprocess.PIPE, text=True) for _ in range(4)]
    assert [p.wait() for p in ps] == [0, 0, 0, 0]
    assert len(rows()) == 1 and state(parent)["phase"] == "done"


def unreadable_child_result(repo, what):
    parent, (a, b) = family(repo, [("done", "R1"), ("done", "R2")])
    if what == "state":
        (b / "state.json").write_text("{broken", encoding="utf-8")
    else:
        (b / "spec.md").write_bytes(b"\xff\xfe\x00broken")
    return parent, b, run(repo, "goal", str(parent))


def test_goal_names_a_child_whose_state_json_cannot_be_read_and_does_not_finish_the_parent(repo):
    parent, b, r = unreadable_child_result(repo, "state")
    assert r.returncode == 1 and f"ERROR: {b.name} が読めない（JSONDecodeError）" in r.stdout, r.stdout + r.stderr
    assert state(parent)["phase"] == "discovery" and "done_at" not in state(parent) and rows() == []


def test_goal_names_a_child_whose_spec_md_cannot_be_read_and_does_not_finish_the_parent(repo):
    parent, b, r = unreadable_child_result(repo, "spec")
    assert r.returncode == 1 and f"ERROR: {b.name} が読めない（UnicodeDecodeError）" in r.stdout, r.stdout + r.stderr
    assert state(parent)["phase"] == "discovery" and "done_at" not in state(parent) and rows() == []


def test_goal_names_a_child_whose_state_json_is_not_an_object(repo):
    parent, (a,) = family(repo, [("done", "R1、R2")])
    (a / "state.json").write_text("[1]", encoding="utf-8")
    r = run(repo, "goal", str(parent))
    assert r.returncode == 1 and f"ERROR: {a.name} が読めない（ValueError）" in r.stdout, r.stdout + r.stderr
    assert state(parent)["phase"] == "discovery"


def test_goal_leaves_no_file_in_the_spec_directory(repo):
    parent, (a, b) = family(repo, [("done", "R1"), ("queued", "R2")])
    before = sorted(x.name for x in parent.iterdir())
    assert run(repo, "goal", str(parent)).returncode == 1
    assert sorted(x.name for x in parent.iterdir()) == before
    set_phase(b, "done")
    assert run(repo, "goal", str(parent)).returncode == 0
    assert sorted(x.name for x in parent.iterdir()) == before


def test_goal_on_a_missing_directory_is_one_error_line_not_a_traceback(repo):
    r = run(repo, "goal", str(repo / "docs" / "specs" / "2026-01-01-nothing"))
    assert r.returncode == 1 and r.stdout.startswith("ERROR") and "2026-01-01-nothing" in r.stdout, r.stdout + r.stderr
    assert "Traceback" not in r.stderr and r.stdout.count("\n") == 1


def test_goal_lists_the_requirements_in_the_order_of_the_parent_spec(repo):
    parent = parent_goal(repo)
    ids = ["R7", "R3", "R9", "R1", "R5", "R8", "R2", "R6", "R4"]
    spec = (parent / "spec.md").read_text(encoding="utf-8")
    old = spec[spec.index("- R1:"):spec.index("## 非目標")]
    (parent / "spec.md").write_text(spec.replace(old, "".join(f"- {r}: 要件 {r} を満たす。\n" for r in ids) + "\n"), encoding="utf-8")
    child_spec(repo, parent, slug="all", reqs="、".join(sorted(ids)))
    r = run(repo, "goal", str(parent))
    assert r.returncode == 1, r.stdout + r.stderr  # 子が queued でなく discovery のままなので done にならない
    assert [x.split(":")[0] for x in r.stdout.splitlines() if x.startswith("R")] == ids


def test_goal_does_not_read_a_child_done_only_on_its_own_branch_and_never_calls_gh(repo, tmp_path, monkeypatch):
    """子の done が子のブランチにだけあり、作業ツリーは building のとき、goal は親を done にせず、gh も git show も使わない。"""
    fake = tmp_path / "fakebin"
    fake.mkdir()
    (fake / "gh").write_text(f"#!/bin/sh\necho \"$@\" >> {tmp_path / 'gh.log'}\nexit 1\n", encoding="utf-8")
    (fake / "gh").chmod(0o755)
    monkeypatch.setenv("PATH", f"{fake}{os.pathsep}{os.environ['PATH']}")
    parent, (a,) = family(repo, [("building", "R1、R2")])
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]

    def g(*args):
        subprocess.run([*git, *args], cwd=repo, check=True, capture_output=True)
    g("symbolic-ref", "HEAD", "refs/heads/main")
    g("add", "-Af")
    g("commit", "-qm", "base")
    g("checkout", "-q", "-b", "child-branch")
    set_phase(a, "done")
    st = state(a)
    st["merges"] = [{"pr": 10, "at": 1.0, "sha": f"{10:040x}", "head": "h"}]
    (a / "state.json").write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
    g("commit", "-qam", "done")
    g("checkout", "-q", "main")
    r = run(repo, "goal", str(parent))
    assert r.returncode == 1 and "ERROR" in r.stdout, r.stdout + r.stderr
    assert "building" in r.stdout and "ブランチ" not in r.stdout
    assert state(parent)["phase"] == "discovery" and state(a)["phase"] == "building"
    assert not (tmp_path / "gh.log").exists()
