"""評価役の high の巡を、要件によらず 4 つで止める（R1・R2）。入口（CLI）から確かめる。"""
from test_autopilot import hand_off, repo, run  # noqa: F401（repo は fixture）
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
