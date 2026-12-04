"""LCOM4 を下げる前（着手の commit 2c4887d。autopilot_r3_before.py に写した）の main・main_only と、advisor_approval.py の
since_of・scope_sha・human_errors を、今の実装と突き合わせる。同じ入力に、戻り値と上げる例外の型と文、subcommand の呼び分けが同じになる。"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import autopilot  # noqa: E402
import autopilot_r3_before as before  # noqa: E402
import goal  # noqa: E402
from test_autopilot import existing_repo, head, repo  # noqa: E402,F401（repo は fixture）
from test_main_progress import MAIN_ONLY, advance_main, commit, git, with_origin  # noqa: E402


def outcome(fn, *args):
    try:
        return ("return", fn(*args))
    except (Exception, SystemExit) as e:
        return ("raise", type(e).__name__, str(e))


def same(now, was, *args):
    got = outcome(now, *args)
    assert got == outcome(was, *args)
    return got


# --- main の呼び分け ---

ARGVS = {
    "init": ["init", "slug"],
    "lint": ["lint", "d"],
    "done": ["done", "d"],
    "status": ["status", "d"],
    "goal": ["goal", "d"],
    "check": ["check", "d"],
    "check_pr": ["check", "d", "--stage", "pr"],
    "approve": ["approve", "d", "--by", "ok"],
    "approve_all_flags": ["approve", "d", "--by", "ok", "--queue", "--by-advisor", "--goal"],
    "block": ["block", "d", "--req", "R1", "--reason", "r", "--evidence", "e"],
    "block_no_rollback": ["block", "d", "--req", "R1", "--reason", "r", "--evidence", "e", "--no-rollback", "x"],
    "wait": ["wait", "d", "--reason", "r"],
    "resume": ["resume", "d"],
    "adopt": ["adopt", "d"],
    "fail": ["fail", "d", "--req", "R1", "--from", "qa", "--evidence", "e"],
    "review": ["review", "d", "--high", "0"],
    "rework": ["rework", "d", "--req", "R1", "--adr", "docs/adr/x.md"],
    "size": ["size", "d"],
    "size_tip": ["size", "d", "--tip", "abc"],
    "active": ["active"],
    "anomalies": ["anomalies", "a.jsonl", "b.jsonl"],
    "unknown_subcommand": ["nope"],
    "no_subcommand": [],
    "missing_argument": ["approve", "d"],
    "bad_choice": ["check", "d", "--stage", "x"],
}


def spy(monkeypatch, calls):
    """全部の cmd_ の関数と goal.cmd を、呼ばれたことと受けた引数を残す差し替えにする。"""
    for name in [n for n in vars(autopilot) if n.startswith("cmd_")]:
        monkeypatch.setattr(autopilot, name, lambda a, n=name: calls.append((n, vars(a))) or n)
    monkeypatch.setattr(goal, "cmd", lambda a: calls.append(("goal.cmd", vars(a))) or "goal.cmd")


@pytest.mark.parametrize("name", ARGVS)
def test_main_dispatches_each_subcommand_like_before(monkeypatch, name):
    now_calls, was_calls = [], []
    spy(monkeypatch, now_calls)
    got = outcome(autopilot.main, ARGVS[name])
    now_calls_seen = list(now_calls)
    spy(monkeypatch, was_calls)
    assert outcome(before.main, ARGVS[name]) == got
    # lint の `--goal`・`--queue`、block の `--outside`（どれも False が既定）と、goal の `--satisfied`・`--by`（None が既定）は意図して足した引数。前の main には無いので、比べるときは外す
    assert was_calls == [
        (n, {k: v for k, v in a.items() if not (v is False and (n == "cmd_lint" and k in ("goal", "queue") or n == "cmd_block" and k == "outside")
                                                  or v is None and n == "goal.cmd" and k in ("satisfied", "by"))})
        for n, a in now_calls_seen
    ]
    assert (len(now_calls_seen) == 1) == (got[0] == "return")


def test_main_calls_goal_cmd_for_goal_and_the_cmd_function_for_the_rest(monkeypatch):
    calls = []
    spy(monkeypatch, calls)
    assert autopilot.main(["goal", "d"]) == "goal.cmd"
    assert autopilot.main(["lint", "d"]) == "cmd_lint"
    assert [c[0] for c in calls] == ["goal.cmd", "cmd_lint"]


def test_main_looks_the_cmd_function_up_when_it_is_called(monkeypatch):
    monkeypatch.setattr(autopilot, "cmd_active", lambda a: "first")
    assert autopilot.main(["active"]) == "first"
    monkeypatch.setattr(autopilot, "cmd_active", lambda a: "second")
    assert autopilot.main(["active"]) == "second"


# --- since_of・scope_sha・human_errors ---

SINCE_STATES = {
    "discovery": {"phase": "discovery"},
    "building": {"phase": "building", "blocked": {"at": 99999}},
    "blocked_after": {"phase": "blocked", "blocked": {"at": 200.5}},
    "blocked_before": {"phase": "blocked", "blocked": {"at": 50}},
    "blocked_equal": {"phase": "blocked", "blocked": {"at": 100}},
    "blocked_no_record": {"phase": "blocked"},
    "blocked_none": {"phase": "blocked", "blocked": None},
    "blocked_string_time": {"phase": "blocked", "blocked": {"at": "300"}},
    "blocked_unreadable_time": {"phase": "blocked", "blocked": {"at": "x"}},
    "done_after": {"phase": "done", "done_at": 300},
    "done_after_float": {"phase": "done", "done_at": 300.25, "blocked": {"at": 200}},
    "done_before": {"phase": "done", "done_at": 10},
    "done_equal": {"phase": "done", "done_at": 100},
    "done_no_time": {"phase": "done"},
    "done_bool_time": {"phase": "done", "done_at": True},
    "done_string_time": {"phase": "done", "done_at": "300"},
    "done_none_time": {"phase": "done", "done_at": None},
}


@pytest.mark.parametrize("name", SINCE_STATES)
def test_since_of_matches_the_one_in_advisor_approval_before(name):
    got = same(autopilot.since_of, before.since_of, SINCE_STATES[name], 100.0)
    assert got[0] in ("return", "raise")


def test_since_of_returns_block_and_done_labels_and_exits_on_an_unreadable_done_time():
    assert autopilot.since_of({"phase": "blocked", "blocked": {"at": 200}}, 100.0)[1] == "block"
    assert autopilot.since_of({"phase": "done", "done_at": 300}, 100.0) == (300.0, "done")
    with pytest.raises(SystemExit, match="done の時刻"):
        autopilot.since_of({"phase": "done"}, 100.0)


SCOPES = {
    "plain": "- 範囲: PR まで\n",
    "with_comment": "<!-- 説明 -->\n- 範囲: PR まで\n",
    "multi_line_comment": "<!--\n説明\n-->- 範囲: PR まで\n",
    "two_comments": "<!-- a -->x<!-- b -->",
    "unclosed_comment": "<!-- a\n- 範囲: PR まで\n",
    "surrounding_space": "\n  - 範囲: PR まで  \n\n",
    "empty": "",
    "none": None,
    "only_comment": "<!-- x -->",
    "non_ascii": "- 範囲: マージ・デプロイ・QA まで\n",
}


@pytest.mark.parametrize("name", SCOPES)
def test_scope_sha_matches_the_one_in_advisor_approval_before(name):
    got = same(autopilot.scope_sha, before.scope_sha, SCOPES[name])
    assert got[0] == "return" and len(got[1]) == 64


def test_scope_sha_ignores_comments_and_surrounding_space_but_not_the_content():
    assert autopilot.scope_sha(SCOPES["with_comment"]) == autopilot.scope_sha(SCOPES["surrounding_space"]) == autopilot.scope_sha(SCOPES["plain"])
    assert autopilot.scope_sha(SCOPES["plain"]) != autopilot.scope_sha(SCOPES["non_ascii"])


HUMAN_STATES = {
    "building": {"phase": "building", "scope_sha256": "h"},
    "discovery": {"phase": "discovery"},
    "done": {"phase": "done", "scope_sha256": "h"},
    "no_phase": {},
    "blocked_no_record": {"phase": "blocked"},
    "blocked_empty_record": {"phase": "blocked", "scope_sha256": ""},
    "blocked_other_scope": {"phase": "blocked", "scope_sha256": "other"},
    "blocked_same_scope": {"phase": "blocked", "scope_sha256": "h"},
}


@pytest.mark.parametrize("name", HUMAN_STATES)
def test_human_errors_matches_the_one_in_advisor_approval_before(name):
    got = same(autopilot.human_errors, before.human_errors, HUMAN_STATES[name], "h")
    assert got[0] == "return"
    assert (got[1] == []) == (name == "blocked_same_scope")


def test_since_of_scope_sha_and_human_errors_are_no_longer_in_advisor_approval():
    import advisor_approval
    assert not [n for n in ("since_of", "scope_sha", "human_errors", "COMMENT_BLOCK") if hasattr(advisor_approval, n)]


# --- main_only ---

def spec_branch(repo):
    existing_repo(repo)
    with_origin(repo)
    git(repo, "switch", "-q", "-c", "feature")
    return head(repo)


def test_main_only_matches_before_without_an_origin(repo):
    existing_repo(repo)
    start = head(repo)
    assert same(autopilot.main_only, before.main_only, repo, start, None) == ("return", set())


def test_main_only_matches_before_when_main_moved_and_was_merged(repo):
    start = spec_branch(repo)
    commit(repo, {"mine.txt": "mine\n", "lib/m0.js": "mine\n"})
    advance_main(repo, {**MAIN_ONLY, "lib/m0.js": "theirs\n"})
    assert same(autopilot.main_only, before.main_only, repo, start, None) == ("return", set())  # まだ取り込んでいない
    git(repo, "merge", "-q", "--no-edit", "-X", "ours", "refs/remotes/origin/main")
    assert same(autopilot.main_only, before.main_only, repo, start, None)[1] == set(MAIN_ONLY) - {"lib/m0.js"}  # 両方が変えた lib/m0.js は数える
    same(autopilot.main_only, before.main_only, repo, start, git(repo, "rev-parse", "HEAD"))


def test_main_only_matches_before_for_a_start_git_cannot_resolve(repo):
    spec_branch(repo)
    assert same(autopilot.main_only, before.main_only, repo, "0" * 40, None) == ("return", set())
