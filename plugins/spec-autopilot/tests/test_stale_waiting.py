"""#248: 依る spec A を block から戻したら、A の block を待つ後の spec B の古い waiting_on を消す。入口（CLI）から通して確かめる。"""
import subprocess
import sys

import pytest

from test_advisor_approval import both_ran, by_advisor
from test_autopilot import PLUGIN, repo, run, state, user_says  # noqa: F401
from test_lineup import line, queue, spec, waits_with
from test_outside_resume import edit


def blocked_pair(repo, outside=False):
    """a・b・c を承認し、a に着手して block、c が依る x も block にして、next で b・c に待ちを書かせる。(a, b, c)。"""
    a = spec(repo, "a")
    x = spec(repo, "x")
    queue(repo, a, x)
    b = spec(repo, "b", after=a, size="M")
    c = spec(repo, "c", after=x, size="M")
    queue(repo, b, c)
    assert line(repo, "next").returncode == 0  # a に着手
    extra = ["--outside"] if outside else []
    for d in (a, x):
        r = run(repo, "block", str(d), "--req", "R1", "--reason", "差分の外のテストが赤い", "--evidence", "ci", *extra)
        assert r.returncode == 0, r.stdout + r.stderr
        assert line(repo, "next").returncode == 0  # a が block → x に着手、x が block → b・c が待つ
    waits_with(b, a.name)
    waits_with(c, x.name)
    return a, b, c


def shows_no_wait(repo, b):
    assert "waiting_on" not in state(b), state(b)
    status = run(repo, "status", str(b)).stdout
    assert "着手待ち" not in status and "今は待つ" not in status, status
    report = subprocess.run([sys.executable, str(PLUGIN / "scripts" / "overnight.py"), "report", str(b)], cwd=repo, capture_output=True, text=True)
    assert report.returncode == 0 and "今は待つ" not in report.stdout and "着手待ち" not in report.stdout, report.stdout + report.stderr


@pytest.mark.parametrize("queue_flag, session", [([], "s1"), (["--queue"], "s1"), ([], "s2"), (["--queue"], "s2")])
def test_approving_a_blocked_dependency_again_clears_the_waiting_on_of_the_spec_waiting_for_it(repo, queue_flag, session):
    a, b, c = blocked_pair(repo)
    before_c = state(c)["waiting_on"]
    user_says(repo, session=session)
    r = run(repo, "approve", str(a), "--by", "OK", *queue_flag, session=session)
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(a)["phase"] in ("building", "queued")
    shows_no_wait(repo, b)
    assert state(c)["waiting_on"] == before_c  # a に依らない c の待ちは残る


def test_approve_by_advisor_clears_the_waiting_on_of_the_spec_waiting_for_the_dependency(repo):
    a, b, c = blocked_pair(repo)
    edit(a, "休憩中に遊べる", "休憩中に手軽に遊べる")
    both_ran(asked=a)
    r = by_advisor(repo, a)
    assert r.returncode == 0, r.stdout + r.stderr
    shows_no_wait(repo, b)
    waits_with(c, "block")


def test_resume_of_an_outside_block_clears_the_waiting_on_of_the_spec_waiting_for_the_dependency(repo):
    a, b, c = blocked_pair(repo, outside=True)
    before_c = state(c)["waiting_on"]
    r = run(repo, "resume", str(a))
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(a)["phase"] == "building"
    shows_no_wait(repo, b)
    assert state(c)["waiting_on"] == before_c


def test_clearing_does_not_stop_the_approval_when_lineup_after_json_cannot_be_read(repo, tmp_path):
    a, b, c = blocked_pair(repo)
    (tmp_path / ".autopilot-home" / "lineup-after.json").write_text("{broken", encoding="utf-8")
    user_says(repo)
    r = run(repo, "approve", str(a), "--by", "OK")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(a)["phase"] == "building" and "waiting_on" in state(b)
