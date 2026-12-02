"""評価の後の、振る舞いを変えない直し（コメントだけなど）を、理由つきで記録したときだけ評価役を回し直さずに通す。
中身は字句で見分けない（見分ける形を足し続けることになり閉じない）。記録は今の HEAD の sha にだけ効き、報告に必ず出る。"""
import subprocess

from test_autopilot import approved, hand_off, make_done, repo, run, state  # noqa: F401
from test_overnight import GIT, checks, ci_await, full_spec, gh, git_head, night, wait_for_deploy  # noqa: F401

REVISIT = "評価役を回し直す"


def commit_code(repo, d, text="// コメントだけ直した\n"):
    """実装役の直し（dispatch → commit → handoff）。"""
    (repo / "core.js").write_text(text, encoding="utf-8")
    hand_off(repo, d)


def main_commits(repo, text="// main が書いた\n"):
    (repo / "core.js").write_text(text, encoding="utf-8")
    subprocess.run(["git", "add", "-A", "--", ".", ":(exclude)docs/specs"], cwd=repo, check=True)
    subprocess.run([*GIT, "commit", "-qm", "x"], cwd=repo, check=True)


def test_a_code_change_after_the_review_is_refused_until_declared(repo):
    d = approved(repo)
    make_done(repo, d)
    commit_code(repo, d)
    assert REVISIT in run(repo, "check", str(d)).stdout
    r = night(repo, "unchanged", str(d), "--reason", "コメントだけの直し")
    assert r.returncode == 0, r.stdout + r.stderr
    assert REVISIT not in run(repo, "check", str(d)).stdout
    (x,) = state(d)["unchanged"]
    assert x["to"] == git_head(repo) and x["reason"] == "コメントだけの直し" and x["files"] == ["core.js"]


def test_the_declaration_covers_only_the_head_it_was_made_on(repo):
    d = approved(repo)
    make_done(repo, d)
    commit_code(repo, d)
    night(repo, "unchanged", str(d), "--reason", "コメントだけ")
    main_commits(repo, "x = 1\n")
    assert REVISIT in run(repo, "check", str(d)).stdout


def test_unchanged_needs_a_reason_and_a_change_after_the_review(repo):
    d = approved(repo)
    make_done(repo, d)
    assert night(repo, "unchanged", str(d), "--reason", "x").returncode != 0  # HEAD はレビューの sha のまま
    commit_code(repo, d)
    assert night(repo, "unchanged", str(d), "--reason", " ").returncode != 0
    assert "unchanged" not in state(d)


def test_ready_takes_a_declared_head_and_the_report_shows_it(repo, gh):
    d = full_spec(repo)
    make_done(repo, d)
    wait_for_deploy(d)
    commit_code(repo, d)
    head = git_head(repo)
    night(repo, "unchanged", str(d), "--reason", "コメントだけの直し")
    gh.answers("pr view", [{"out": {"state": "OPEN", "headRefOid": head}}])
    gh.answers("pr checks", [checks("pass")])
    assert ci_await(repo, d).returncode == 0
    r = night(repo, "ready", str(d), "--pr", "7")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "コメントだけの直し" in night(repo, "report", str(d)).stdout


def test_unchanged_refuses_a_commit_that_did_not_go_through_a_handoff(repo):
    d = approved(repo)
    make_done(repo, d)
    main_commits(repo)
    r = night(repo, "unchanged", str(d), "--reason", "コメントだけ")
    assert r.returncode == 1 and "handoff" in r.stdout
    assert "unchanged" not in state(d)


def test_moving_code_into_tests_after_the_review_is_counted(repo):
    d = approved(repo)
    make_done(repo, d)
    (repo / "core.js").write_text("x = 1\n", encoding="utf-8")
    hand_off(repo, d)
    run(repo, "review", str(d), "--high", "none")
    (repo / "tests").mkdir()
    subprocess.run(["git", "mv", "core.js", "tests/core.js"], cwd=repo, check=True)
    subprocess.run([*GIT, "commit", "-qm", "mv"], cwd=repo, check=True)
    assert REVISIT in run(repo, "check", str(d)).stdout


def test_unchanged_refuses_when_a_reviewer_launch_is_not_recorded(repo):
    import json
    import time
    d = approved(repo)
    make_done(repo, d)
    commit_code(repo, d)
    s = state(d)
    s["review_launches"] = [time.time() + 1]
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")
    assert night(repo, "unchanged", str(d), "--reason", "x").returncode == 1
    assert "unchanged" not in state(d)


def test_unchanged_refuses_more_than_one_dispatch_after_the_review(repo):
    d = approved(repo)
    make_done(repo, d)
    commit_code(repo, d)
    commit_code(repo, d, "// もう一度\n")
    assert night(repo, "unchanged", str(d), "--reason", "x").returncode == 1
    assert "unchanged" not in state(d)
