"""docs/specs/2026-12-16-finish-without-nudges の R1〜R6（1 本目の PR）の受入テスト。
lock の打ち直しをまたいでも、check が逃げ道（`# noqa` など）を数える起点は、その PR の最初の lock のまま動かない。
一時の git repo と偽の gh を使い、autopilot.py を subprocess で動かす（test_min_fixtures.py の補助を使い回す）。"""
import os
import time

from test_goal_loop import goal_spec
from test_min_fixtures import commit, edit_state, head, locked, make_spec, out, repo, reviewed, run, spec_text, state  # noqa: F401（repo は fixture）

NOQA = "x = 1\ny = 2  # noqa: E501\n"
# 前の版が書いた ruler の鍵。これ以外の鍵（新しい起点の記録）は、前の版の形にするために消す
OLD_RULER_KEYS = {"at", "sha", "section_sha256", "commands", "globs", "escape", "files", "requirements"}


def advisor_says(d, text, offset):
    f = d / "advisor.md"
    f.write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))
    later = time.time() + offset
    os.utime(f, (later, later))


def relock(repo, d, offset=100):
    advisor_says(d, "# fable-advisor\n承認: 可\n", offset)
    return run(repo, "lock", str(d))


def as_old_version(d):
    s = state(d)
    s["ruler"] = {k: v for k, v in s["ruler"].items() if k in OLD_RULER_KEYS}
    edit_state(d, ruler=s["ruler"])


def check_after_review(repo, d):
    reviewed(repo, d)
    return run(repo, "check", str(d))


def assert_stopped_by_noqa(r):
    assert r.returncode == 1, out(r)
    assert "ERROR" in out(r) and "impl.py" in out(r) and "# noqa" in out(r), out(r)


def noqa_then_relock(repo, d, offset=100):
    commit(repo, {"impl.py": NOQA}, "逃げ道を足す")
    first = run(repo, "check", str(d))
    assert_stopped_by_noqa(first)
    r = relock(repo, d, offset)
    assert r.returncode == 0, out(r)


# R1: 同じ PR で lock を打ち直しても、起点は最初の lock の commit のまま

def test_r1_check_stops_an_escape_added_before_a_relock(repo):
    d = locked(repo)
    noqa_then_relock(repo, d)
    assert_stopped_by_noqa(check_after_review(repo, d))
    assert "green" not in state(d)


def test_r1_check_stops_an_escape_added_before_the_second_of_two_relocks(repo):
    d = locked(repo)
    noqa_then_relock(repo, d, 100)
    commit(repo, {"other.py": "z = 3\n"}, "別の直し")
    assert relock(repo, d, 200).returncode == 0
    assert_stopped_by_noqa(check_after_review(repo, d))


def test_r1_check_stops_an_escape_added_between_two_relocks(repo):
    d = locked(repo)
    commit(repo, {"impl.py": "x = 1\n"}, "実装")
    assert relock(repo, d, 100).returncode == 0
    noqa_then_relock(repo, d, 200)
    assert_stopped_by_noqa(check_after_review(repo, d))


def test_r1_check_passes_a_relock_that_followed_no_added_escape(repo):
    d = locked(repo)
    commit(repo, {"impl.py": "x = 1\n"}, "実装")
    assert relock(repo, d).returncode == 0
    r = check_after_review(repo, d)
    assert r.returncode == 0, out(r)
    assert "green" in state(d)


# R2: マージ済みの spec に次の PR の lock を打つと、起点はその lock の commit

def test_r2_next_pr_lock_starts_counting_after_the_escape_the_previous_pr_brought(repo):
    d = locked(repo, text=spec_text(escape="impl.py（前の PR で許した）"))
    commit(repo, {"impl.py": NOQA}, "前の PR の実装")
    reviewed(repo, d)
    assert run(repo, "check", str(d)).returncode == 0
    edit_state(d, phase="merged", merged={"sha": head(repo), "at": time.time()})
    (d / "spec.md").write_text(spec_text(escape="なし"), encoding="utf-8")
    r = run(repo, "lock", str(d))
    assert r.returncode == 0, out(r)
    assert state(d)["phase"] == "building"
    r = check_after_review(repo, d)
    assert r.returncode == 0, out(r)


# R3: 打ち直しの後の `- 逃げ道の許可:` に書いたファイルの増加は ERROR にならない

def test_r3_check_allows_an_escape_in_a_file_added_to_the_permission_at_the_relock(repo):
    d = locked(repo)
    commit(repo, {"impl.py": NOQA}, "逃げ道を足す")
    assert_stopped_by_noqa(run(repo, "check", str(d)))
    (d / "spec.md").write_text(spec_text(escape="impl.py（長い行を許す）"), encoding="utf-8")
    r = relock(repo, d)
    assert r.returncode == 0, out(r)
    r = check_after_review(repo, d)
    assert r.returncode == 0, out(r)


# R4: 起点の記録が無い（前の版で lock した）進行中の spec は、打ち直しの前の lock の commit を起点に引き継ぐ

def test_r4_a_relock_of_a_spec_locked_by_the_previous_version_keeps_the_escape_added_before_it(repo):
    d = locked(repo)
    as_old_version(d)
    assert set(state(d)["ruler"]) == OLD_RULER_KEYS
    noqa_then_relock(repo, d)
    assert_stopped_by_noqa(check_after_review(repo, d))


def test_r4_a_relock_of_a_spec_locked_by_the_previous_version_passes_when_no_escape_was_added(repo):
    d = locked(repo)
    as_old_version(d)
    commit(repo, {"impl.py": "x = 1\n"}, "実装")
    assert relock(repo, d).returncode == 0
    r = check_after_review(repo, d)
    assert r.returncode == 0, out(r)


# R5: 最後の行が `承認: 不可（人に聞く）` のとき、断る文は人に戻る条件を確かめるよう案内する

def test_r5_relock_refused_for_a_need_to_ask_a_human_points_to_the_conditions_for_returning_to_a_human(repo):
    d = locked(repo)
    before = state(d)["ruler"]
    advisor_says(d, "# fable-advisor\n所見: 受入テストでは決められない\n承認: 不可（人に聞く）\n", 100)
    r = run(repo, "lock", str(d))
    assert r.returncode == 1 and "fable-advisor" in out(r), out(r)
    assert "人に戻る条件" in out(r), out(r)
    assert "見せ直す" not in out(r) and "直して" not in out(r), out(r)
    assert state(d)["ruler"] == before


def test_r5_relock_refused_for_a_fixable_verdict_still_points_to_fixing_and_showing_again(repo):
    d = locked(repo)
    advisor_says(d, "# fable-advisor\n承認: 不可（直して見せ直す）\n", 100)
    r = run(repo, "lock", str(d))
    assert r.returncode == 1 and "見せ直す" in out(r), out(r)


# R6: advisor.md を UTF-8 として読めないとき、approve --by-advisor と lock の打ち直しは、読めないことを示して rc 1

BROKEN = b"# fable-advisor\n\xff\xfe\x80 \xc3\x28\n"


def assert_unreadable(r):
    assert r.returncode == 1, out(r)
    assert "advisor.md" in out(r) and "読めない" in out(r), out(r)
    assert "Traceback" not in out(r), out(r)


def test_r6_approve_by_advisor_says_advisor_md_is_unreadable(repo):
    d = make_spec(repo, goal_spec())
    advisor_says(d, BROKEN, 1000)
    r = run(repo, "approve", str(d), "--by-advisor")
    assert_unreadable(r)
    assert not (d / "state.json").exists() or state(d).get("phase") != "building"


def test_r6_relock_says_advisor_md_is_unreadable_and_keeps_the_record(repo):
    d = locked(repo)
    before = state(d)["ruler"]
    advisor_says(d, BROKEN, 100)
    r = run(repo, "lock", str(d))
    assert_unreadable(r)
    assert state(d)["ruler"] == before
