"""評価役の指摘（high 2・mid 5・low 2）の再現。直す前に落ちる入力を、直した後に通す。
docs/specs/2026-12-16-agree-on-goal-only の実装の直しで、受入テスト（test_goal_loop.py）が数えない面。"""
import json
import os
import shutil
import subprocess
import sys
import time

import pytest

from test_goal_loop import (ACCEPT_3, DEPLOY_AREA, LAUNCH_NONE, deploy_repo, set_runs, advisor, bump, finish, goal_spec, merge_main, merged_goal, merged_qa, on_main, put_spec, raw_state, rewrite,
                            write_next_pr, write_qa)
from test_min_fixtures import GIT, PLUGIN, approved, commit, edit_state, git, locked, out, repo, reviewed, run, say, state

sys.path.insert(0, str(PLUGIN / "scripts"))
import ruler

SHARED = "tests/accept_r2.py"
LINES = "".join(f"line {i}\n" for i in range(1, 21))


def shared_locked(repo, work_edit):
    """main に共有の守るファイル（20 行）を置いてから work を切り、work が work_edit(text) に変えて lock した状態。"""
    commit(repo, {SHARED: LINES}, "main の共有の守るファイル")
    git(repo, "checkout", "-q", "-b", "work")
    commit(repo, {SHARED: work_edit(LINES)}, "work が受入テストを足す")
    return locked(repo, text=goal_spec())


def conflicting_merge(repo):
    """work と main が共有ファイルの末尾を別々に変えて、取り込みが衝突した状態（解決は呼び出し側）。"""
    on_main(repo, lambda: commit(repo, {SHARED: LINES + "main の末尾\n"}, "main が末尾を変える"))
    r = try_merge(repo)
    assert r.returncode != 0 and "CONFLICT" in r.stdout


def try_merge(repo):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "merge", "--no-ff", "--no-commit", "main"], cwd=repo, capture_output=True, text=True)


def resolve(repo, side):
    git(repo, "checkout", f"--{side}", SHARED)
    git(repo, "add", SHARED)
    git(repo, "commit", "-q", "-m", f"衝突を {side} で解決する")


# ---- high-1・high-2: 取り込みの解決 ----

def test_high1_check_stops_when_a_conflict_resolved_with_theirs_dropped_the_locked_test(repo):
    d = shared_locked(repo, lambda t: t + "work の受入テスト\n")
    conflicting_merge(repo)
    resolve(repo, "theirs")
    r = finish(repo, d)
    assert r.returncode == 1 and SHARED in out(r), out(r)


def test_high1_check_passes_when_a_conflict_is_resolved_with_ours_so_the_locked_content_stays(repo):
    d = shared_locked(repo, lambda t: t + "work の受入テスト\n")
    conflicting_merge(repo)
    resolve(repo, "ours")
    r = finish(repo, d)
    assert r.returncode == 0, out(r)


def test_high1_check_stops_when_a_conflict_is_resolved_by_hand_into_something_else(repo):
    d = shared_locked(repo, lambda t: t + "work の受入テスト\n")
    conflicting_merge(repo)
    (repo / SHARED).write_text("手で書いた\n", encoding="utf-8")
    git(repo, "add", SHARED)
    git(repo, "commit", "-q", "-m", "手で解決する")
    r = finish(repo, d)
    assert r.returncode == 1 and SHARED in out(r), out(r)


def test_high2_check_passes_when_main_and_the_spec_changed_different_places_of_a_guarded_file_and_git_merged_it_cleanly(repo):
    d = shared_locked(repo, lambda t: t.replace("line 1\n", "line 1 (work)\n", 1))
    on_main(repo, lambda: commit(repo, {SHARED: LINES.replace("line 20\n", "line 20 (main)\n")}, "main が末尾の近くを変える"))
    merge_main(repo)
    assert "line 20 (main)" in (repo / SHARED).read_text(encoding="utf-8") and "line 1 (work)" in (repo / SHARED).read_text(encoding="utf-8")
    r = finish(repo, d)
    assert r.returncode == 0, out(r)


def test_high1_escape_check_does_not_stop_a_file_whose_noqa_came_only_from_the_default_branch(repo):
    """main だけが `# noqa` を足したファイルを、衝突で main 側に採っても、この spec の逃げ道とは数えない。"""
    commit(repo, {"lib.py": LINES}, "main の lib.py")
    git(repo, "checkout", "-q", "-b", "work")
    d = locked(repo, text=goal_spec())
    commit(repo, {"lib.py": LINES + "work の行\n", "impl.py": "x = 1\n"}, "work が lib.py の末尾を変える")
    on_main(repo, lambda: commit(repo, {"lib.py": LINES + "main の行  # noqa: E501\n"}, "main が noqa を足す"))
    assert try_merge(repo).returncode != 0
    git(repo, "checkout", "--theirs", "lib.py")
    git(repo, "add", "lib.py")
    git(repo, "commit", "-q", "-m", "main 側で解決する")
    reviewed(repo, d)
    r = run(repo, "check", str(d))
    assert r.returncode == 0, out(r)


# ---- low-1: 既定のブランチの引き方 ----

def test_low1_default_branch_prefers_origin_main_over_a_stale_local_main_when_origin_head_is_missing(repo):
    git(repo, "update-ref", "refs/remotes/origin/main", git(repo, "rev-parse", "HEAD"))
    assert ruler.default_branch(repo) == "refs/remotes/origin/main"


# ---- mid-1: 次の PR の lock は、変えた受入テストが落ちることを確かめる ----

def test_mid1_lock_on_a_merged_spec_runs_a_known_command_again_when_its_guarded_file_changed(repo):
    d = merged_goal(repo)
    commit(repo, {"tests/accept_r1.py": "print('もう通る')\n"}, "同じコマンドのまま受入テストの中身を変える")
    before = raw_state(d)
    r = run(repo, "lock", str(d))
    assert r.returncode == 1 and "R1" in out(r) and "HEAD で通った" in out(r), out(r)
    assert raw_state(d) == before


def test_mid1_lock_on_a_merged_spec_still_skips_a_known_command_when_no_guarded_file_changed(repo):
    d = merged_goal(repo)
    write_next_pr(repo, d)
    assert run(repo, "lock", str(d)).returncode == 0


def test_mid1_relock_while_building_keeps_skipping_a_known_command_after_the_test_was_fixed(repo):
    d = locked(repo, text=goal_spec())
    commit(repo, {"impl.py": "x = 1\n", "tests/accept_r1.py": "import pathlib, sys\nif not pathlib.Path('impl.py').exists():\n    sys.exit(2)\n"}, "実装の後に受入テストを直す")
    spec_t = os.path.getmtime(d / "spec.md")
    advisor(d, max(spec_t, time.time()) + 100)
    r = run(repo, "lock", str(d))
    assert r.returncode == 0, out(r)


# ---- mid-2: lock も lint を通す ----

def test_mid2_lock_names_a_requirement_added_after_approval_without_a_ruler_row(repo):
    d = approved(repo, text=goal_spec())
    rewrite(d, lambda t: t.replace("- R2: 要件 R2\n", "- R2: 要件 R2\n- R9: 要件 R9\n"))
    r = run(repo, "lock", str(d))
    assert r.returncode == 1 and "R9" in out(r), out(r)
    assert "ruler" not in state(d)


# ---- mid-3: merged の spec の承認し直しは merged に保つ ----

def merged_then_agreement_changed(repo, tmp_path):
    d, mark = merged_qa(repo, tmp_path)
    rewrite(d, lambda t: bump(t, "目的").replace(LAUNCH_NONE, DEPLOY_AREA))  # 新しい合意の承認は、デプロイを待つ書き方を求める
    set_runs(("deploy", "completed", "success"))
    say(d)
    return d, mark


def test_mid3_human_reapproval_after_the_merge_keeps_merged_and_qa_still_runs(deploy_repo, tmp_path):
    repo = deploy_repo
    d, mark = merged_then_agreement_changed(repo, tmp_path)
    assert run(repo, "approve", str(d), "--by", "human").returncode == 0
    assert state(d)["phase"] == "merged"
    write_qa(d, "- B1: 満たす\n- B2: 満たす\n", time.time() + 100)
    r = run(repo, "qa", str(d))
    assert r.returncode == 0 and state(d)["phase"] == "done", out(r)


def test_mid3_restart_from_a_block_after_the_merge_keeps_merged(repo, tmp_path):
    d, _ = merged_qa(repo, tmp_path)
    assert run(repo, "block", str(d), "--reason", "止めた").returncode == 0
    say(d)
    assert run(repo, "approve", str(d), "--by", "human").returncode == 0
    assert state(d)["phase"] == "merged"


def test_mid3_reapproval_after_the_next_pr_lock_goes_back_to_building_and_lock_works(repo):
    d = merged_goal(repo)
    write_next_pr(repo, d)
    assert run(repo, "lock", str(d)).returncode == 0
    rewrite(d, lambda t: bump(t, "目的"))
    say(d)
    assert run(repo, "approve", str(d), "--by", "human").returncode == 0
    assert state(d)["phase"] == "building"
    commit(repo, {"tests/accept_r3.py": ACCEPT_3 + "\n"}, "受入テストを直す")
    advisor(d, time.time() + 100)
    r = run(repo, "lock", str(d))
    assert r.returncode == 0, out(r)


def test_mid3_a_first_pr_block_before_any_merge_goes_back_to_building(repo):
    d = approved(repo, text=goal_spec())
    assert run(repo, "block", str(d), "--reason", "止めた").returncode == 0
    say(d)
    assert run(repo, "approve", str(d), "--by", "human").returncode == 0
    assert state(d)["phase"] == "building"


# ---- mid-4: 古い state（human_agreement_sha256 が無い）は --by human だけ ----

def test_mid4_advisor_cannot_change_the_agreement_of_an_old_human_approved_state_without_the_human_sha(repo):
    d = approved(repo, text=goal_spec())
    s = state(d)
    s.pop("human_agreement_sha256")
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")
    rewrite(d, lambda t: bump(t, "目的"))
    advisor(d, os.path.getmtime(d / "spec.md") + 10)
    before = raw_state(d)
    r = run(repo, "approve", str(d), "--by-advisor")
    assert r.returncode == 1 and raw_state(d) == before, out(r)
    say(d)
    assert run(repo, "approve", str(d), "--by", "human").returncode == 0


# ---- mid-5: qa.md の読み方 ----

def qa_with(repo, tmp_path, text):
    d, _ = merged_qa(repo, tmp_path)
    write_qa(d, text, time.time() + 100)
    return d, run(repo, "qa", str(d))


@pytest.mark.parametrize("text", [
    "- B1: 満たす\n- B2: 満たす|満たさない\n",
    "- B1: 満たす\n- B2: 満たす（一部だけ）\n",
    "- B1: 満たす\n- B2: 満たす\n- B2: 満たさない — 二度目は保存されない\n",
    "- B1: 満たす\n- B2: 満たさない — 保存されない\n- B2: 満たす\n",
    "- B1: 満たす\n- B2: 満たす。確かめた\n",
    "- B1: 満たす\n- B2: 満たす —\n",
])
def test_mid5_qa_does_not_count_a_line_that_is_not_exactly_satisfied(repo, tmp_path, text):
    d, r = qa_with(repo, tmp_path, text)
    assert r.returncode == 1 and "B2" in out(r) and state(d)["phase"] == "merged", out(r)


@pytest.mark.parametrize("text", ["- B1: 満たす\n- B2: 満たす\n", "- B1: 満たす — 保存された\n- B2: 満たす — 二度目も同じ\n", "- B1: 満たす   \n- B2: 満たす\n"])
def test_mid5_qa_counts_satisfied_at_the_end_of_the_line_or_before_a_dash_and_the_result(repo, tmp_path, text):
    d, r = qa_with(repo, tmp_path, text)
    assert r.returncode == 0 and state(d)["phase"] == "done", out(r)


# ---- low-2: 中身の無い B 行 ----

def test_low2_lint_names_a_behavior_line_with_no_content(repo):
    d = put_spec(repo, goal_spec().replace("- B1: 動作 B1\n- B2: 動作 B2\n", "- B1:\n"))
    r = run(repo, "lint", str(d))
    assert r.returncode == 1 and "期待する動作" in out(r), out(r)


def test_low2_lint_names_a_qa_method_line_with_no_content(repo):
    d = put_spec(repo, goal_spec().replace("- B2: 手順 B2\n", "- B2:   \n"))
    r = run(repo, "lint", str(d))
    assert r.returncode == 1 and "B2" in out(r) and "QA 方法" in out(r), out(r)


# ---- 再評価の指摘（high 2・mid 3・low 1） ----

def test_re_high1_check_stops_when_an_own_commit_renames_a_guarded_file_out_of_the_glob(repo):
    d = shared_locked(repo, lambda t: t + "work の受入テスト\n")
    (repo / "old").mkdir()
    git(repo, "mv", SHARED, "old/kept.py")
    git(repo, "commit", "-q", "-m", "守るファイルを glob の外へ改名する")
    r = finish(repo, d)
    assert r.returncode == 1 and SHARED in out(r) and "消えた" in out(r), out(r)


@pytest.mark.parametrize("line", ["- B2:\n", "- B2:\n  - 再起動しても残る\n"])
def test_re_high2_lint_and_approve_name_an_empty_behavior_next_to_a_filled_one(repo, line):
    d = put_spec(repo, goal_spec().replace("- B2: 動作 B2\n", line).replace("- B2: 手順 B2\n", ""))
    say(d)
    for args in (("lint", str(d)), ("approve", str(d), "--by", "human")):
        r = run(repo, *args)
        assert r.returncode == 1 and "B2" in out(r), out(r)


def noqa_locked(repo, text=LINES):
    """lib.py（20 行）のある main から work を切って lock した状態。"""
    commit(repo, {"lib.py": text}, "main の lib.py")
    git(repo, "checkout", "-q", "-b", "work")
    return locked(repo, text=goal_spec())


def test_re_mid1_an_own_noqa_is_not_hidden_by_one_on_a_default_branch_that_was_not_merged_in(repo):
    d = noqa_locked(repo)
    commit(repo, {"lib.py": LINES.replace("line 1\n", "line 1  # noqa\n", 1)}, "work が noqa を足す")
    on_main(repo, lambda: commit(repo, {"lib.py": LINES + "main  # noqa\n"}, "main も noqa を足す（取り込まない）"))
    r = finish(repo, d)
    assert r.returncode == 1 and "lib.py:1" in out(r), out(r)


def test_re_low1_noqa_before_the_lock_and_one_merged_in_from_main_are_both_counted_as_not_added(repo):
    commit(repo, {"lib.py": LINES}, "main の lib.py")
    git(repo, "checkout", "-q", "-b", "work")
    own = LINES.replace("line 1\n", "line 1  # noqa\n", 1)
    commit(repo, {"lib.py": own}, "lock の前の noqa")
    d = locked(repo, text=goal_spec())
    commit(repo, {"lib.py": own.replace("line 10\n", "line ten\n")}, "lock の後に別の行を変える")
    on_main(repo, lambda: commit(repo, {"lib.py": LINES + "main  # noqa\n"}, "main が noqa を足す"))
    merge_main(repo)
    r = finish(repo, d)
    assert r.returncode == 0, out(r)


def test_re_low1_one_more_own_noqa_after_the_merge_is_still_refused(repo):
    d = noqa_locked(repo)
    on_main(repo, lambda: commit(repo, {"lib.py": LINES + "main  # noqa\n"}, "main が noqa を足す"))
    merge_main(repo)
    commit(repo, {"lib.py": LINES.replace("line 3\n", "line 3  # noqa\n") + "main  # noqa\n"}, "work も足す")
    r = finish(repo, d)
    assert r.returncode == 1 and "lib.py:3" in out(r), out(r)


def test_re_mid2_check_names_a_requirement_added_after_the_lock_without_a_ruler_row(repo):
    d = locked(repo, text=goal_spec())
    rewrite(d, lambda t: t.replace("- R2: 要件 R2\n", "- R2: 要件 R2\n- R9: 要件 R9\n"))
    r = finish(repo, d)
    assert r.returncode == 1 and "R9" in out(r), out(r)


def test_re_mid3_lock_on_a_merged_spec_runs_a_known_command_again_when_the_requirement_was_rewritten(repo):
    d = merged_goal(repo)
    rewrite(d, lambda t: t.replace("要件 R1", "次の PR の要件", 1))
    commit(repo, {"tests/accept_r1_more.py": "print('前から通る')\n"}, "守るファイルを足す")
    r = run(repo, "lock", str(d))
    assert r.returncode == 1 and "HEAD で通った" in out(r), out(r)


# ---- 3 回目の評価の指摘: 履歴の形によらず、守るファイルを中身で比べる ----

def rebase_conflict(repo):
    on_main(repo, lambda: commit(repo, {SHARED: LINES + "main の末尾\n"}, "main が末尾を変える"))
    r = subprocess.run([*GIT, "rebase", "main"], cwd=repo, capture_output=True, text=True)
    assert r.returncode != 0 and "CONFLICT" in r.stdout


def rebase_take_main(repo):
    rebase_conflict(repo)
    git(repo, "checkout", "--ours", SHARED)
    git(repo, "add", SHARED)
    (repo / "kept.txt").write_text("x\n", encoding="utf-8")  # 空の commit にならないようにする
    git(repo, "add", "kept.txt")
    git(repo, "-c", "core.editor=true", "rebase", "--continue")


def rebase_skip(repo):
    rebase_conflict(repo)
    git(repo, "rebase", "--skip")


def amend(repo):
    (repo / SHARED).write_text(LINES, encoding="utf-8")
    git(repo, "add", SHARED)
    git(repo, "commit", "-q", "--amend", "--allow-empty", "-m", "受入テストの変更を消す")


def octopus(repo):
    for name in ("s1", "s2"):
        git(repo, "checkout", "-q", "-b", name, "work")
        commit(repo, {f"{name}.py": "x = 1\n"}, name)
    git(repo, "checkout", "-q", "work")
    commit(repo, {"w.py": "x = 1\n"}, "work")
    git(repo, "merge", "-q", "--no-ff", "--no-commit", "s1", "s2")
    (repo / SHARED).write_text("bad\n", encoding="utf-8")
    git(repo, "add", SHARED)
    git(repo, "commit", "-q", "-m", "3 つの親の merge の中で手直しする")


@pytest.mark.parametrize("change", [rebase_take_main, rebase_skip, amend, octopus])
def test_third_check_stops_when_the_locked_test_is_gone_whatever_the_history_looks_like(repo, change):
    d = shared_locked(repo, lambda t: t + "work の受入テスト\n")
    change(repo)
    r = finish(repo, d)
    assert r.returncode == 1 and SHARED in out(r), out(r)


def test_third_check_stops_when_the_commit_of_the_locked_test_was_reset(repo):
    d = shared_locked(repo, lambda t: t + "work の受入テスト\n")
    files = {p: (repo / p).read_text(encoding="utf-8") for p in ("tests/accept_r1.py",)}
    git(repo, "reset", "-q", "--hard", "main")
    d.mkdir(parents=True, exist_ok=True)
    (d / "spec.md").write_text(goal_spec(), encoding="utf-8")
    commit(repo, files, "受入テストの一部だけを戻す")
    r = finish(repo, d)
    assert r.returncode == 1 and SHARED in out(r), out(r)


def test_third_check_passes_after_a_clean_rebase_that_combines_both_changes(repo):
    d = shared_locked(repo, lambda t: t.replace("line 1\n", "line 1 (work)\n", 1))
    on_main(repo, lambda: commit(repo, {SHARED: LINES.replace("line 20\n", "line 20 (main)\n")}, "main が末尾の近くを変える"))
    git(repo, "rebase", "-q", "main")
    r = finish(repo, d)
    assert r.returncode == 0, out(r)


def test_third_check_stops_when_the_locked_commit_can_no_longer_be_read(repo):
    """lock の commit が git から消えていて、守るファイルも変わっていれば、比べられないまま通さない。"""
    d = shared_locked(repo, lambda t: t + "work の受入テスト\n")
    rec = state(d)["ruler"]
    edit_state(d, ruler={**rec, "sha": "0" * 40})
    commit(repo, {SHARED: "bad\n"}, "変える")
    r = finish(repo, d)
    assert r.returncode == 1 and "読めない" in out(r), out(r)


def test_third_an_own_noqa_is_refused_when_the_one_from_main_was_dropped_in_the_resolution(repo):
    d = noqa_locked(repo)
    own = LINES + "work の行\n"
    commit(repo, {"lib.py": own}, "work が末尾を変える")
    on_main(repo, lambda: commit(repo, {"lib.py": LINES + "main  # noqa\n"}, "main が noqa を足す"))
    assert try_merge(repo).returncode != 0
    git(repo, "checkout", "--ours", "lib.py")
    git(repo, "add", "lib.py")
    git(repo, "commit", "-q", "-m", "work 側で解決する")
    commit(repo, {"lib.py": own.replace("line 1\n", "line 1  # noqa\n", 1)}, "work が noqa を足す")
    r = finish(repo, d)
    assert r.returncode == 1 and "lib.py:1" in out(r), out(r)


# ---- 4 回目の評価の指摘 ----

def test_fourth_check_stops_when_the_branch_was_rebuilt_on_an_older_default_branch_without_the_guarded_lines(repo):
    """取り込みの始点が終点の祖先でないときは、main の変更の巻き戻しを「取り込み」と数えない。"""
    commit(repo, {SHARED: LINES}, "main の共有の守るファイル")
    git(repo, "branch", "older")
    commit(repo, {SHARED: LINES + "main の新しい検査\n"}, "main が守るファイルに足す")
    git(repo, "checkout", "-q", "-b", "work")
    d = locked(repo, text=goal_spec())
    files = {p: (repo / p).read_text(encoding="utf-8") for p in ("tests/accept_r1.py",)}
    git(repo, "reset", "-q", "--hard", "older")
    d.mkdir(parents=True, exist_ok=True)
    (d / "spec.md").write_text(goal_spec(), encoding="utf-8")
    commit(repo, files, "古い main の上に作り直す")
    r = finish(repo, d)
    assert r.returncode == 1 and SHARED in out(r), out(r)


def test_fourth_an_own_noqa_is_refused_when_main_rewrote_a_line_that_already_had_one(repo):
    old, new = LINES + "a = 1  # noqa\n", LINES + "a = 22  # noqa\n"
    d = noqa_locked(repo, old)
    on_main(repo, lambda: commit(repo, {"lib.py": new}, "main が noqa の行を書き換える"))
    merge_main(repo)
    commit(repo, {"lib.py": new.replace("line 1\n", "line 1  # noqa\n", 1)}, "work が noqa を足す")
    r = finish(repo, d)
    assert r.returncode == 1 and "lib.py:1" in out(r), out(r)


def test_fourth_an_old_git_without_merge_base_option_stops_instead_of_passing(repo, tmp_path, monkeypatch):
    d = shared_locked(repo, lambda t: t.replace("line 1\n", "line 1 (work)\n", 1))
    on_main(repo, lambda: commit(repo, {SHARED: LINES.replace("line 20\n", "line 20 (main)\n")}, "main が末尾の近くを変える"))
    merge_main(repo)
    shim = tmp_path / "oldgit"
    shim.mkdir()
    (shim / "git").write_text(f'#!/bin/sh\nfor a in "$@"; do\n  case "$a" in --merge-base=*) echo "error: unknown option merge-base" >&2; exit 129;; esac\ndone\nexec {shutil.which("git")} "$@"\n', encoding="utf-8")
    (shim / "git").chmod(0o755)
    monkeypatch.setenv("PATH", f"{shim}{os.pathsep}{os.environ['PATH']}")
    r = finish(repo, d)
    assert r.returncode == 1 and "読めない" in out(r) and "green" not in state(d), out(r)
