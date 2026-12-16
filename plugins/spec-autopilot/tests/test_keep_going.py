"""docs/specs/2026-12-16-keep-going-without-human の受入テスト（R1・R2・R3・R5）。`-k r<N>_` で要件ごとに選べる。

確認役（fable-advisor）の「不可」や high の繰り返しで人に戻さず、AI が直して自走を続ける。
fixture と補助は test_min_fixtures.py と test_goal_loop.py のものを使う。gh は偽物（PATH の先頭）で、CI から本物を呼ばない。
時刻の比較は mtime なので、os.utime で前後をはっきり作る（sleep はしない）。R4・R6 は文書の文言で、評価役が読んで確かめる。
"""
import time

import pytest

from test_goal_loop import advisor, goal_spec, implemented_lock, raw_state, relock_setup, set_mtime
from test_min_fixtures import commit, make_spec, out, repo, reviewed, run, state

NOT_OK = "承認: 不可"
NOT_OK_FIX = "承認: 不可（直して見せ直す）"
NOT_OK_ASK = "承認: 不可（人に聞く）"
NO_HIGH0 = "評価役の high 0 の記録が無い"


def highs_then_fix(repo, count):
    """high を count 回記録し、直しの commit をして、high 0 の評価を記録した状態。"""
    d = implemented_lock(repo)
    for _ in range(count):
        run(repo, "review", str(d), "--high", "1")
    commit(repo, {"fix.py": "z = 3\n"}, "直す")
    reviewed(repo, d)
    return d


# ---- R1: high が何回出ても、最後の commit に high 0 の記録があれば advisor の可を求めない ----

@pytest.mark.parametrize("count", [2, 3])
def test_r1_check_passes_after_repeated_highs_without_advisor_md(repo, count):
    d = highs_then_fix(repo, count)
    assert not (d / "advisor.md").exists()
    r = run(repo, "check", str(d))
    assert r.returncode == 0, out(r)
    assert "green" in state(d)


@pytest.mark.parametrize("count", [2, 3])
@pytest.mark.parametrize("verdict", [None, "old-ok", NOT_OK, NOT_OK_FIX, NOT_OK_ASK])
def test_r1_check_passes_after_repeated_highs_whatever_advisor_md_says(repo, count, verdict):
    d = highs_then_fix(repo, count)
    if verdict == "old-ok":
        advisor(d, time.time() - 7200)
    elif verdict:
        advisor(d, time.time() + 1000, verdict=verdict)
    r = run(repo, "check", str(d))
    assert r.returncode == 0, out(r)
    assert "承認: 可" not in out(r)


@pytest.mark.parametrize("count", [2, 3])
def test_r1_check_stops_after_repeated_highs_when_there_is_no_high_0_record(repo, count):
    d = implemented_lock(repo)
    for _ in range(count):
        run(repo, "review", str(d), "--high", "1")
    commit(repo, {"fix.py": "z = 3\n"}, "直す")
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "ERROR" in out(r) and NO_HIGH0 in out(r), out(r)
    assert "green" not in state(d)


@pytest.mark.parametrize("count", [2, 3])
def test_r1_check_stops_after_repeated_highs_when_a_commit_follows_the_high_0_record(repo, count):
    d = highs_then_fix(repo, count)
    commit(repo, {"more.py": "w = 4\n"}, "記録の後に commit が進んだ")
    advisor(d, time.time() + 1000)
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "ERROR" in out(r) and NO_HIGH0 in out(r), out(r)
    assert "green" not in state(d)


# ---- R2: high が 2 回以上のとき、review は 0 で終わり、設計を変えることと fable-advisor への相談を案内する ----

def test_r2_the_first_high_gives_no_design_guidance(repo):
    d = implemented_lock(repo)
    r = run(repo, "review", str(d), "--high", "1")
    assert r.returncode == 0, out(r)
    assert "設計を変える" not in out(r) and "fable-advisor" not in out(r)


@pytest.mark.parametrize("nth", [2, 3])
def test_r2_the_second_and_third_high_point_to_a_design_change_and_fable_advisor(repo, nth):
    d = implemented_lock(repo)
    for _ in range(nth - 1):
        run(repo, "review", str(d), "--high", "1")
    r = run(repo, "review", str(d), "--high", "2")
    assert r.returncode == 0, out(r)
    assert "設計を変える" in out(r) and "fable-advisor" in out(r), out(r)
    assert state(d)["phase"] == "building"


@pytest.mark.parametrize("nth", [2, 3])
def test_r2_the_guidance_does_not_say_check_needs_an_advisor_ok(repo, nth):
    d = implemented_lock(repo)
    for _ in range(nth - 1):
        run(repo, "review", str(d), "--high", "1")
    r = run(repo, "review", str(d), "--high", "1")
    assert r.returncode == 0, out(r)
    assert "承認: 可" not in out(r), out(r)
    assert "通らない" not in out(r), out(r)


# ---- R3: building で lock 済みの spec の打ち直しは、新しい advisor の可が無ければ断り、不可なら直して見せ直すよう案内する ----

def relock_state(repo, case):
    d, now = relock_setup(repo)
    spec_t, advisor_t, verdict = {
        "missing": (now + 10, None, None),
        "older-than-lock": (now - 7200, now - 3600, "承認: 可"),
        "older-than-spec": (now + 200, now + 100, "承認: 可"),
        "not-ok": (now + 100, now + 300, NOT_OK),
        "not-ok-fix": (now + 100, now + 300, NOT_OK_FIX),
    }[case]
    set_mtime(d / "spec.md", spec_t)
    if advisor_t is not None:
        advisor(d, advisor_t, verdict)
    return d


@pytest.mark.parametrize("case", ["missing", "older-than-lock", "older-than-spec", "not-ok", "not-ok-fix"])
def test_r3_relock_is_refused_and_changes_nothing_without_a_fresh_ok(repo, case):
    d = relock_state(repo, case)
    before = raw_state(d)
    r = run(repo, "lock", str(d))
    assert r.returncode == 1 and "fable-advisor" in out(r), out(r)
    assert "人に聞" not in out(r), out(r)
    assert raw_state(d) == before


@pytest.mark.parametrize("case", ["not-ok", "not-ok-fix"])
def test_r3_relock_refusal_for_a_not_ok_tells_to_fix_along_the_findings_and_show_again(repo, case):
    d = relock_state(repo, case)
    r = run(repo, "lock", str(d))
    assert r.returncode == 1, out(r)
    for word in ("所見", "直して", "見せ直す"):
        assert word in out(r), (word, out(r))
    assert "人に聞" not in out(r), out(r)


def test_r3_relock_passes_with_a_newer_ok(repo):
    d, now = relock_setup(repo)
    set_mtime(d / "spec.md", now + 100)
    advisor(d, now + 300)
    r = run(repo, "lock", str(d))
    assert r.returncode == 0, out(r)


# ---- R5: 不可の 2 つの形は advisor の可として読まれない（前から通る） ----

@pytest.mark.parametrize("verdict", [NOT_OK_FIX, NOT_OK_ASK])
def test_r5_a_not_ok_line_does_not_let_approve_by_advisor_pass(repo, verdict):
    d = make_spec(repo, text=goal_spec())
    advisor(d, time.time() + 1000, verdict=verdict)
    r = run(repo, "approve", str(d), "--by-advisor")
    assert r.returncode == 1 and "承認: 可" in out(r), out(r)


def test_r5_an_ok_line_lets_approve_by_advisor_pass(repo):
    d = make_spec(repo, text=goal_spec())
    advisor(d, time.time() + 1000)
    r = run(repo, "approve", str(d), "--by-advisor")
    assert r.returncode == 0, out(r)


@pytest.mark.parametrize("verdict", [NOT_OK_FIX, NOT_OK_ASK])
def test_r5_a_not_ok_line_does_not_let_a_relock_pass(repo, verdict):
    d, now = relock_setup(repo)
    set_mtime(d / "spec.md", now + 100)
    advisor(d, now + 300, verdict=verdict)
    before = raw_state(d)
    r = run(repo, "lock", str(d))
    assert r.returncode == 1, out(r)
    assert raw_state(d) == before
