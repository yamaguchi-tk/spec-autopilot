"""判定は最後の記録で決まる: 評価は今の HEAD の最後の記録、advisor.md は最後の行。
docs/specs/2026-12-16-keep-going-without-human の PR の評価役が再現した入力から書いた。"""
import sys
import time
from types import SimpleNamespace

import pytest

from test_goal_loop import advisor, goal_spec, implemented_lock
from test_min_fixtures import PLUGIN, commit, make_spec, out, repo, run, state

sys.path.insert(0, str(PLUGIN / "scripts"))
import autopilot


def test_check_stops_when_a_high_is_recorded_after_a_high_0_at_the_same_head(repo):
    d = implemented_lock(repo)
    run(repo, "review", str(d), "--high", "1")
    commit(repo, {"fix.py": "z = 3\n"}, "直す")
    for high in ("0", "1"):
        run(repo, "review", str(d), "--high", high)
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "high 0" in out(r), out(r)
    assert "green" not in state(d)
    run(repo, "review", str(d), "--high", "0")
    r = run(repo, "check", str(d))
    assert r.returncode == 0, out(r)


@pytest.mark.parametrize("last", ["承認: 不可", "承認: 不可（直して見せ直す）", "承認: 不可（人に聞く）", "- `承認: 不可（人に聞く）`", "### 承認: 不可", "承認：不可", "**承認**: 不可",
                                  "判定は 承認: 不可", "所見だけで終わる",
                                  "承認: 不可\n> 承認: 可"])
def test_a_copied_old_ok_does_not_pass_when_the_last_verdict_is_not_ok(repo, last):
    d = make_spec(repo, goal_spec())
    advisor(d, time.time() + 1000, verdict=f"前の advisor.md:\n承認: 可\n\n所見: 未解消\n{last}")
    r = run(repo, "approve", str(d), "--by-advisor")
    assert r.returncode == 1 and "承認: 可" in out(r), out(r)


def test_an_ok_after_a_copied_old_not_ok_passes(repo):
    d = make_spec(repo, goal_spec())
    advisor(d, time.time() + 1000, verdict="前の advisor.md:\n承認: 不可（直して見せ直す）\n\n所見: 解消\n承認: 可")
    r = run(repo, "approve", str(d), "--by-advisor")
    assert r.returncode == 0, out(r)


def test_the_design_guidance_after_two_highs_is_conditional_on_the_same_cause(repo):
    d = implemented_lock(repo)
    for _ in range(2):
        r = run(repo, "review", str(d), "--high", "1")
    assert "同じ原因が続くなら、直し方ではなく設計を変える" in out(r), out(r)


def test_a_high_recorded_after_a_green_check_stops_merge(repo):
    d = implemented_lock(repo)
    run(repo, "review", str(d), "--high", "0")
    assert run(repo, "check", str(d)).returncode == 0
    run(repo, "review", str(d), "--high", "1")
    r = run(repo, "merge", str(d))
    assert r.returncode == 1 and "check が通った記録が無い" in out(r), out(r)
    assert state(d)["phase"] == "building"


@pytest.mark.parametrize("last", ["- `承認: 可`", "**承認: 可**", "承認：可", "承認:可  \n\n"])
def test_a_decorated_ok_on_the_last_line_passes(repo, last):
    d = make_spec(repo, goal_spec())
    advisor(d, time.time() + 1000, verdict=f"所見: 無し\n{last}")
    r = run(repo, "approve", str(d), "--by-advisor")
    assert r.returncode == 0, out(r)


def test_check_does_not_record_green_when_a_high_is_recorded_while_it_runs(repo, monkeypatch, capsys):
    d = implemented_lock(repo)
    run(repo, "review", str(d), "--high", "0")
    original = autopilot.check_errors

    def high_comes_in(*args):
        result = original(*args)
        run(repo, "review", str(d), "--high", "1")
        return result
    monkeypatch.setattr(autopilot, "check_errors", high_comes_in)
    monkeypatch.chdir(repo)
    assert autopilot.cmd_check(SimpleNamespace(dir=d)) == 1, capsys.readouterr()
    assert "green" not in state(d)
