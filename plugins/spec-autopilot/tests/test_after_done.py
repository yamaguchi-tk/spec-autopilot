"""範囲が「PR まで」の spec で、done の後にマージと apply の時刻を記録する。"""
import json
import os
import subprocess

from test_autopilot import approved, implementer_ran, make_done, repo, run, state  # noqa: F401
from test_overnight import GIT, git_head, gh, merged_pr, night  # noqa: F401
from test_runlog import rows


def iso(epoch):
    from datetime import datetime
    return datetime.fromtimestamp(epoch).astimezone().isoformat()


EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"


def spec_files(repo, d):
    """この spec が（起点の無い repo の空の木から）評価役の commit までに変えたファイル。"""
    if not state(d).get("reviews"):  # 評価役の巡の無い spec（断る側のテスト）
        return []
    reviewed = state(d)["reviews"][-1]["sha"]
    out = subprocess.run(["git", "diff", "--name-only", "--no-renames", EMPTY_TREE, reviewed], cwd=repo, capture_output=True, text=True)
    return out.stdout.split()


def merged_after(repo, d, minutes=30, head=None, files=None, changed=None):
    """done の後に人がこの spec の PR をマージした gh の応答。files の既定はこの spec が変えたファイル全部。"""
    paths = spec_files(repo, d) if files is None else files
    return {"out": {"state": "MERGED", "mergedAt": iso(state(d)["done_at"] + minutes * 60), "mergeCommit": {"oid": "m1"},
                    "headRefOid": head or git_head(repo), "files": [{"path": p} for p in paths],
                    "changedFiles": len(paths) if changed is None else changed}}


def commit_file(repo, name, text, msg="later"):
    (repo / name).write_text(text, encoding="utf-8")
    subprocess.run(["git", "add", name], cwd=repo, check=True)
    subprocess.run([*GIT, "commit", "-qm", msg], cwd=repo, check=True)


def partial_head(repo, d, *names):
    """評価役の commit から names のファイルだけを同じ中身で持つ、親の無い commit（stacked PR の最後でない PR の head）。"""
    reviewed = state(d)["reviews"][-1]["sha"]
    env = {**os.environ, "GIT_INDEX_FILE": str(repo / ".git" / "partial-index"), "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}
    for n in names:
        blob = subprocess.run(["git", "rev-parse", f"{reviewed}:{n}"], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()
        subprocess.run(["git", "update-index", "--add", "--cacheinfo", f"100644,{blob},{n}"], cwd=repo, env=env, check=True)
    tree = subprocess.run(["git", "write-tree"], cwd=repo, env=env, capture_output=True, text=True, check=True).stdout.strip()
    return subprocess.run(["git", "commit-tree", tree, "-m", "stack 1"], cwd=repo, env=env, capture_output=True, text=True, check=True).stdout.strip()


def with_merge(d):
    """人のマージを記録した形にする（applied は merged の後だけ受ける）。"""
    s = state(d)
    if not s.get("merges"):
        s.update(merges=[{"pr": 7, "at": s["done_at"] + 30, "head": "h1", "sha": "m1"}], merged_at=s["done_at"] + 30)
        (d / "state.json").write_text(json.dumps(s), encoding="utf-8")


def applied(repo, d, minutes=1, merge=True):
    if merge:
        with_merge(d)
    return night(repo, "applied", str(d), "--at", iso(state(d)["done_at"] + minutes * 60))


def put(d, **values):
    s = state(d)
    s.update(values)
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")


def done_spec(repo, d=None, start=None):
    """この spec を done にする。起点（start）のある既存の repo では、起点を handoff の前に入れる（handoff がその時点の HEAD で、
    この spec が変えたファイルを記録し、done の後の merged はその記録を読む）。"""
    d = d or approved(repo)
    if start:
        put(d, start=start)
    (repo / "core.js").write_text("export const core = 1\n", encoding="utf-8")  # この spec が変える code のファイル 2 つ
    (repo / "ui.js").write_text("export const ui = 1\n", encoding="utf-8")
    make_done(repo, d)
    assert run(repo, "done", str(d)).returncode == 0
    s = state(d)  # apply の時刻は「今」より後を受けないので、done を 2 時間前にずらす
    put(d, created_at=s["created_at"] - 7200, done_at=s["done_at"] - 7200)
    return d


def test_merged_records_the_merge_on_a_done_spec(repo, gh):
    d = done_spec(repo)
    gh.answers("pr view", [merged_after(repo, d)])
    r = night(repo, "merged", str(d), "--pr", "7")
    assert r.returncode == 0, r.stdout + r.stderr
    s = state(d)
    assert s["phase"] == "done" and [m["pr"] for m in s["merges"]] == [7] and s["merged_at"]


def test_applied_records_the_time_and_logs_done_and_apply_minutes(repo):
    d = done_spec(repo)
    s = state(d)
    s.update(created_at=s["done_at"] - 60 * 60)
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")
    r = applied(repo, d)
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(d)["applied_at"] >= s["done_at"]
    row = rows()[-1]
    assert row["kind"] == "applied" and row["done_min"] == 60.0 and row["applied_min"] >= 60.0
    assert "done まで 60.0 分" in r.stdout and "apply まで" in r.stdout


def test_applied_is_idempotent(repo):
    d = done_spec(repo)
    applied(repo, d)
    at = state(d)["applied_at"]
    assert applied(repo, d).returncode == 0
    assert state(d)["applied_at"] == at and [x["kind"] for x in rows()].count("applied") == 1


def test_applied_refuses_a_spec_that_is_not_done(repo):
    d = approved(repo)
    assert night(repo, "applied", str(d), "--at", iso(state(d)["created_at"] + 60)).returncode != 0
    assert "applied_at" not in state(d)


def test_merged_after_done_records_the_merge_time_from_github(repo, gh):
    from datetime import datetime
    d = done_spec(repo)
    gh.answers("pr view", [merged_after(repo, d)])
    assert night(repo, "merged", str(d), "--pr", "7").returncode == 0
    s = state(d)
    want = s["done_at"] + 30 * 60
    assert abs(s["merged_at"] - want) < 1 and abs(s["merges"][0]["at"] - want) < 1


def test_applied_takes_the_time_the_apply_finished(repo):
    from datetime import datetime
    d = done_spec(repo)
    s = state(d)
    at = s["done_at"] + 30 * 60
    with_merge(d)
    r = night(repo, "applied", str(d), "--at", datetime.fromtimestamp(at).astimezone().isoformat())
    assert r.returncode == 0, r.stdout + r.stderr
    assert abs(state(d)["applied_at"] - at) < 1


def test_applied_refuses_a_time_before_done(repo):
    from datetime import datetime
    d = done_spec(repo)
    early = datetime.fromtimestamp(state(d)["done_at"] - 60).astimezone().isoformat()
    assert night(repo, "applied", str(d), "--at", early).returncode != 0
    assert "applied_at" not in state(d)


def test_merged_after_done_is_only_for_a_spec_whose_scope_is_pr(repo, gh):
    from test_overnight import full_spec
    d = full_spec(repo)  # 範囲はマージ・デプロイ・QA まで
    s = state(d)
    s.update(phase="done", done_at=s["created_at"] + 60)
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")
    gh.answers("pr view", [merged_after(repo, d)])
    r = night(repo, "merged", str(d), "--pr", "7")
    assert r.returncode != 0 and "PR まで" in r.stdout + r.stderr
    assert not state(d).get("merges")


def test_merged_is_refused_outside_building_and_done(repo, gh):
    d = approved(repo)
    s = state(d)
    s["phase"] = "queued"
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")
    assert night(repo, "merged", str(d), "--pr", "7").returncode != 0
    assert not state(d).get("merges")


def test_applied_refuses_an_unreadable_time(repo):
    d = done_spec(repo)
    r = night(repo, "applied", str(d), "--at", "きのう")
    assert r.returncode != 0 and "時刻が読めない" in r.stdout + r.stderr
    assert "applied_at" not in state(d)


def test_applied_row_has_the_minutes_to_the_merge(repo, gh):
    d = done_spec(repo)
    gh.answers("pr view", [merged_after(repo, d)])
    night(repo, "merged", str(d), "--pr", "7")
    s = state(d)
    assert applied(repo, d, minutes=60).returncode == 0
    row = rows()[-1]
    assert row["merged_min"] == round((s["merged_at"] - s["created_at"]) / 60, 1) and row["prs"] == [7]


def test_applied_leaves_no_time_when_the_row_cannot_be_written(repo):
    import os
    from pathlib import Path
    d = done_spec(repo)
    (Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "runs.jsonl").unlink(missing_ok=True)
    (Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "runs.jsonl").mkdir(parents=True)
    assert applied(repo, d).returncode == 1
    assert "applied_at" not in state(d)


def test_applied_needs_the_time_the_apply_finished(repo):
    d = done_spec(repo)
    assert night(repo, "applied", str(d)).returncode != 0
    assert "applied_at" not in state(d)


def test_applied_refuses_a_time_in_the_future(repo):
    import time
    d = done_spec(repo)
    assert night(repo, "applied", str(d), "--at", iso(time.time() + 3600)).returncode != 0
    assert "applied_at" not in state(d)


def test_applied_refuses_a_different_time_once_recorded(repo):
    d = done_spec(repo)
    applied(repo, d, 1)
    at = state(d)["applied_at"]
    r = applied(repo, d, 2)
    assert r.returncode != 0 and "記録済み" in r.stdout + r.stderr
    assert state(d)["applied_at"] == at


def test_applied_is_only_for_a_spec_whose_scope_is_pr(repo):
    from test_overnight import full_spec
    d = full_spec(repo)
    s = state(d)
    s.update(phase="done", done_at=s["created_at"] + 60)
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")
    r = applied(repo, d)
    assert r.returncode != 0 and "PR まで" in r.stdout + r.stderr
    assert "applied_at" not in state(d)


def test_applied_needs_the_merge_recorded_first(repo):
    d = done_spec(repo)
    r = applied(repo, d, merge=False)
    assert r.returncode != 0 and "merged" in r.stdout + r.stderr
    assert "applied_at" not in state(d)


def test_applied_row_counts_the_minutes_to_the_last_merge(repo, gh):
    d = done_spec(repo)
    gh.answers("pr view", [merged_after(repo, d)])
    night(repo, "merged", str(d), "--pr", "7")
    s = state(d)
    s["merges"].append({**s["merges"][0], "pr": 8, "at": s["merges"][0]["at"] + 600})
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")
    assert applied(repo, d, minutes=60).returncode == 0
    row = rows()[-1]
    assert row["merged_min"] == round((s["merges"][0]["at"] + 600 - s["created_at"]) / 60, 1) and row["prs"] == [7, 8]


def test_merged_after_done_refuses_a_merge_before_done(repo, gh):
    d = done_spec(repo)
    gh.answers("pr view", [merged_after(repo, d, minutes=-60)])
    r = night(repo, "merged", str(d), "--pr", "7")
    assert r.returncode != 0 and "done より前" in r.stdout + r.stderr
    assert not state(d).get("merges")


def test_merged_after_done_refuses_a_head_that_is_not_in_the_repo(repo, gh):
    """R6: head が手元で読めなければ、head を fetch するよう言って記録しない。"""
    d = done_spec(repo)
    gh.answers("pr view", [merged_after(repo, d, head="0" * 40)])
    r = night(repo, "merged", str(d), "--pr", "7")
    assert r.returncode == 1 and "手元で読めない" in r.stdout and "fetch" in r.stdout
    assert not state(d).get("merges")


def test_merged_after_done_writes_a_row(repo, gh):
    d = done_spec(repo)
    gh.answers("pr view", [merged_after(repo, d)])
    assert night(repo, "merged", str(d), "--pr", "7").returncode == 0
    row = rows()[-1]
    assert row["kind"] == "merged" and row["prs"] == [7] and row["merged_min"] == round((state(d)["merged_at"] - state(d)["created_at"]) / 60, 1)


def test_applied_does_not_write_the_row_twice(repo):
    d = done_spec(repo)
    applied(repo, d)
    s = state(d)
    del s["applied_at"]  # 行を書いた後に state の保存だけが落ちた形
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")
    assert applied(repo, d).returncode == 0
    assert [x["kind"] for x in rows()].count("applied") == 1


def test_applied_and_merged_skip_an_unreadable_line_in_the_run_log(repo, gh):
    import os
    from pathlib import Path
    d = done_spec(repo)
    log = Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "runs.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8") as f:
        f.write('{"kind": "done", "spe\n[1, 2]\n')
    gh.answers("pr view", [merged_after(repo, d)])
    assert night(repo, "merged", str(d), "--pr", "7").returncode == 0
    assert night(repo, "applied", str(d), "--at", iso(state(d)["done_at"] + 3600)).returncode == 0


def test_applied_refuses_a_time_before_the_last_merge(repo):
    d = done_spec(repo)
    with_merge(d)  # done の 30 秒後にマージ
    r = night(repo, "applied", str(d), "--at", iso(state(d)["done_at"] + 10))
    assert r.returncode != 0 and "マージより前" in r.stdout + r.stderr
    assert "applied_at" not in state(d)


def test_merged_after_done_marks_a_head_whose_code_changed_after_the_review(repo, gh):
    """R4: done の後の直しで PR が変えた code のファイルの中身が評価役の commit と違う head は、印を付けて記録する。"""
    d = done_spec(repo)
    commit_file(repo, "core.js", "export const core = 2\n", "fix after done")
    gh.answers("pr view", [merged_after(repo, d)])
    r = night(repo, "merged", str(d), "--pr", "8")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(d)["merges"][0]["unreviewed"] is True and "評価の後" in r.stdout
    assert [x.get("unreviewed") for x in rows() if x["kind"] == "merged"] == [True]


def test_merged_after_done_does_not_mark_a_head_that_only_merged_the_default_branch(repo, gh):
    """R4: Update branch で既定のブランチの別のファイルを取り込んだだけの head（PR のファイルは評価役の commit と同じ）には印を付けない。"""
    d = done_spec(repo)
    commit_file(repo, "from_main.js", "x\n", "Merge branch main")
    gh.answers("pr view", [merged_after(repo, d)])
    r = night(repo, "merged", str(d), "--pr", "8")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "unreviewed" not in state(d)["merges"][0]


def test_merged_after_done_refuses_unreadable_times(repo, gh):
    d = done_spec(repo)
    s = state(d)
    s["done_at"] = None
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")
    gh.answers("pr view", [{"out": {"state": "MERGED", "mergedAt": "2026-12-03T00:00:00Z", "mergeCommit": {"oid": "m1"}, "headRefOid": git_head(repo)}}])
    r = night(repo, "merged", str(d), "--pr", "7")
    assert r.returncode == 1 and "読めない" in r.stdout + r.stderr
    assert not state(d).get("merges")


def test_merged_after_done_accepts_the_first_pr_of_a_stack(repo, gh):
    """R3: stacked PR の最後でない PR（評価役の commit を含まず、spec のファイルの一部を同じ中身で持つ head）は、印を付けずに記録する。"""
    d = done_spec(repo)
    head = partial_head(repo, d, "core.js")
    gh.answers("pr view", [merged_after(repo, d, head=head, files=["core.js"])])
    r = night(repo, "merged", str(d), "--pr", "9")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "unreviewed" not in state(d)["merges"][0]


def test_merged_after_done_refuses_a_pr_with_a_code_file_the_spec_did_not_change(repo, gh):
    """R1: 後に積んだ別の spec の PR（この spec が変えていない code のファイルを変える）は、ファイル名と確かめる文を出して断る。"""
    d = done_spec(repo)
    commit_file(repo, "b.js", "export const b = 1\n", "another spec")
    gh.answers("pr view", [merged_after(repo, d, files=[*spec_files(repo, d), "b.js"])])
    r = night(repo, "merged", str(d), "--pr", "99")
    assert r.returncode == 1 and "b.js" in r.stdout and "後に積んだ別の spec の PR でないかを確かめる" in r.stdout
    assert not state(d).get("merges")


def test_merged_after_done_refuses_a_pr_that_shares_no_file_with_the_spec(repo, gh):
    """R2: この spec が変えたファイルを 1 つも変えない PR（テストのファイルだけ）は断る。"""
    d = done_spec(repo)
    gh.answers("pr view", [merged_after(repo, d, files=["other.test.js"])])
    r = night(repo, "merged", str(d), "--pr", "99")
    assert r.returncode == 1 and "ERROR" in r.stdout
    assert not state(d).get("merges")


def test_merged_after_done_refuses_a_pr_whose_files_gh_did_not_return_in_full(repo, gh):
    """R5: gh が files を 100 件で切る（files が changedFiles より少ない）PR は、全部を読めないので見分けられないと言って断る。"""
    d = done_spec(repo)
    gh.answers("pr view", [merged_after(repo, d, files=["core.js", "ui.js"], changed=3)])
    r = night(repo, "merged", str(d), "--pr", "7")
    assert r.returncode == 1 and "全部を読めない" in r.stdout
    assert not state(d).get("merges")


def test_applied_is_idempotent_after_a_later_merge(repo):
    """前の版で記録したか、state.json を手で直して apply の後のマージがあっても、同じ --at の打ち直しは記録済みとして通る。"""
    d = done_spec(repo)
    applied(repo, d)
    s = state(d)
    s["merges"].append({"pr": 8, "at": s["applied_at"] + 60, "head": "h2", "sha": "m2"})
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")
    r = applied(repo, d)
    assert r.returncode == 0, r.stdout + r.stderr
    assert [x["kind"] for x in rows()].count("applied") == 1


def test_merged_after_done_refuses_a_merge_after_the_apply_was_recorded(repo, gh):
    """apply を記録した後のマージは、apply までの分と順が食い違うので受けない（applied は打ち直せない）。"""
    d = done_spec(repo)
    applied(repo, d)
    n = len(state(d)["merges"])
    gh.answers("pr view", [merged_after(repo, d, minutes=60)])
    r = night(repo, "merged", str(d), "--pr", "8")
    assert r.returncode != 0 and "apply を記録した後" in r.stdout + r.stderr
    assert len(state(d)["merges"]) == n


def git_out(repo, *args):
    return subprocess.run([*GIT, *args], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()


def done_with_origin(repo):
    """起点（start）と origin/HEAD のある既存の repo で、この spec を done にする。"""
    origin = repo.parent / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
    (repo / "docs" / "adr").mkdir(parents=True)
    (repo / "docs" / "adr" / "0000-base.md").write_text("base\n", encoding="utf-8")
    git_out(repo, "add", "-A")
    git_out(repo, "commit", "-qm", "base")
    b0 = git_head(repo)
    git_out(repo, "remote", "add", "origin", str(origin))
    git_out(repo, "push", "-q", "origin", "HEAD:refs/heads/main")
    git_out(repo, "fetch", "-q", "origin")
    git_out(repo, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
    return done_spec(repo, start=b0), b0


def test_merged_after_done_accepts_the_spec_pr_before_the_origin_is_fetched(repo, gh):
    """R1: 起点のある repo で、マージの後に origin を fetch していないこの spec の PR は記録する。"""
    d, _ = done_with_origin(repo)
    gh.answers("pr view", [merged_after(repo, d)])
    r = night(repo, "merged", str(d), "--pr", "21")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(d)["merges"][0]["pr"] == 21


def test_merged_after_done_accepts_the_spec_pr_after_a_merge_commit_and_fetch(repo, gh):
    """R1: 起点のある repo で、merge commit か早送りでマージして git fetch した後（origin/HEAD が評価役の commit を含む）も、この spec の PR を記録する。"""
    d, _ = done_with_origin(repo)
    git_out(repo, "push", "-q", "origin", "HEAD:refs/heads/main")
    git_out(repo, "fetch", "-q", "origin")
    gh.answers("pr view", [merged_after(repo, d)])
    r = night(repo, "merged", str(d), "--pr", "22")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "unreviewed" not in state(d)["merges"][0]


def test_merged_after_done_accepts_the_spec_pr_after_a_squash_merge_and_fetch(repo, gh):
    """R1: 起点のある repo で、squash でマージして git fetch した後（origin/HEAD が評価役の commit と同じ木の squash commit）も、この spec の PR を記録する。"""
    d, b0 = done_with_origin(repo)
    squash = git_out(repo, "commit-tree", git_out(repo, "rev-parse", "HEAD^{tree}"), "-p", b0, "-m", "squash")
    git_out(repo, "push", "-q", "origin", f"{squash}:refs/heads/main")
    git_out(repo, "fetch", "-q", "origin")
    gh.answers("pr view", [merged_after(repo, d)])
    r = night(repo, "merged", str(d), "--pr", "23")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "unreviewed" not in state(d)["merges"][0]


def done_after_main_moved(repo, take_in):
    """起点 B0（x.js あり）の後に既定のブランチが x.js を変え、spec のブランチがそれを take_in（merge は merge --no-ff、
    rebase は git rebase origin/main）で取り込んでから、起点を B0 にして done にする。"""
    origin = repo.parent / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
    d = approved(repo)
    commit_file(repo, "x.js", "export const x = 1\n", "base")
    b0 = git_head(repo)
    git_out(repo, "remote", "add", "origin", str(origin))
    git_out(repo, "push", "-q", "origin", "HEAD:refs/heads/main")
    me = git_out(repo, "rev-parse", "--abbrev-ref", "HEAD")
    git_out(repo, "checkout", "-q", "-b", "up")
    commit_file(repo, "x.js", "export const x = 2\n", "main changes x.js")
    git_out(repo, "push", "-q", "origin", "up:refs/heads/main")
    git_out(repo, "checkout", "-q", me)
    git_out(repo, "fetch", "-q", "origin")
    git_out(repo, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
    commit_file(repo, "core.js", "export const core = 0\n", "spec work")
    if take_in == "merge":
        git_out(repo, "merge", "-q", "--no-ff", "--no-edit", "origin/main")
    else:
        git_out(repo, "rebase", "-q", "origin/main")
    return done_spec(repo, d, start=b0)


def done_after_taking_in_main(repo):
    return done_after_main_moved(repo, "merge")


def test_merged_after_done_refuses_a_pr_touching_only_a_file_the_spec_took_in_from_main(repo, gh):
    """R1: spec のブランチが merge commit で取り込んだ既定のブランチの変更（x.js）は、この spec が変えたファイルに数えない。x.js だけを変える別の PR は断る。"""
    d = done_after_taking_in_main(repo)
    commit_file(repo, "x.js", "export const x = 3\n", "another spec changes x.js")
    gh.answers("pr view", [merged_after(repo, d, files=["x.js"])])
    r = night(repo, "merged", str(d), "--pr", "31")
    assert r.returncode == 1 and "x.js" in r.stdout and "後に積んだ別の spec の PR でないかを確かめる" in r.stdout
    assert not state(d).get("merges")


def test_merged_after_done_accepts_the_spec_pr_after_the_spec_took_in_main(repo, gh):
    """R1: 既定のブランチを merge commit で取り込んだ spec 自身の PR は、印を付けずに記録する。"""
    d = done_after_taking_in_main(repo)
    gh.answers("pr view", [merged_after(repo, d, files=["core.js", "ui.js", "core.test.js"])])
    r = night(repo, "merged", str(d), "--pr", "32")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "unreviewed" not in state(d)["merges"][0]


def test_merged_after_done_refuses_a_pr_touching_only_a_file_the_spec_took_in_by_rebase(repo, gh):
    """R1: spec のブランチが rebase で載せ替えた既定のブランチの変更（x.js）は、この spec が変えたファイルに数えない
    （handoff が統合先に入る前に記録する）。x.js だけを変える別の PR は断る。"""
    d = done_after_main_moved(repo, "rebase")
    commit_file(repo, "x.js", "export const x = 3\n", "another spec changes x.js")
    gh.answers("pr view", [merged_after(repo, d, files=["x.js"])])
    r = night(repo, "merged", str(d), "--pr", "33")
    assert r.returncode == 1 and "x.js" in r.stdout and "後に積んだ別の spec の PR でないかを確かめる" in r.stdout
    assert not state(d).get("merges")


def test_merged_after_done_accepts_the_spec_pr_after_the_spec_rebased_onto_main(repo, gh):
    """R1: 既定のブランチの上に rebase で載せ替えた spec 自身の PR は、印を付けずに記録する。"""
    d = done_after_main_moved(repo, "rebase")
    gh.answers("pr view", [merged_after(repo, d, files=["core.js", "ui.js", "core.test.js"])])
    r = night(repo, "merged", str(d), "--pr", "34")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "unreviewed" not in state(d)["merges"][0]


def test_merged_after_done_refuses_a_spec_without_the_record_of_its_files(repo, gh):
    """R1: handoff が、この spec が変えたファイルを評価役の commit で記録していない spec（この版より前に done にした）は、
    見分けられないと言って断る。"""
    d = done_spec(repo)
    put(d, handoffs=[{k: v for k, v in h.items() if k != "files"} for h in state(d)["handoffs"]])
    gh.answers("pr view", [merged_after(repo, d)])
    r = night(repo, "merged", str(d), "--pr", "7")
    assert r.returncode == 1 and "記録が無い" in r.stdout
    assert not state(d).get("merges")


def branch_taking_in_main(repo, d, origin_head):
    """起点（start）の無い新しい repo で、origin（bare）の main に other.js を push し、spec のブランチがそれを取り込んだ形にする。
    origin_head なら refs/remotes/origin/HEAD を作り、でなければ push だけをして fetch しない（origin/HEAD が無い）。"""
    origin = repo.parent / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
    subprocess.run(["git", "-C", str(origin), "symbolic-ref", "HEAD", "refs/heads/main"], check=True)
    assert not state(d).get("start")
    me = git_out(repo, "symbolic-ref", "--short", "HEAD")
    git_out(repo, "checkout", "-q", "--orphan", "other")
    commit_file(repo, "other.js", "export const other = 1\n", "another spec merged first")
    git_out(repo, "remote", "add", "origin", str(origin))
    git_out(repo, "push", "-q", "origin", "other:refs/heads/main")
    if origin_head:
        git_out(repo, "fetch", "-q", "origin")
        git_out(repo, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
    git_out(repo, "checkout", "-q", "-B", me, "origin/main")  # spec のブランチが既定のブランチを取り込んだ形


def test_merged_after_done_refuses_a_pr_with_only_files_taken_in_from_main_in_a_repo_without_a_start(repo, gh):
    """起点（start）の無い新しい repo でも、既定のブランチから取り込んだファイルはこの spec のファイルに数えず、
    取り込んだファイルだけを変える別の spec の PR を断る。"""
    d = approved(repo)
    branch_taking_in_main(repo, d, origin_head=True)
    d = done_spec(repo, d)
    gh.answers("pr view", [merged_after(repo, d, files=["other.js"])])
    r = night(repo, "merged", str(d), "--pr", "31")
    assert r.returncode == 1 and "other.js" in r.stdout and "後に積んだ別の spec の PR でないかを確かめる" in r.stdout, r.stdout + r.stderr
    assert not state(d).get("merges")


def test_merged_after_done_accepts_the_spec_pr_in_a_repo_without_a_start_that_took_in_main(repo, gh):
    """R3: 起点の無い repo で origin/HEAD があり、spec のブランチが既定のブランチを取り込んでいるとき、この spec が変えたファイルだけを
    変える PR は、unreviewed の印を付けずに記録する。"""
    d = approved(repo)
    branch_taking_in_main(repo, d, origin_head=True)
    d = done_spec(repo, d)
    gh.answers("pr view", [merged_after(repo, d, files=["core.js", "ui.js", "core.test.js"])])
    r = night(repo, "merged", str(d), "--pr", "35")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "unreviewed" not in state(d)["merges"][0]


def dispatched_with_commit(repo, d):
    """T1 を dispatch し、実装役の commit（core.js）と [x] を作る。handoff はまだ打たない。"""
    (d / "tasks.md").write_text("- [ ] T1: 規則のモジュール [R1, R2]\n", encoding="utf-8")
    assert night(repo, "dispatch", str(d), "--task", "T1").returncode == 0
    implementer_ran()
    commit_file(repo, "core.js", "export const core = 1\n", "impl")
    (d / "tasks.md").write_text("- [x] T1: 規則のモジュール [R1, R2]\n", encoding="utf-8")


def test_handoff_stops_and_points_to_set_head_when_origin_head_is_missing(repo):
    """R1: origin の remote があり origin/HEAD が無い repo（push だけで fetch していない）では、handoff は set-head を案内する ERROR を出して
    終了コード 1 を返し、handoffs に行を足さない。"""
    d = approved(repo)
    branch_taking_in_main(repo, d, origin_head=False)
    dispatched_with_commit(repo, d)
    r = night(repo, "handoff", str(d), "--task", "T1")
    assert r.returncode == 1 and "git remote set-head origin --auto" in r.stdout, r.stdout + r.stderr
    assert not state(d).get("handoffs")


def test_handoff_after_set_head_passes_and_leaves_files_taken_in_from_main_out_of_the_record(repo):
    """R2: set-head の後に handoff を打ち直すと通り、handoffs の files に既定のブランチから取り込んだ other.js が入らない。"""
    d = approved(repo)
    branch_taking_in_main(repo, d, origin_head=False)
    dispatched_with_commit(repo, d)
    assert night(repo, "handoff", str(d), "--task", "T1").returncode == 1
    git_out(repo, "remote", "set-head", "origin", "--auto")
    r = night(repo, "handoff", str(d), "--task", "T1")
    assert r.returncode == 0, r.stdout + r.stderr
    files = state(d)["handoffs"][-1]["files"]
    assert "core.js" in files and "other.js" not in files


def spec_branch_pushed_first(repo, start_first):
    """空の repo に spec のブランチ（feat）を、実装役の commit の後に push し、それが origin の既定のブランチになった形。start_first なら、
    起点（start）を決めて 1 commit 積んでから dispatch する（起点のある repo の形）。"""
    d = approved(repo)
    commit_file(repo, "base.js", "export const base = 1\n", "base")
    git_out(repo, "checkout", "-q", "-b", "feat")
    if start_first:
        put(d, start=git_head(repo))
        commit_file(repo, "pre.js", "export const pre = 1\n", "spec work before the dispatch")
    dispatched_with_commit(repo, d)
    publish_as_default(repo, "feat", "feat")
    return d


def publish_as_default(repo, local, remote_name):
    """手元の local を origin（bare）の remote_name として push し、それを origin の既定のブランチにして set-head する。"""
    origin = repo.parent / "origin.git"
    if not origin.exists():
        subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
        git_out(repo, "remote", "add", "origin", str(origin))
    git_out(repo, "push", "-q", "-u", "origin", f"{local}:{remote_name}")
    subprocess.run(["git", "-C", str(origin), "symbolic-ref", "HEAD", f"refs/heads/{remote_name}"], check=True)
    git_out(repo, "fetch", "-q", "origin")
    git_out(repo, "remote", "set-head", "origin", "--auto")


def test_handoff_stops_when_origin_head_points_at_the_spec_branch_in_a_repo_without_a_start(repo):
    """R1: 起点の無い repo で、origin/HEAD が spec のブランチ（feat）を指すとき、handoff は見分けられないと言い、set-head の案内を含む ERROR で
    終了コード 1 を返し、handoffs に行を足さない。"""
    d = spec_branch_pushed_first(repo, start_first=False)
    r = night(repo, "handoff", str(d), "--task", "T1")
    assert r.returncode == 1 and "spec のブランチを指していて見分けられない" in r.stdout and "git remote set-head origin --auto" in r.stdout, r.stdout + r.stderr
    assert not state(d).get("handoffs")


def test_handoff_stops_when_origin_head_points_at_the_spec_branch_that_has_commits_after_the_start(repo):
    """R1: 起点のある repo で、origin/HEAD が spec のブランチを指し、実装役の commit（起点の後）を含むときも止める。"""
    d = spec_branch_pushed_first(repo, start_first=True)
    r = night(repo, "handoff", str(d), "--task", "T1")
    assert r.returncode == 1 and "spec のブランチを指していて見分けられない" in r.stdout, r.stdout + r.stderr
    assert not state(d).get("handoffs")


def test_handoff_passes_when_origin_head_has_the_spec_branch_name_but_is_at_the_start(repo):
    """R1 の境界: origin/HEAD が今のブランチと同じ名前でも、その commit が起点の祖先（spec の commit を含まない）なら止めない。"""
    d = approved(repo)
    commit_file(repo, "base.js", "export const base = 1\n", "base")
    origin = repo.parent / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
    git_out(repo, "checkout", "-q", "-b", "feat")
    put(d, start=git_head(repo))
    git_out(repo, "remote", "add", "origin", str(origin))
    git_out(repo, "push", "-q", "origin", "feat")
    subprocess.run(["git", "-C", str(origin), "symbolic-ref", "HEAD", "refs/heads/feat"], check=True)
    git_out(repo, "fetch", "-q", "origin")
    git_out(repo, "remote", "set-head", "origin", "--auto")
    dispatched_with_commit(repo, d)
    r = night(repo, "handoff", str(d), "--task", "T1")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(d)["handoffs"][-1]["main_head"] == git_out(repo, "rev-parse", "refs/remotes/origin/HEAD")


def test_handoff_stops_when_the_spec_branch_was_pushed_under_another_name_in_a_repo_without_a_start(repo):
    """R1: 手元のブランチ（work）を別の名前（feat）で push して origin/HEAD になった形も、実装役の commit が origin/HEAD に入っているので止める
    （ブランチの名前では比べない）。"""
    d = approved(repo)
    commit_file(repo, "base.js", "export const base = 1\n", "base")
    git_out(repo, "checkout", "-q", "-b", "work")
    dispatched_with_commit(repo, d)
    publish_as_default(repo, "work", "feat")
    r = night(repo, "handoff", str(d), "--task", "T1")
    assert r.returncode == 1 and "spec のブランチを指していて見分けられない" in r.stdout and "git remote set-head origin --auto" in r.stdout, r.stdout + r.stderr
    assert not state(d).get("handoffs")


def next_dispatch_with_commit(repo, d, name):
    """T1 を閉じた後に T2 を dispatch し、実装役の commit（name）と [x] を作る。handoff はまだ打たない。"""
    (d / "tasks.md").write_text("- [x] T1: 規則のモジュール [R1, R2]\n- [ ] T2: 次 [R1]\n", encoding="utf-8")
    assert night(repo, "dispatch", str(d), "--task", "T2").returncode == 0
    implementer_ran()
    commit_file(repo, name, "export const next = 1\n", "impl 2")
    (d / "tasks.md").write_text("- [x] T1: 規則のモジュール [R1, R2]\n- [x] T2: 次 [R1]\n", encoding="utf-8")


def is_ancestor(repo, a, b):
    return subprocess.run(["git", "merge-base", "--is-ancestor", a, b], cwd=repo).returncode == 0


def test_handoff_stops_when_an_earlier_handoff_tip_reached_origin_head_before_the_merge_was_recorded(repo):
    """R1: マージを記録する前に、前の dispatch を閉じた handoff の tip（実装役の commit）を push して origin/HEAD になった後は、
    次の dispatch の commit が origin に無くても止める。"""
    d = approved(repo)
    commit_file(repo, "base.js", "export const base = 1\n", "base")
    git_out(repo, "checkout", "-q", "-b", "feat")
    dispatched_with_commit(repo, d)
    assert night(repo, "handoff", str(d), "--task", "T1").returncode == 0
    publish_as_default(repo, "feat", "feat")
    next_dispatch_with_commit(repo, d, "next.js")
    r = night(repo, "handoff", str(d), "--task", "T2")
    assert r.returncode == 1 and "spec のブランチを指していて見分けられない" in r.stdout, r.stdout + r.stderr
    assert not state(d).get("merges") and len(state(d)["handoffs"]) == 1


def follow_up_after_the_spec_pr_was_merged(repo, gh, how):
    """起点の無い repo で、origin/main から切った feat で T1 を handoff し、その PR を how（merge は merge commit、squash は squash）で
    origin/main にマージして merged で記録した後、QA の直し（T2）を origin/main から切った新しいブランチ fix で実装役に渡し、fix.js を
    commit する（references/after-pr.md の 6 の後続の PR）。(d, T1 の handoff の tip) を返す。"""
    d = approved(repo)
    commit_file(repo, "base.js", "export const base = 1\n", "base")
    git_out(repo, "checkout", "-q", "-B", "main")
    publish_as_default(repo, "main", "main")
    git_out(repo, "checkout", "-q", "-b", "feat")
    dispatched_with_commit(repo, d)
    assert night(repo, "handoff", str(d), "--task", "T1").returncode == 0
    tip = git_head(repo)
    git_out(repo, "checkout", "-q", "-b", "gh-merge", "origin/main")  # GitHub での PR のマージを、origin の main に直接作って代える
    if how == "merge":
        git_out(repo, "merge", "-q", "--no-ff", "--no-edit", "feat")
    else:
        git_out(repo, "merge", "-q", "--squash", "feat")
        git_out(repo, "commit", "-qm", "squash")
    git_out(repo, "push", "-q", "origin", "gh-merge:refs/heads/main")
    git_out(repo, "fetch", "-q", "origin")
    gh.answers("pr view", [merged_pr(tip, git_out(repo, "rev-parse", "gh-merge"))])
    r = night(repo, "merged", str(d), "--pr", "41")
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(d)["merges"][-1]["head"] == tip
    git_out(repo, "checkout", "-q", "-b", "fix", "origin/main")
    next_dispatch_with_commit(repo, d, "fix.js")
    assert not state(d).get("start")
    return d, tip


def test_handoff_passes_for_a_follow_up_pr_after_the_spec_pr_was_merged_by_merge_commit_and_recorded(repo, gh):
    """R1: 起点の無い repo で、spec の PR を merge commit で origin/main にマージして merged で記録した後、origin/main から切った fix で
    次の dispatch を handoff すると、前の dispatch の tip が origin/HEAD に入っていても（マージ済みなので除く）通り、files に fix.js が入る。"""
    d, tip = follow_up_after_the_spec_pr_was_merged(repo, gh, "merge")
    assert is_ancestor(repo, tip, "refs/remotes/origin/HEAD")
    r = night(repo, "handoff", str(d), "--task", "T2")
    assert r.returncode == 0, r.stdout + r.stderr
    assert len(state(d)["handoffs"]) == 2 and "fix.js" in state(d)["handoffs"][-1]["files"]


def test_handoff_passes_for_a_follow_up_pr_after_the_spec_pr_was_merged_by_squash_and_recorded(repo, gh):
    """R1: 同じ形で spec の PR を squash でマージした（origin/HEAD は前の dispatch の tip を含まない）後の後続の PR の handoff も通り、
    files に fix.js が入る。"""
    d, tip = follow_up_after_the_spec_pr_was_merged(repo, gh, "squash")
    assert not is_ancestor(repo, tip, "refs/remotes/origin/HEAD")
    r = night(repo, "handoff", str(d), "--task", "T2")
    assert r.returncode == 0, r.stdout + r.stderr
    assert len(state(d)["handoffs"]) == 2 and "fix.js" in state(d)["handoffs"][-1]["files"]


def test_handoff_stops_when_a_later_dispatch_tip_reached_origin_head_after_an_earlier_merge_was_recorded(repo, gh):
    """R1 の境界: 前の PR のマージを記録していても、除くのはその head の祖先だけ。マージを記録していない後続の dispatch の commit（fix.js）を
    origin/main に直接 push して origin/HEAD に入れた形は止め、handoffs に行を足さない。"""
    d, _ = follow_up_after_the_spec_pr_was_merged(repo, gh, "merge")
    git_out(repo, "push", "-q", "origin", "fix:refs/heads/main")
    git_out(repo, "fetch", "-q", "origin")
    r = night(repo, "handoff", str(d), "--task", "T2")
    assert r.returncode == 1 and "spec のブランチを指していて見分けられない" in r.stdout, r.stdout + r.stderr
    assert len(state(d)["handoffs"]) == 1


def main_branch_with_origin_main_ahead(repo, take_in):
    """起点（start）のある repo で、手元のブランチが既定と同じ名前 main。origin/main は起点の後に別の commit（y.js）で進んだだけで、
    take_in が merge なら dispatch の前に merge --no-ff、ff なら dispatch の前に早送り（git pull）、rebase なら実装役の commit の後に
    origin/main に載せ替え（git pull --rebase）、None なら取り込まない。spec の commit は origin に無い。"""
    d = approved(repo)
    commit_file(repo, "x.js", "export const x = 1\n", "base")
    git_out(repo, "checkout", "-q", "-B", "main")
    put(d, start=git_head(repo))
    origin = repo.parent / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
    subprocess.run(["git", "-C", str(origin), "symbolic-ref", "HEAD", "refs/heads/main"], check=True)
    git_out(repo, "remote", "add", "origin", str(origin))
    git_out(repo, "push", "-q", "origin", "main")
    git_out(repo, "checkout", "-q", "-b", "up")
    commit_file(repo, "y.js", "export const y = 1\n", "another spec merged first")
    git_out(repo, "push", "-q", "origin", "up:refs/heads/main")
    git_out(repo, "checkout", "-q", "main")
    git_out(repo, "fetch", "-q", "origin")
    git_out(repo, "remote", "set-head", "origin", "--auto")
    if take_in == "merge":
        git_out(repo, "merge", "-q", "--no-ff", "--no-edit", "origin/main")
    elif take_in == "ff":
        git_out(repo, "merge", "-q", "--ff-only", "origin/main")
    dispatched_with_commit(repo, d)
    if take_in == "rebase":
        git_out(repo, "rebase", "-q", "origin/main")
    return d


def test_handoff_passes_when_origin_main_only_moved_ahead_of_the_start_on_a_branch_named_main(repo):
    """R1: 手元が main で、origin/main が起点の後に別の commit（y.js）で進んだだけ（取り込まない）の形は止めず、core.js を記録し y.js を記録しない。"""
    d = main_branch_with_origin_main_ahead(repo, take_in=None)
    r = night(repo, "handoff", str(d), "--task", "T1")
    assert r.returncode == 0, r.stdout + r.stderr
    files = state(d)["handoffs"][-1]["files"]
    assert "core.js" in files and "y.js" not in files


def test_handoff_passes_when_a_branch_named_main_took_in_origin_main_by_merge_commit(repo):
    """R1: 手元が main で、起点の後に進んだ origin/main を merge --no-ff で取り込んだ形も止めず、取り込んだ y.js を記録に入れない。"""
    d = main_branch_with_origin_main_ahead(repo, take_in="merge")
    r = night(repo, "handoff", str(d), "--task", "T1")
    assert r.returncode == 0, r.stdout + r.stderr
    files = state(d)["handoffs"][-1]["files"]
    assert "core.js" in files and "y.js" not in files


def test_handoff_passes_when_a_branch_named_main_fast_forwarded_to_origin_main_before_the_commit(repo):
    """R1: 手元が main で、起点の後に進んだ origin/main を早送り（git pull）で取り込んでから実装役が commit した形は止めず、y.js を記録に入れない。"""
    d = main_branch_with_origin_main_ahead(repo, take_in="ff")
    r = night(repo, "handoff", str(d), "--task", "T1")
    assert r.returncode == 0, r.stdout + r.stderr
    files = state(d)["handoffs"][-1]["files"]
    assert "core.js" in files and "y.js" not in files


def test_handoff_passes_when_a_branch_named_main_rebased_the_commit_onto_origin_main(repo):
    """R1: 手元が main で、実装役の commit の後に、起点の後に進んだ origin/main に載せ替えた（git pull --rebase）形は止めず、y.js を記録に入れない。"""
    d = main_branch_with_origin_main_ahead(repo, take_in="rebase")
    r = night(repo, "handoff", str(d), "--task", "T1")
    assert r.returncode == 0, r.stdout + r.stderr
    files = state(d)["handoffs"][-1]["files"]
    assert "core.js" in files and "y.js" not in files


def branch_taking_in_main_from(repo, name):
    """remote の名前が name の repo（bare）の main に other.js を push し、spec のブランチ（spec）がそれを取り込んだ形にする。"""
    remote = repo.parent / f"{name}.git"
    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
    subprocess.run(["git", "-C", str(remote), "symbolic-ref", "HEAD", "refs/heads/main"], check=True)
    git_out(repo, "checkout", "-q", "--orphan", "other")
    commit_file(repo, "other.js", "export const other = 1\n", "another spec merged first")
    git_out(repo, "remote", "add", name, str(remote))
    git_out(repo, "push", "-q", name, "other:refs/heads/main")
    git_out(repo, "fetch", "-q", name)
    git_out(repo, "checkout", "-q", "-B", "spec", f"{name}/main")


def test_handoff_stops_and_points_to_rename_when_there_is_no_origin_remote(repo):
    """R2: remote が upstream だけで origin が無い repo では、handoff は origin が無いので見分けられないと言い、`git remote rename upstream origin` の
    案内を含む ERROR で終了コード 1 を返し、handoffs に行を足さない。rename して set-head した後は通り、取り込んだ other.js を記録に入れない。"""
    d = approved(repo)
    branch_taking_in_main_from(repo, "upstream")
    dispatched_with_commit(repo, d)
    r = night(repo, "handoff", str(d), "--task", "T1")
    assert r.returncode == 1 and "origin が無いので見分けられない" in r.stdout and "git remote rename upstream origin" in r.stdout, r.stdout + r.stderr
    assert not state(d).get("handoffs")
    git_out(repo, "remote", "rename", "upstream", "origin")
    git_out(repo, "remote", "set-head", "origin", "--auto")
    r = night(repo, "handoff", str(d), "--task", "T1")
    assert r.returncode == 0, r.stdout + r.stderr
    files = state(d)["handoffs"][-1]["files"]
    assert "core.js" in files and "other.js" not in files


def test_merged_after_done_refuses_a_handoff_record_from_before_main_head_was_recorded(repo, gh):
    """R3: 評価役の commit の handoff の行に main_head の欄が無い（取り込んだファイルを見分けたかを残す版より前の記録）spec は、
    古い版の記録なので見分けられないと言って断り、merges に行を足さない。"""
    d = done_spec(repo)
    put(d, handoffs=[{k: v for k, v in h.items() if k != "main_head"} for h in state(d)["handoffs"]])
    gh.answers("pr view", [merged_after(repo, d)])
    r = night(repo, "merged", str(d), "--pr", "7")
    assert r.returncode == 1 and "古い版の記録" in r.stdout and "見分けられない" in r.stdout, r.stdout + r.stderr
    assert not state(d).get("merges")


def test_merged_after_done_accepts_a_handoff_record_with_main_head_even_when_it_is_null(repo, gh):
    """R3: main_head の欄がある行（remote の無い repo では null）は、今と同じく見分けて記録する。"""
    d = done_spec(repo)
    assert "main_head" in state(d)["handoffs"][-1] and state(d)["handoffs"][-1]["main_head"] is None
    gh.answers("pr view", [merged_after(repo, d)])
    r = night(repo, "merged", str(d), "--pr", "7")
    assert r.returncode == 0, r.stdout + r.stderr
    assert [m["pr"] for m in state(d)["merges"]] == [7]
