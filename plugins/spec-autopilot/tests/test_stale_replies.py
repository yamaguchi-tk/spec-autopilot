"""PR のスレッドで人が名指しした commit の直しが、PR の head で全部消えていたら、ready でマージを止め、merged でマージの記録を止める。
判定の関数（scripts/stale_replies.py）は一時の git repo で、ready・merged は偽の gh（スレッドの答えだけが代役）と実物の git・state・CLI で確かめる。"""
import json
import subprocess
import sys

import pytest

from test_autopilot import PLUGIN, make_done, repo, run, state  # noqa: F401
from test_overnight import GIT, checks, ci_await, full_spec, gh, git_head, merged_pr, night, wait_for_deploy  # noqa: F401

sys.path.insert(0, str(PLUGIN / "scripts"))
import stale_replies  # noqa: E402

COMMENTS = "api repos/{owner}/{repo}/pulls/7/comments"
PATH = "core.js"


def commit(repo, files, msg):
    for name, text in files.items():
        p = repo / name
        if text is None:
            p.unlink()
        else:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
    subprocess.run([*GIT, "add", "-A", "--", *files], cwd=repo, check=True)
    subprocess.run([*GIT, "commit", "-q", "-m", msg], cwd=repo, check=True)
    return git_head(repo)


def comment(id_, body="", path=PATH, kind="User", reply_to=None, at=None):
    row = {"id": id_, "user": {"login": "someone", "type": kind}, "path": path, "body": body,
           "html_url": f"https://example.test/pull/7#discussion_r{id_}", "created_at": at or f"2026-12-12T00:00:{id_:02d}Z"}
    if reply_to:
        row["in_reply_to_id"] = reply_to
    return row


def jsonl(*rows):
    return "\n".join(json.dumps(r) for r in rows) + "\n"


def stale(comments, repo, head=None):
    return stale_replies.stale_threads(comments, repo, head or git_head(repo))


def fixed_then_removed(repo):
    """core.js に直しの 2 行を足す commit S と、その 2 行を全部消す commit。S の sha を返す。"""
    commit(repo, {PATH: "keep\n"}, "base")
    s = commit(repo, {PATH: "keep\nfix one\nfix two\n"}, "fix")
    commit(repo, {PATH: "keep\n"}, "later task")
    return s


# --- R1・R2: 判定の関数 ---

def test_a_human_reply_naming_a_commit_whose_added_lines_are_all_gone_is_stale(repo):
    s = fixed_then_removed(repo)
    found = stale([comment(1, "指摘"), comment(2, f"{s[:10]} で対応した", reply_to=1)], repo)
    assert found == [{"path": PATH, "url": "https://example.test/pull/7#discussion_r2", "sha": s[:7]}]


def test_bot_comments_are_skipped_when_picking_the_last_human_comment(repo):
    s = fixed_then_removed(repo)
    rows = [comment(1, "指摘", kind="Bot"), comment(2, f"fixed in {s}", reply_to=1), comment(3, "自動の返信", kind="Bot", reply_to=1)]
    assert [x["url"] for x in stale(rows, repo)] == ["https://example.test/pull/7#discussion_r2"]


def test_a_thread_of_bot_comments_only_is_not_stale(repo):
    s = fixed_then_removed(repo)
    assert stale([comment(1, f"fixed in {s}", kind="Bot")], repo) == []


def test_a_later_human_reply_becomes_the_last_comment(repo):
    s = fixed_then_removed(repo)
    rows = [comment(1, "指摘"), comment(2, f"{s} で対応した", reply_to=1),
            comment(3, "core.js の 1 行目に残っている", reply_to=1)]
    assert stale(rows, repo) == []  # 最後の人のコメントは commit を名指ししない
    rows.append(comment(4, f"やはり {s} は消えた", reply_to=1))
    assert len(stale(rows, repo)) == 1


def test_a_comment_without_a_commit_in_the_local_git_is_not_stale(repo):
    fixed_then_removed(repo)
    rows = [comment(1, "対応した"), comment(2, "abcdef1234567 で対応した deadbeef", reply_to=1)]  # どちらの 16 進の語も手元に無い
    assert stale(rows, repo) == []


def test_a_hex_word_inside_a_longer_word_is_not_a_commit_name(repo):
    s = fixed_then_removed(repo)
    assert stale([comment(1, f"x{s} {s}z {s}_1")], repo) == []
    assert len(stale([comment(1, f"({s}).")], repo)) == 1


def test_the_first_named_commit_in_the_body_order_decides(repo):
    s = fixed_then_removed(repo)
    keep = commit(repo, {PATH: "keep\nnew line\n"}, "unrelated")
    assert stale([comment(1, f"{keep} と {s}")], repo, git_head(repo)) == []  # 最初に出た commit は行が残る
    assert len(stale([comment(1, f"{s} と {keep}")], repo, git_head(repo))) == 1


def test_a_commit_that_did_not_change_the_thread_path_is_not_stale(repo):
    commit(repo, {PATH: "keep\n"}, "base")
    other = commit(repo, {"other.js": "a\nb\n"}, "other file")
    commit(repo, {"other.js": "x\n"}, "later")
    assert stale([comment(1, f"{other} で対応した")], repo) == []


def test_a_commit_that_only_removed_lines_from_the_file_is_not_stale(repo):
    commit(repo, {PATH: "keep\nold\n"}, "base")
    s = commit(repo, {PATH: "keep\n"}, "remove only")
    assert stale([comment(1, f"{s} で対応した")], repo) == []


def test_one_added_line_that_stays_at_head_is_not_stale(repo):
    commit(repo, {PATH: "keep\n"}, "base")
    s = commit(repo, {PATH: "keep\nfix one\nfix two\n"}, "fix")
    commit(repo, {PATH: "keep\nfix two\n"}, "later")
    assert stale([comment(1, f"{s} で対応した")], repo) == []


def test_a_repeated_line_counts_by_occurrence_not_by_presence(repo):
    commit(repo, {PATH: "}\n"}, "base")
    s = commit(repo, {PATH: "}\n}\n"}, "add a closing brace")
    commit(repo, {PATH: "}\n"}, "later")  # 「}」は head にあるが、足した分の数が減った
    assert len(stale([comment(1, f"{s} で対応した")], repo)) == 1
    commit(repo, {PATH: "}\n}\n"}, "restore")
    assert stale([comment(1, f"{s} で対応した")], repo) == []


def test_a_file_missing_at_head_is_stale(repo):
    commit(repo, {"keep.js": "k\n"}, "base")
    s = commit(repo, {PATH: "fix\n"}, "fix")
    commit(repo, {PATH: None}, "rename away")
    assert len(stale([comment(1, f"{s} で対応した")], repo)) == 1


def test_whitespace_only_changes_do_not_hide_a_line_and_blank_lines_are_not_counted(repo):
    commit(repo, {PATH: "keep\n"}, "base")
    s = commit(repo, {PATH: "keep\n\n    fix\n"}, "fix")
    commit(repo, {PATH: "keep\nfix\n\n"}, "reindent")  # 前後の空白を除くと同じ行が残る
    assert stale([comment(1, f"{s} で対応した")], repo) == []
    s2 = commit(repo, {PATH: "keep\nfix\n\n\n"}, "blank only")
    assert stale([comment(1, f"{s2} で対応した")], repo) == []  # 足した行が 0 件


def test_a_root_commit_is_compared_with_the_empty_tree(repo):
    s = commit(repo, {PATH: "fix\n"}, "root")
    commit(repo, {PATH: "other\n"}, "later")
    assert len(stale([comment(1, f"{s} で対応した")], repo)) == 1


def test_a_path_with_pathspec_characters_is_read_literally(repo):
    odd = "a[1]*.js"
    commit(repo, {"keep.js": "k\n", "a1.js": "x\n"}, "base")
    s = commit(repo, {odd: "fix\n", "a1.js": "x\ny\n"}, "fix")
    commit(repo, {odd: "gone\n"}, "later")
    assert len(stale([comment(1, f"{s} で対応した", path=odd)], repo)) == 1


def test_a_path_with_a_newline_is_dropped(repo):
    s = fixed_then_removed(repo)
    assert stale([comment(1, f"{s} で対応した", path="core.js\nother")], repo) == []


def test_an_unreadable_head_stops_instead_of_calling_every_line_gone(repo):
    s = fixed_then_removed(repo)
    with pytest.raises(stale_replies.Unreadable):
        stale_replies.stale_threads([comment(1, f"{s} で対応した")], repo, "0" * 40)


def test_no_comments_do_not_touch_git(tmp_path):
    assert stale_replies.stale_threads([], tmp_path / "missing", "0" * 40) == []


# --- R1・R3: ready ---

def ready_at_head(repo, gh, rows):
    """直しを足して消した履歴の上で評価役と CI を通し、PR のスレッドの答えを置く。(d, S)。"""
    d = full_spec(repo)  # 新しい repo のうちに承認する（履歴を足した後は既存の repo として影響範囲を求められる）
    s = fixed_then_removed(repo)
    make_done(repo, d)
    wait_for_deploy(d)
    head = git_head(repo)
    gh.answers("pr view", [{"out": {"state": "OPEN", "headRefOid": head}}])
    gh.answers("pr checks", [checks("pass")])
    assert ci_await(repo, d).returncode == 0
    gh.answers(COMMENTS, [{"out": jsonl(*rows(s))}])
    return d, s


def test_ready_stops_when_the_named_commit_lines_are_gone_and_names_the_thread(repo, gh):
    d, s = ready_at_head(repo, gh, lambda s: [comment(1, "指摘"), comment(2, f"{s[:9]} で対応した", reply_to=1)])
    r = night(repo, "ready", str(d), "--pr", "7")
    assert r.returncode == 1, r.stdout
    assert PATH in r.stdout and "https://example.test/pull/7#discussion_r2" in r.stdout and s[:7] in r.stdout
    assert "元の指摘" in r.stdout and "スレッドに返" in r.stdout


@pytest.mark.parametrize("rows", [
    lambda s: [comment(1, f"{s} で対応した", kind="Bot")],
    lambda s: [comment(1, "対応した")],
    lambda s: [comment(1, f"{s} で対応した", path="other.js")],
    lambda s: [comment(1, f"{s} で対応した"), comment(2, "core.js の 1 行目で成り立つ", reply_to=1)],
], ids=["bot only", "no commit", "other path", "later human reply"])
def test_ready_passes_for_a_thread_the_check_lets_through(repo, gh, rows):
    d, _ = ready_at_head(repo, gh, rows)
    r = night(repo, "ready", str(d), "--pr", "7")
    assert r.returncode == 0 and "ready:" in r.stdout, r.stdout


def test_ready_passes_when_the_pr_has_no_inline_comments(repo, gh):
    d, _ = ready_at_head(repo, gh, lambda s: [])
    assert night(repo, "ready", str(d), "--pr", "7").returncode == 0


def test_ready_stops_when_the_inline_comments_cannot_be_read(repo, gh):
    d, _ = ready_at_head(repo, gh, lambda s: [])
    gh.answers(COMMENTS, [{"out": "", "err": "HTTP 502", "code": 1}])
    r = night(repo, "ready", str(d), "--pr", "7")
    assert r.returncode == 1 and "読めなかった" in r.stdout and "gh api repos/{owner}/{repo}/pulls/7/comments --paginate" in r.stdout
    gh.answers(COMMENTS, [{"out": "{broken\n"}])
    r = night(repo, "ready", str(d), "--pr", "7")
    assert r.returncode == 1 and "読めなかった" in r.stdout


def test_ready_for_a_rollback_does_not_read_the_threads(repo, gh):
    d, _ = ready_at_head(repo, gh, lambda s: [comment(2, f"{s} で対応した")])
    night(repo, "ready", str(d), "--pr", "7", "--rollback")
    assert not any("pulls/7/comments" in c for c in gh.calls())


# --- R5: merged ---

def merged_at_head(repo, gh, rows):
    d = full_spec(repo)  # 新しい repo のうちに承認する（履歴を足した後は既存の repo として影響範囲を求められる）
    s = fixed_then_removed(repo)
    make_done(repo, d)
    wait_for_deploy(d)
    gh.answers("pr view", [merged_pr(git_head(repo))])
    gh.answers(COMMENTS, [{"out": jsonl(*rows(s))}])
    return d, s


def test_merged_does_not_record_the_merge_while_a_named_commit_is_gone_and_check_stays_red(repo, gh):
    d, s = merged_at_head(repo, gh, lambda s: [comment(1, "指摘"), comment(2, f"{s[:9]} で対応した", reply_to=1)])
    r = night(repo, "merged", str(d), "--pr", "7")
    assert r.returncode == 1, r.stdout
    assert PATH in r.stdout and "discussion_r2" in r.stdout and s[:7] in r.stdout and "後続の PR" in r.stdout
    assert not state(d).get("merges")
    assert "今の HEAD を含むマージを確かめていない" in run(repo, "check", str(d)).stdout


def test_merged_records_after_a_reply_says_where_it_holds_now(repo, gh):
    d, s = merged_at_head(repo, gh, lambda s: [comment(1, "指摘"), comment(2, f"{s[:9]} で対応した", reply_to=1)])
    assert night(repo, "merged", str(d), "--pr", "7").returncode == 1
    gh.answers(COMMENTS, [{"out": jsonl(comment(1, "指摘"), comment(2, f"{s[:9]} で対応した", reply_to=1),
                                        comment(3, "core.js の 1 行目で成り立つ（後続の PR 8）", reply_to=1))}])
    r = night(repo, "merged", str(d), "--pr", "7")
    assert r.returncode == 0, r.stdout
    assert state(d)["merges"][0]["pr"] == 7
    assert "今の HEAD を含むマージを確かめていない" not in run(repo, "check", str(d)).stdout


def test_merged_keeps_stopping_for_a_reply_that_names_a_later_commit(repo, gh):
    d, s = merged_at_head(repo, gh, lambda s: [comment(1, f"{s} で対応した")])
    later = commit(repo, {PATH: "keep\nlater fix\n"}, "later fix")
    commit(repo, {PATH: "keep\n"}, "later fix removed")
    gh.answers("pr view", [merged_pr(git_head(repo))])
    gh.answers(COMMENTS, [{"out": jsonl(comment(1, f"{s} で対応した"), comment(2, f"{later} で対応した", reply_to=1))}])
    assert night(repo, "merged", str(d), "--pr", "7").returncode == 1


def test_merged_stops_when_the_inline_comments_cannot_be_read(repo, gh):
    d, _ = merged_at_head(repo, gh, lambda s: [])
    gh.answers(COMMENTS, [{"out": "", "err": "HTTP 502", "code": 1}])
    r = night(repo, "merged", str(d), "--pr", "7")
    assert r.returncode == 1 and "読めなかった" in r.stdout and not state(d).get("merges")


def test_merged_records_a_pr_without_inline_comments_as_before(repo, gh):
    d, _ = merged_at_head(repo, gh, lambda s: [])
    assert night(repo, "merged", str(d), "--pr", "7").returncode == 0
    assert state(d)["merges"][0]["pr"] == 7
