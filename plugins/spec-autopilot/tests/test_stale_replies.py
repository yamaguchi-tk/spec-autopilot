"""PR のスレッドで人が名指しした commit の足した行が HEAD で全部消えていたら、check を通さない（docs/specs/2026-12-12-stale-reply-check-v2/spec.md）。

判定は `autopilot.py check` 経由で確かめる（end-to-end）。外の道具は代役にする: gh は PATH の先頭の偽の script
（`pr view --json number` は FAKE_GH_DIR/pr_number.txt、`api .../pulls/<n>/comments` は comments.txt と comments.rc で答えを決める）、
git・state・CLI は実物。
"""
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from test_min_fixtures import commit, git, gh_log, head, locked, out, repo, reviewed, run, state  # noqa: F401（repo は fixture）

PATH = "core.js"
PR = "7"
URL = "https://example.test/pull/7#discussion_r"
COMMENTS_COMMAND = "gh api repos/{owner}/{repo}/pulls/7/comments --paginate"

FAKE_GH = """#!/bin/sh
echo "$*" >> "$FAKE_GH_DIR/log"
d="$FAKE_GH_DIR"
case "$1 $2" in
  "pr checks") cat "$d/checks.txt"; exit "$(cat "$d/checks.rc")" ;;
  "pr merge") exit "$(cat "$d/merge.rc")" ;;
  "pr view")
    case "$*" in
      *number*) if [ -f "$d/pr_number.txt" ]; then cat "$d/pr_number.txt"; fi ;;
    esac
    exit 0 ;;
esac
if [ "$1" = api ]; then
  n=""
  if [ -f "$d/pr_number.txt" ]; then n="$(cat "$d/pr_number.txt")"; fi
  case "$2" in
    *"pulls/$n/comments"*)
      if [ -f "$d/comments.txt" ]; then cat "$d/comments.txt"; fi
      if [ -f "$d/comments.err" ]; then cat "$d/comments.err" >&2; fi
      exit "$(cat "$d/comments.rc" 2>/dev/null || echo 0)" ;;
  esac
fi
exit 0
"""


class Gh:
    """偽の gh の答えを決める。"""

    def __init__(self):
        self.dir = Path(os.environ["FAKE_GH_DIR"])

    def pr(self, number=PR):
        (self.dir / "pr_number.txt").write_text(f"{number}\n", encoding="utf-8")

    def no_pr(self):
        (self.dir / "pr_number.txt").unlink(missing_ok=True)

    def comments(self, *rows, rc=0, err=""):
        self.raw("".join(json.dumps(r) + "\n" for r in rows), rc=rc, err=err)

    def raw(self, text, rc=0, err=""):
        (self.dir / "comments.txt").write_text(text, encoding="utf-8")
        (self.dir / "comments.rc").write_text(str(rc), encoding="utf-8")
        (self.dir / "comments.err").write_text(err, encoding="utf-8")


@pytest.fixture
def gh(repo, tmp_path):
    """repo の fixture が PATH の先頭に置いた偽の gh を、コメントを返す版に差し替える。PR は 7 番、コメントは 0 件で始める。"""
    path = Path(shutil.which("gh"))
    assert str(path).startswith(str(tmp_path)), path  # 本物の gh を書き換えない
    path.write_text(FAKE_GH, encoding="utf-8")
    path.chmod(0o755)
    g = Gh()
    g.pr()
    g.comments()
    return g


def comment(id_, body="", path=PATH, kind="User", reply_to=None):
    row = {"id": id_, "user": {"login": "someone", "type": kind}, "path": path, "body": body,
           "html_url": f"{URL}{id_}", "created_at": f"2026-12-12T00:00:{id_:02d}Z"}
    if reply_to:
        row["in_reply_to_id"] = reply_to
    return row


def sha_commit(repo, files, message="change"):
    commit(repo, files, message)
    return head(repo)


def remove_file(repo, path, message="remove"):
    git(repo, "rm", "-q", path)
    git(repo, "commit", "-q", "-m", message)
    return head(repo)


def fixed_then_removed(repo):
    """lock の後、core.js に直しの 2 行を足す commit S と、その 2 行を全部消す commit を積む。(d, S の sha)。評価役の記録はまだ打たない。"""
    d = locked(repo)
    sha_commit(repo, {"impl.py": "x = 1\n", PATH: "keep\n"}, "実装")
    s = sha_commit(repo, {PATH: "keep\nfix one\nfix two\n"}, "直し")
    sha_commit(repo, {PATH: "keep\n"}, "後のタスク")
    return d, s


def check(repo, d):
    """評価役の記録（high 0）を今の HEAD に打ってから check を回す。"""
    reviewed(repo, d)
    return run(repo, "check", str(d))


def passes(r):
    return r.returncode == 0 and "OK:" in out(r)


def has_pr_comment_calls():
    return any("pulls/" in line for line in gh_log())


# --- R1: 名指しした commit の足した行が HEAD で全部消えていたら check が断る ---

def test_r1_check_stops_and_names_path_url_and_short_sha_of_the_stale_thread(repo, gh):
    d, s = fixed_then_removed(repo)
    gh.comments(comment(1, "指摘"), comment(2, f"{s[:9]} で対応した", reply_to=1))
    r = check(repo, d)
    text = out(r)
    assert r.returncode == 1 and "ERROR" in text, text
    assert PATH in text and f"{URL}2" in text and s[:7] in text, text
    assert "元の指摘" in text and "スレッドに返" in text, text
    assert "OK:" not in text and not (state(d).get("green")), text


def test_r1_a_file_deleted_at_head_is_stale(repo, gh):
    d = locked(repo)
    sha_commit(repo, {"impl.py": "x = 1\n", "keep.js": "k\n"}, "実装")
    s = sha_commit(repo, {PATH: "fix\n"}, "直し")
    remove_file(repo, PATH, "ファイルごと消す")
    gh.comments(comment(1, f"{s} で対応した"))
    r = check(repo, d)
    assert r.returncode == 1 and PATH in out(r) and s[:7] in out(r) and f"{URL}1" in out(r), out(r)


def test_r1_every_stale_thread_is_listed_and_a_thread_that_holds_is_not(repo, gh):
    d = locked(repo)
    sha_commit(repo, {"impl.py": "x = 1\n", PATH: "keep\n", "other.js": "k\n", "third.js": "k\n"}, "実装")
    s1 = sha_commit(repo, {PATH: "keep\nfix one\n"}, "直し 1")
    s2 = sha_commit(repo, {"other.js": "k\nfix two\n"}, "直し 2")
    s3 = sha_commit(repo, {"third.js": "k\nfix three\n"}, "直し 3")
    sha_commit(repo, {PATH: "keep\n", "other.js": "k\n"}, "後のタスク")  # third.js の直しは残る
    gh.comments(comment(1, f"{s1} で対応した"), comment(2, f"{s2} で対応した", path="other.js"),
                comment(3, f"{s3} で対応した", path="third.js"))
    text = out(check(repo, d))
    assert f"{URL}1" in text and f"{URL}2" in text and PATH in text and "other.js" in text, text
    assert f"{URL}3" not in text and "third.js" not in text, text


def test_r1_the_last_human_comment_decides_and_bot_comments_are_skipped(repo, gh):
    d, s = fixed_then_removed(repo)
    gh.comments(comment(1, "指摘", kind="Bot"), comment(2, f"fixed in {s}", reply_to=1),
                comment(3, "自動の返信", kind="Bot", reply_to=1))
    r = check(repo, d)
    assert r.returncode == 1 and f"{URL}2" in out(r) and f"{URL}3" not in out(r), out(r)


def test_r1_a_green_recorded_before_the_stale_reply_does_not_let_merge_through(repo, gh):
    d, s = fixed_then_removed(repo)
    assert passes(check(repo, d)), "コメントが無いうちは通る"
    assert state(d)["green"]["sha"] == head(repo)
    gh.comments(comment(1, f"{s} で対応した"))
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and f"{URL}1" in out(r), out(r)
    assert not state(d).get("green")
    m = run(repo, "merge", str(d))
    assert m.returncode == 1 and "check が通った記録が無い" in out(m), out(m)
    assert not [x for x in gh_log() if x.startswith("pr merge")]


def test_r1_repeated_lines_are_counted_by_occurrence_not_by_presence(repo, gh):
    d = locked(repo)
    sha_commit(repo, {"impl.py": "x = 1\n", PATH: "}\n"}, "実装")
    s = sha_commit(repo, {PATH: "}\n}\n"}, "閉じ括弧を足す")
    sha_commit(repo, {PATH: "}\n"}, "後のタスク")  # 「}」は HEAD にあるが、足した分の数が減った
    gh.comments(comment(1, f"{s} で対応した"))
    r = check(repo, d)
    assert r.returncode == 1 and f"{URL}1" in out(r), out(r)


# --- R2: この理由では断らない ---

def test_r2_a_thread_with_bot_comments_only_does_not_stop_check(repo, gh):
    d, s = fixed_then_removed(repo)
    gh.comments(comment(1, f"{s} で対応した", kind="Bot"))
    assert passes(check(repo, d))


@pytest.mark.parametrize("body", ["対応した", "abcdef1234567 で対応した deadbeef"], ids=["no word", "hex words not in git"])
def test_r2_a_last_comment_that_names_no_local_commit_does_not_stop_check(repo, gh, body):
    d, _ = fixed_then_removed(repo)
    gh.comments(comment(1, "指摘"), comment(2, body, reply_to=1))
    assert passes(check(repo, d))


def test_r2_a_commit_that_did_not_change_the_thread_file_does_not_stop_check(repo, gh):
    d = locked(repo)
    sha_commit(repo, {"impl.py": "x = 1\n", PATH: "keep\n"}, "実装")
    other = sha_commit(repo, {"other.js": "a\nb\n"}, "別のファイル")
    sha_commit(repo, {"other.js": "x\n"}, "後のタスク")
    gh.comments(comment(1, f"{other} で対応した"))
    assert passes(check(repo, d))


def test_r2_a_commit_that_only_removed_lines_or_blank_lines_does_not_stop_check(repo, gh):
    d = locked(repo)
    sha_commit(repo, {"impl.py": "x = 1\n", PATH: "keep\nold\n"}, "実装")
    removed = sha_commit(repo, {PATH: "keep\n"}, "消すだけ")
    blank = sha_commit(repo, {PATH: "keep\n\n   \n"}, "空行だけ足す")
    sha_commit(repo, {PATH: "keep\n"}, "後のタスク")
    gh.comments(comment(1, f"{removed} で対応した"), comment(2, f"{blank} で対応した"))
    assert passes(check(repo, d))


def test_r2_one_added_line_that_stays_at_head_does_not_stop_check(repo, gh):
    d = locked(repo)
    sha_commit(repo, {"impl.py": "x = 1\n", PATH: "keep\n"}, "実装")
    s = sha_commit(repo, {PATH: "keep\nfix one\nfix two\n"}, "直し")
    sha_commit(repo, {PATH: "keep\nfix two\n"}, "後のタスク")
    gh.comments(comment(1, f"{s} で対応した"))
    assert passes(check(repo, d))


def test_r2_a_pr_that_does_not_exist_is_judged_as_before(repo, gh):
    d, s = fixed_then_removed(repo)
    gh.comments(comment(1, f"{s} で対応した"))
    gh.no_pr()
    assert passes(check(repo, d))
    assert not has_pr_comment_calls()


def test_r2_a_pr_without_inline_comments_is_judged_as_before(repo, gh):
    d, _ = fixed_then_removed(repo)
    gh.comments()
    assert passes(check(repo, d))
    assert has_pr_comment_calls()


def test_r2_a_new_human_reply_becomes_the_last_comment_and_check_judges_again(repo, gh):
    d, s = fixed_then_removed(repo)
    base = [comment(1, "指摘"), comment(2, f"{s} で対応した", reply_to=1)]
    gh.comments(*base)
    assert check(repo, d).returncode == 1
    gh.comments(*base, comment(3, "core.js の 1 行目で成り立つ", reply_to=1))
    assert passes(run(repo, "check", str(d)))
    gh.comments(*base, comment(3, "core.js の 1 行目で成り立つ", reply_to=1), comment(4, f"やはり {s} は消えた", reply_to=1))
    r = run(repo, "check", str(d))
    assert r.returncode == 1 and f"{URL}4" in out(r), out(r)


# --- R3: 読めないときは通さない ---

def test_r3_comments_that_gh_cannot_read_stop_check_and_show_the_command_to_read_again(repo, gh):
    d, s = fixed_then_removed(repo)
    gh.comments(comment(1, "指摘"), rc=1, err="HTTP 502")
    r = check(repo, d)
    assert r.returncode == 1 and "ERROR" in out(r) and COMMENTS_COMMAND in out(r), out(r)
    assert not state(d).get("green")
    gh.comments()
    assert passes(run(repo, "check", str(d)))


def test_r3_a_failed_gh_that_still_printed_a_thread_does_not_pass(repo, gh):
    d, s = fixed_then_removed(repo)
    gh.comments(comment(1, f"{s} で対応した", kind="Bot"), rc=1, err="HTTP 502")
    r = check(repo, d)
    assert r.returncode == 1 and COMMENTS_COMMAND in out(r), out(r)


@pytest.mark.parametrize("text", [
    "{broken\n",
    "[1, 2]\n",
    '"text"\n',
    json.dumps(comment(1, "指摘", kind="Bot")) + "\n{broken\n",
], ids=["broken json", "array", "string", "broken after a good line"])
def test_r3_lines_that_are_not_json_objects_stop_check_and_show_the_command_to_read_again(repo, gh, text):
    d, _ = fixed_then_removed(repo)
    gh.raw(text)
    r = check(repo, d)
    assert r.returncode == 1 and "ERROR" in out(r) and COMMENTS_COMMAND in out(r), out(r)
    assert not state(d).get("green")


def test_r3_a_named_commit_that_git_cannot_read_stops_check_and_shows_the_command_to_read_again(repo, gh):
    d, s = fixed_then_removed(repo)
    blob = git(repo, "rev-parse", f"{s}:{PATH}")  # S が足した行の入った blob を壊す（HEAD の blob は無事）
    obj = repo / ".git" / "objects" / blob[:2] / blob[2:]
    assert obj.is_file(), "loose object のはず"
    obj.chmod(0o644)
    obj.unlink()
    gh.comments(comment(1, f"{s[:9]} で対応した"))
    r = check(repo, d)
    text = out(r)
    assert r.returncode == 1 and "ERROR" in text, text
    assert s[:7] in text and re.search(r"git (show|diff|log|cat-file)", text), text
    assert not state(d).get("green") and "OK:" not in text
