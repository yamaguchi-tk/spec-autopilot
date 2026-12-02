"""評価役の high の巡を、要件によらず 4 つで止める（R1〜R3）。入口（CLI）から確かめる。"""
import time

from test_advisor_approval import both_ran, by_advisor, out
from test_autopilot import hand_off, repo, run, state, user_says  # noqa: F401（repo は fixture）
from test_ladder import done_spec, high
from test_overnight import night

CAP = "上限"


def rounds(repo, d, reqs):
    """要件を巡ごとに替えながら high の巡を記録する。"""
    for q in reqs:
        high(repo, d, q)


def test_review_names_the_cap_and_the_block_command_at_the_fourth_high_round_across_requirements(repo):
    d = done_spec(repo)
    for q in ("R1", "R2", "R1"):  # どの要件も 3 巡に届かない
        assert CAP not in high(repo, d, q).stdout
    r = high(repo, d, "R2")
    assert CAP in r.stdout and "autopilot.py block" in r.stdout and str(d) in r.stdout


def test_rounds_without_high_are_not_counted_toward_the_cap(repo):
    d = done_spec(repo)
    rounds(repo, d, ["R1", "R2", "R1"])
    for _ in range(3):
        assert CAP not in run(repo, "review", str(d), "--high", "none").stdout
    assert CAP in high(repo, d, "R2").stdout  # 4 つ目の high の巡で届く


def test_dispatch_and_check_refuse_at_the_cap_and_dispatch_passes_with_three_high_rounds(repo):
    d = done_spec(repo)
    rounds(repo, d, ["R1", "R2", "R1"])
    hand_off(repo, d)  # 3 つなら dispatch が通る（hand_off は dispatch の rc 0 を確かめ、handoff で閉じる）
    rounds(repo, d, ["R2"])
    assert run(repo, "review", str(d), "--high", "none").returncode == 0  # 最後の巡の high を外し、上限だけを残す
    r = night(repo, "dispatch", str(d), "--task", "T1")
    assert r.returncode != 0 and "autopilot.py block" in r.stdout
    r = run(repo, "check", str(d))
    assert r.returncode != 0 and CAP in r.stdout and "autopilot.py block" in r.stdout


def capped_and_blocked(repo):
    """high の巡が 4 つで上限に届き、block して、spec.md を直した後（承認し直しが要る）。"""
    d = done_spec(repo)
    rounds(repo, d, ["R1", "R2", "R1", "R2"])
    assert run(repo, "block", str(d), "--req", "R2", "--reason", "上限", "--evidence", "x").returncode == 0
    time.sleep(0.02)
    (d / "spec.md").write_text((d / "spec.md").read_text(encoding="utf-8").replace("休憩中に遊べる", "休憩中に手軽に遊べる"), encoding="utf-8")
    time.sleep(0.02)
    return d


def test_approve_by_advisor_is_refused_at_the_cap_and_names_the_human_reply(repo):
    d = capped_and_blocked(repo)
    both_ran(asked=d)  # 相談役 2 段の記録は揃っている
    r = by_advisor(repo, d)
    assert r.returncode != 0 and "人の返事が要る" in out(r) and CAP in out(r)
    assert state(d)["phase"] == "blocked"


def test_human_approval_after_the_cap_returns_to_building_and_the_count_starts_from_zero(repo):
    d = capped_and_blocked(repo)
    user_says(repo)
    r = run(repo, "approve", str(d), "--by", "人が見て直した")
    assert r.returncode == 0, out(r)
    s = state(d)
    assert s["phase"] == "building" and not s.get("reviews") and sum(1 for r in s["history"][-1]["reviews"] if r["high"]) == 4
    hand_off(repo, d)
    for q in ("R1", "R2", "R1"):  # 承認し直しの後の high の巡は 3 つまで上限の文が出ない
        assert CAP not in high(repo, d, q).stdout
    assert CAP in high(repo, d, "R2").stdout
