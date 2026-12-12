"""R14: check が `gh pr checks` を読んで CI がまだ走っている（pending）なら、ERROR ではなく「CI を待つ」と出して rc 3 で終わり、その HEAD の待ちを記録する。
Stop hook は今の HEAD の待ちの記録があれば block しない。待ちの記録は、次の check が結果を出したときに消える。gh は偽物（PATH の先頭）で返す。"""
from test_min_fixtures import commit, head, implemented, locked, out, repo, reviewed, run, set_ci, state, stop_hook  # noqa: F401（repo は fixture）

PENDING = "build\tpending\t0\thttps://example.test/build\n"
GH_PENDING_RC = 8  # gh pr checks は pending があると 8 で終わる


def ready(repo):
    """lock・実装・評価 high 0 の後、check の前まで。"""
    d = locked(repo)
    implemented(repo, d)
    reviewed(repo, d)
    return d


def test_check_says_wait_for_ci_and_returns_3_not_an_error_when_a_ci_check_is_pending(repo):
    d = ready(repo)
    set_ci(GH_PENDING_RC, PENDING)
    r = run(repo, "check", str(d))
    assert r.returncode == 3, out(r)
    assert "CI を待つ" in out(r) and "ERROR" not in out(r)
    assert "green" not in state(d)


def test_stop_hook_does_not_block_while_the_ci_wait_is_recorded_for_the_head(repo):
    d = ready(repo)
    assert stop_hook(repo)[1]["decision"] == "block"  # 待ちの記録が無ければ止める
    set_ci(GH_PENDING_RC, PENDING)
    assert run(repo, "check", str(d)).returncode == 3
    r, answer = stop_hook(repo)
    assert r.returncode == 0 and answer is None


def test_stop_hook_blocks_again_after_a_new_commit_because_the_wait_was_for_the_old_head(repo):
    d = ready(repo)
    set_ci(GH_PENDING_RC, PENDING)
    assert run(repo, "check", str(d)).returncode == 3
    commit(repo, {"more.py": "y = 1\n"})
    answer = stop_hook(repo)[1]
    assert answer["decision"] == "block" and "autopilot.py check" in answer["reason"]


def test_the_wait_record_is_removed_when_the_next_check_fails(repo):
    d = ready(repo)
    set_ci(GH_PENDING_RC, PENDING)
    assert run(repo, "check", str(d)).returncode == 3
    set_ci(1, "build\tfail\t1m\thttps://example.test/build\n")
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "build" in out(r)
    assert stop_hook(repo)[1]["decision"] == "block"


def test_the_wait_record_is_removed_when_the_next_check_passes_and_green_takes_over(repo):
    d = ready(repo)
    set_ci(GH_PENDING_RC, PENDING)
    assert run(repo, "check", str(d)).returncode == 3
    set_ci(0, "build\tpass\t1m\thttps://example.test/build\n")
    r = run(repo, "check", str(d))
    assert r.returncode == 0, out(r)
    assert state(d)["green"]["sha"] == head(repo)
    assert stop_hook(repo)[1] is None


def test_a_failed_ci_check_wins_over_a_pending_one_with_rc_1_and_the_failed_name(repo):
    d = ready(repo)
    set_ci(GH_PENDING_RC, "lint\tfail\t1m\thttps://example.test/lint\n" + PENDING)
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "ERROR" in out(r) and "lint" in out(r)
    assert stop_hook(repo)[1]["decision"] == "block"


def test_other_unmet_conditions_win_over_a_pending_ci_with_rc_1(repo):
    d = locked(repo)
    implemented(repo, d)  # 評価役の記録が無い
    set_ci(GH_PENDING_RC, PENDING)
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and "ERROR" in out(r) and "評価" in out(r)
    assert stop_hook(repo)[1]["decision"] == "block"
