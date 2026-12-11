"""stacked PR を自走のまま順にマージする（Issue #445）: 前の PR の ready・check・done の後の merged。
前の PR は作業ブランチの履歴の中の commit（core.js だけ）、最後の PR はその上の commit（ui.js・テスト）。gh は偽物で答える。"""
import json
import os
import subprocess

import pytest

from test_after_done import commit_file, iso, merged_after, put, spec_files  # noqa: F401
from test_autopilot import make_done, repo, run, state  # noqa: F401
from test_overnight import GIT, awaits, branch_of, checks, full_spec, gh, git_head, night  # noqa: F401
from test_runlog import rows

SCOPE = "マージまで"
PR1_BRANCH = "stack-1"


def sha(repo, rev):
    return subprocess.run(["git", "rev-parse", rev], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()


def build(repo, later_changes_core=False):
    """spec と、前の PR の head（core.js だけの commit）・最後の PR の tip（評価役が見た版）。(d, 前の PR の head)。"""
    d = full_spec(repo, SCOPE)
    commit_file(repo, "core.js", "export const core = 1\n", "stack 1: core")
    first = git_head(repo)
    (repo / "ui.js").write_text("export const ui = 1\n", encoding="utf-8")
    if later_changes_core:
        (repo / "core.js").write_text("export const core = 2\n", encoding="utf-8")
    make_done(repo, d)  # 評価役の巡（tip の commit に core.test.js・ui.js が入る）
    return d, first


def view(head, branch=PR1_BRANCH, files=("core.js",), total=None):
    return {"out": {"state": "OPEN", "headRefOid": head, "headRefName": branch,
                    "files": [{"path": p} for p in files], "changedFiles": len(files) if total is None else total}}


def ci(repo, gh, d, pr, head, branch):
    gh.answers("pr view", [{"out": {"headRefOid": head, "headRefName": branch}}])
    gh.answers("pr checks", [checks("pass")])
    r = night(repo, "await", str(d), "--kind", "ci", "--pr", str(pr), "--interval", "0")
    assert r.returncode == 0, r.stdout + r.stderr


def ready(repo, gh, d, pr, v):
    gh.answers("pr view", [v])
    return night(repo, "ready", str(d), "--pr", str(pr))


def merged(repo, gh, d, pr, head, branch, sha_="m1"):
    gh.answers("pr view", [{"out": {"state": "MERGED", "mergedAt": "2026-12-11T00:00:00Z", "mergeCommit": {"oid": sha_},
                                    "headRefOid": head, "headRefName": branch}}])
    r = night(repo, "merged", str(d), "--pr", str(pr))
    assert r.returncode == 0, r.stdout + r.stderr


def orphan(repo, rev, msg="stack 1"):
    """親の無い commit（作業ブランチの外で作った head。Issue #445 の #451）。"""
    tree = sha(repo, f"{rev}^{{tree}}")
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}
    return subprocess.run(["git", "commit-tree", tree, "-m", msg], cwd=repo, env=env, capture_output=True, text=True, check=True).stdout.strip()


def rebuild(repo, first, tip):
    """作業ブランチを塊ごとの commit の列に組み直す（最後の tree は同じ。評価役の sha は今の HEAD の祖先でなくなる）。(前の PR の head, 新しい tip)。"""
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}
    one = subprocess.run(["git", "commit-tree", sha(repo, f"{first}^{{tree}}"), "-m", "chunk 1"], cwd=repo, env=env,
                         capture_output=True, text=True, check=True).stdout.strip()
    two = subprocess.run(["git", "commit-tree", sha(repo, f"{tip}^{{tree}}"), "-p", one, "-m", "chunk 2"], cwd=repo, env=env,
                         capture_output=True, text=True, check=True).stdout.strip()
    subprocess.run(["git", "reset", "-q", "--hard", two], cwd=repo, check=True)
    assert subprocess.run(["git", "diff", "--quiet", tip, "HEAD"], cwd=repo).returncode == 0
    assert subprocess.run(["git", "merge-base", "--is-ancestor", tip, "HEAD"], cwd=repo).returncode != 0
    return one, two


# --- R1: ready ---

def test_ready_accepts_the_first_pr_of_a_stack_cut_from_the_work_branch_history(repo, gh):
    d, first = build(repo)
    ci(repo, gh, d, 1, first, PR1_BRANCH)
    r = ready(repo, gh, d, 1, view(first))
    assert r.returncode == 0, r.stdout + r.stderr
    assert "ready" in r.stdout


def test_ready_accepts_the_first_pr_of_a_stack_after_the_work_branch_was_rebuilt_into_commits(repo, gh):
    d, first = build(repo)
    one, two = rebuild(repo, first, git_head(repo))
    ci(repo, gh, d, 1, one, PR1_BRANCH)
    r = ready(repo, gh, d, 1, view(one))
    assert r.returncode == 0, r.stdout + r.stderr


def test_ready_refuses_the_first_pr_whose_head_is_not_an_ancestor_of_head(repo, gh):
    d, first = build(repo)
    cut = orphan(repo, first)
    ci(repo, gh, d, 1, cut, PR1_BRANCH)
    r = ready(repo, gh, d, 1, view(cut))
    assert r.returncode == 1 and "評価役が見た HEAD" in r.stdout


def test_ready_refuses_the_first_pr_when_a_later_commit_changed_its_code_file(repo, gh):
    d, first = build(repo, later_changes_core=True)
    ci(repo, gh, d, 1, first, PR1_BRANCH)
    r = ready(repo, gh, d, 1, view(first))
    assert r.returncode == 1 and "core.js" in r.stdout and "ERROR" in r.stdout


def test_ready_refuses_the_first_pr_whose_files_gh_did_not_return_in_full(repo, gh):
    d, first = build(repo)
    ci(repo, gh, d, 1, first, PR1_BRANCH)
    r = ready(repo, gh, d, 1, view(first, total=101))
    assert r.returncode == 1 and "全部を読めない" in r.stdout


def test_ready_still_requires_ci_on_the_head_of_the_first_pr(repo, gh):
    d, first = build(repo)
    r = ready(repo, gh, d, 1, view(first))
    assert r.returncode == 1 and "CI" in r.stdout


def test_ready_refuses_the_first_pr_when_the_head_differs_from_the_review_by_code_after_the_review(repo, gh):
    d, first = build(repo)
    commit_file(repo, "later.js", "x\n", "code after the review")  # 今の HEAD と評価役の違いがコード
    ci(repo, gh, d, 1, first, PR1_BRANCH)
    r = ready(repo, gh, d, 1, view(first))
    assert r.returncode == 1 and "評価役が見た HEAD" in r.stdout


# --- R2: check・done ---

def test_check_pr_accepts_the_first_pr_of_a_stack_from_the_work_branch_after_the_ci_wait(repo, gh):
    d, first = build(repo)
    ci(repo, gh, d, 1, first, PR1_BRANCH)
    r = run(repo, "check", str(d), "--stage", "pr")
    assert r.returncode == 0, r.stdout


def test_check_pr_accepts_a_rebuilt_series_after_the_merge_record_of_the_first_pr(repo, gh):
    d, first = build(repo)
    one, two = rebuild(repo, first, git_head(repo))
    merged(repo, gh, d, 1, one, PR1_BRANCH)
    r = run(repo, "check", str(d), "--stage", "pr")
    assert r.returncode == 0, r.stdout


def test_check_pr_still_fails_when_code_was_added_after_the_review_on_top_of_the_first_pr(repo, gh):
    d, first = build(repo)
    ci(repo, gh, d, 1, first, PR1_BRANCH)
    commit_file(repo, "later.js", "x\n", "code after the review")
    r = run(repo, "check", str(d), "--stage", "pr")
    assert r.returncode == 1 and "最後のレビューの後に、テスト・文書の外のコードが変わった" in r.stdout


def test_done_waits_for_the_merge_of_the_last_pr_when_the_later_pr_has_code(repo, gh):
    d, first = build(repo)
    merged(repo, gh, d, 1, first, PR1_BRANCH)
    r = run(repo, "done", str(d))
    assert r.returncode == 1 and "マージを確かめていない" in r.stdout
    merged(repo, gh, d, 2, git_head(repo), branch_of(repo), "m2")
    r = run(repo, "done", str(d))
    assert r.returncode == 0, r.stdout


def test_done_passes_on_the_merge_of_the_first_pr_alone_when_the_later_pr_has_only_tests_and_docs(repo, gh):
    """限界の測定: 後の PR がテスト・文書だけの stack は、前の PR のマージの記録だけで done が通る（今と同じ）。"""
    d = full_spec(repo, SCOPE)
    commit_file(repo, "core.js", "export const core = 1\n", "stack 1: code")
    first = git_head(repo)
    make_done(repo, d)  # tip はテストだけを足す
    merged(repo, gh, d, 1, first, PR1_BRANCH)
    assert run(repo, "done", str(d)).returncode == 0


# --- 1 本の筋 ---

def test_a_stack_goes_through_ready_merged_in_order_and_done_after_the_last_merge(repo, gh):
    d, first = build(repo)
    tip = git_head(repo)
    ci(repo, gh, d, 1, first, PR1_BRANCH)
    ci(repo, gh, d, 2, tip, branch_of(repo))  # 2 本目の CI は、base を付け替える前でも取れる
    assert ready(repo, gh, d, 1, view(first)).returncode == 0
    merged(repo, gh, d, 1, first, PR1_BRANCH)
    assert ready(repo, gh, d, 2, view(tip, branch_of(repo), ("ui.js", "core.test.js"))).returncode == 0
    assert run(repo, "done", str(d)).returncode == 1  # 前の PR のマージだけでは done にならない
    merged(repo, gh, d, 2, tip, branch_of(repo), "m2")
    assert [m["pr"] for m in state(d)["merges"]] == [1, 2]
    assert run(repo, "done", str(d)).returncode == 0


# --- R3: done の後の merged ---

def parked_done(repo, park=True, review_timeout=None):
    d = full_spec(repo, SCOPE)
    if park:
        assert night(repo, "park", str(d), "--kind", "merge", "--op", "gh pr merge 7", "--reason", "必須レビュー").returncode == 0
    if review_timeout:  # 承認の待ちが上限を過ぎた: exempt_kinds が merge を「積んだもの」として免除する
        review_timeout.answers("pr view", [{"out": {"reviewDecision": "REVIEW_REQUIRED", "headRefOid": "h7"}}])
        assert night(repo, "await", str(d), "--kind", "review", "--pr", "7", "--interval", "0", "--timeout-min", "0").returncode == 2
    (repo / "core.js").write_text("export const core = 1\n", encoding="utf-8")
    (repo / "ui.js").write_text("export const ui = 1\n", encoding="utf-8")
    make_done(repo, d)
    if park or review_timeout:
        assert run(repo, "done", str(d)).returncode == 0, "done"
    else:  # マージを確かめずには done にならないので、done の後の形を state に書く
        put(d, phase="done", done_at=state(d)["created_at"] + 60)
    s = state(d)
    put(d, created_at=s["created_at"] - 7200, done_at=s["done_at"] - 7200)
    return d


def test_merged_after_done_records_the_human_merge_of_a_spec_that_parked_the_merge(repo, gh):
    d = parked_done(repo)
    gh.answers("pr view", [merged_after(repo, d)])
    r = night(repo, "merged", str(d), "--pr", "7")
    assert r.returncode == 0, r.stdout + r.stderr
    s = state(d)
    assert s["phase"] == "done" and [m["pr"] for m in s["merges"]] == [7]
    assert rows()[-1]["kind"] == "merged"


def test_merged_after_done_records_the_human_merge_of_a_spec_whose_review_await_timed_out(repo, gh):
    d = parked_done(repo, park=False, review_timeout=gh)
    gh.answers("pr view", [merged_after(repo, d)])
    r = night(repo, "merged", str(d), "--pr", "7")
    assert r.returncode == 0, r.stdout + r.stderr
    s = state(d)
    assert s["phase"] == "done" and [m["pr"] for m in s["merges"]] == [7]
    assert rows()[-1]["kind"] == "merged"


def test_merged_after_done_refuses_a_spec_whose_review_await_timed_out_before_its_building_merge(repo, gh):
    """承認の待ちが上限を過ぎた後に、自走の中でマージを記録して done にした spec は、マージを積んでいない（exempt_kinds と同じ判定）。"""
    d = parked_done(repo, park=False, review_timeout=gh)
    s = state(d)
    f = d / "awaits.jsonl"
    rows_ = [dict(json.loads(x), at=s["done_at"] - 600) for x in f.read_text(encoding="utf-8").splitlines() if x]
    f.write_text("".join(json.dumps(r) + "\n" for r in rows_), encoding="utf-8")
    put(d, approved_at=s["done_at"] - 3000, merges=[{"pr": 5, "at": s["done_at"] - 30, "sha": "m5", "head": "h5", "head_branch": "b5"}])
    gh.answers("pr view", [merged_after(repo, d)])
    r = night(repo, "merged", str(d), "--pr", "7")
    assert r.returncode == 1 and "PR まで" in r.stdout, r.stdout
    assert [m["pr"] for m in state(d)["merges"]] == [5]


def test_merged_after_done_refuses_a_spec_that_parked_the_merge_before_its_building_merge(repo, gh):
    """park --kind merge の後に自走の中でマージを記録して done にした spec（park の時点のマージ数と違う）は、マージを積んでいない。"""
    d = parked_done(repo)
    put(d, merges=[{"pr": 5, "at": state(d)["done_at"] - 30, "sha": "m5", "head": "h5", "head_branch": "b5"}])
    gh.answers("pr view", [merged_after(repo, d)])
    r = night(repo, "merged", str(d), "--pr", "7")
    assert r.returncode == 1 and "PR まで" in r.stdout, r.stdout
    assert [m["pr"] for m in state(d)["merges"]] == [5]


def test_merged_after_done_accepts_a_second_pr_after_the_first_done_merge_when_the_await_timed_out_after_the_building_merge(repo, gh):
    """done の後に 1 本目の merged を記録しても、2 本目は受ける（done の後のマージは時刻の基準にしない）。"""
    d = parked_done(repo, park=False, review_timeout=gh)
    s = state(d)
    f = d / "awaits.jsonl"
    rows_ = [dict(json.loads(x), at=s["done_at"] - 600) for x in f.read_text(encoding="utf-8").splitlines() if x]  # 実際の順: 承認の待ちの上限は done の前、人のマージは done の後
    f.write_text("".join(json.dumps(r) + "\n" for r in rows_), encoding="utf-8")
    put(d, approved_at=s["done_at"] - 3000)
    gh.answers("pr view", [merged_after(repo, d, minutes=30)])
    assert night(repo, "merged", str(d), "--pr", "7").returncode == 0
    gh.answers("pr view", [merged_after(repo, d, minutes=40)])
    r = night(repo, "merged", str(d), "--pr", "8")
    assert r.returncode == 0, r.stdout + r.stderr
    assert [m["pr"] for m in state(d)["merges"]] == [7, 8]


def test_merged_after_done_still_refuses_a_spec_that_did_not_park_the_merge(repo, gh):
    d = parked_done(repo, park=False)
    gh.answers("pr view", [merged_after(repo, d)])
    r = night(repo, "merged", str(d), "--pr", "7")
    assert r.returncode == 1 and "PR まで" in r.stdout
    assert not state(d).get("merges")


def test_merged_after_done_refuses_a_pr_of_another_spec_even_when_the_merge_was_parked(repo, gh):
    d = parked_done(repo)
    commit_file(repo, "b.js", "export const b = 1\n", "another spec")
    gh.answers("pr view", [merged_after(repo, d, files=[*spec_files(repo, d), "b.js"])])
    r = night(repo, "merged", str(d), "--pr", "99")
    assert r.returncode == 1 and "b.js" in r.stdout
    assert not state(d).get("merges")
