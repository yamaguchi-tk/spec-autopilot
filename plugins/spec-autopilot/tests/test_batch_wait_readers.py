"""待ち・デプロイ・Stop hook の読み手が返す誤った件数・案内・失敗（#199・#44・#42・#70）を、入口から確かめる。
R1 qa.md のコメントの中の行を数えない・R2 デプロイの起動が「なし」の check の文・R3 CI が未報告の await・R4 読めない待ちの記録の Stop hook の文。"""
import json
import sys
import time

import pytest

from test_autopilot import PLUGIN, init_spec, make_done, repo, run, state, stop_hook, user_says  # noqa: F401（repo は fixture）
from test_overnight import FULL, ci_await, checks, full_spec, gh, git_head, merged_pr, night, scoped, deployed  # noqa: F401（gh は fixture）

sys.path.insert(0, str(PLUGIN / "hooks"))  # stop.judge を直に呼ぶ

NO_DEPLOY = "なし（マージした commit で QA）"
NO_DEPLOY_ROWS = {"QA の環境": "マージした commit の checkout", "QA の書き込み先": "なし",
                  "デプロイの起動": NO_DEPLOY, "デプロイの確かめ": ""}
NO_CHECKS = {"err": "no checks reported on the 'feature' branch\n", "code": 1}  # Issue 42 で観測した gh pr checks の出力
CUT_ROW = '{"kind": "deploy", "sha": "m1", "res\n'


def merged(repo, gh, d, sha="m1"):
    make_done(repo, d)
    gh.answers("pr view", [merged_pr(git_head(repo), sha)])
    r = night(repo, "merged", str(d), "--pr", "7")
    assert r.returncode == 0, r.stdout + r.stderr


def set_state(d, **kv):
    s = state(d)
    s.update(kv)
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")


# --- R1: qa.md のコメントの中の行を数えない ---

def qa_with(d, table_row, comment_row):
    (d / "qa.md").write_text(
        "# QA の結果\n\n| 要件 | 結果 | 証拠 |\n|---|---|---|\n| R1 | pass | core.test.js::clears a full line |\n"
        + (table_row + "\n" if table_row else "") + "\n<!--\n前の巡の結果（消さずに残した）:\n" + comment_row + "\n-->\n",
        encoding="utf-8")


@pytest.mark.parametrize("table_row,comment_row,want", [
    ("| R2 | fail | x |", "| R2 | pass | y |", ["R2"]),  # 表の fail を、後ろのコメントの pass で消さない
    ("| R2 | pass | x |", "| R2 | fail | y |", []),  # コメントの中の fail を数えない
    (None, "| R2 | fail | y |", []),  # コメントの中だけに fail がある
])
def test_stage_failures_reads_only_the_rows_outside_a_multiline_comment(repo, gh, table_row, comment_row, want):
    import deploy
    d = full_spec(repo)
    merged(repo, gh, d)
    qa_with(d, table_row, comment_row)
    set_state(d, reworks={"R2": ["a", "b"]})
    assert deploy.stage_failures(d, state(d)) == want


def check_late_lines(repo, d):
    out = run(repo, "check", str(d))
    return [ln for ln in (out.stdout + out.stderr).splitlines() if "作り直しを" in ln and "R2" in ln]


def test_check_names_the_post_deploy_requirement_whose_table_fail_is_followed_by_a_comment_pass(repo, gh):
    d = full_spec(repo)
    merged(repo, gh, d)
    qa_with(d, "| R2 | fail | x |", "| R2 | pass | y |")
    set_state(d, reworks={"R2": ["a", "b"]})
    assert check_late_lines(repo, d), run(repo, "check", str(d)).stdout


def test_check_does_not_name_the_requirement_whose_fail_is_only_inside_a_comment(repo, gh):
    d = full_spec(repo)
    merged(repo, gh, d)
    qa_with(d, None, "| R2 | fail | y |")
    set_state(d, reworks={"R2": ["a", "b"]})
    assert not check_late_lines(repo, d), check_late_lines(repo, d)


# --- R2: デプロイの起動が「なし」の check は、デプロイを待てと言わない ---

def r2_errors(r):
    return [ln for ln in r.stdout.splitlines() if "R2" in ln]


def no_deploy_spec(repo, start):
    d = init_spec(repo)
    rows = NO_DEPLOY_ROWS if start == NO_DEPLOY else {}
    (d / "spec.md").write_text(deployed(scoped(FULL, **rows)), encoding="utf-8")
    user_says(repo)
    assert run(repo, "approve", str(d), "--by", "OK").returncode == 0
    make_done(repo, d)
    return d


@pytest.mark.parametrize("start,say,not_say", [
    (NO_DEPLOY, "マージの記録が無い", "デプロイを確かめた記録"),
    ("マージで自動", "デプロイを確かめた記録が無い", "マージの記録が無い"),
])
def test_check_without_a_merge_record_names_the_merge_only_when_there_is_no_deploy(repo, start, say, not_say):
    d = no_deploy_spec(repo, start)
    lines = r2_errors(run(repo, "check", str(d)))
    assert lines and say in lines[0] and not_say not in lines[0] and "デプロイを待" not in lines[0], lines


@pytest.mark.parametrize("start,say,not_say", [
    (NO_DEPLOY, "マージの前のもの", "デプロイの前"),
    ("マージで自動", "デプロイの前のもの", "マージの前のもの"),
])
def test_check_with_evidence_older_than_the_origin_names_the_merge_only_when_there_is_no_deploy(repo, gh, start, say, not_say):
    d = no_deploy_spec(repo, start)
    (d / "evidence" / "R2.txt").write_text("- commit: m1\n- 結果: Confirmed\n$ run\nold output\n", encoding="utf-8")
    time.sleep(0.02)
    gh.answers("pr view", [merged_pr(git_head(repo))])
    assert night(repo, "merged", str(d), "--pr", "7").returncode == 0
    if start != NO_DEPLOY:
        gh.answers("run list", [{"out": [{"databaseId": 5, "workflowName": "deploy", "status": "completed", "conclusion": "success"}]}])
        assert night(repo, "await", str(d), "--kind", "deploy", "--interval", "0").returncode == 0
    lines = r2_errors(run(repo, "check", str(d)))
    assert lines and say in lines[0] and not_say not in lines[0], lines
    assert "デプロイを待" not in lines[0]


# --- R3: PR を作った直後の CI の未報告は失敗にしない ---

def checks_await(repo, gh, d, answers, *extra):
    gh.answers("pr view", [{"out": {"headRefOid": "h7"}}])
    gh.answers("pr checks", answers)
    return ci_await(repo, d, *extra)


def test_await_ci_waits_through_no_checks_reported_and_exits_zero_when_checks_pass(repo, gh):
    d = full_spec(repo)
    r = checks_await(repo, gh, d, [NO_CHECKS, NO_CHECKS, checks("pending"), checks("pass")])
    assert r.returncode == 0, r.stdout + r.stderr
    last = [json.loads(x) for x in (d / "awaits.jsonl").read_text(encoding="utf-8").splitlines()][-1]
    assert last["result"] == "success"


def test_await_ci_times_out_with_exit_two_when_nothing_is_ever_reported(repo, gh):
    d = full_spec(repo)
    r = checks_await(repo, gh, d, [NO_CHECKS], "--timeout-min", "0.001")
    assert r.returncode == 2, r.stdout + r.stderr
    assert "await ci: timeout" in r.stdout


def test_await_ci_still_fails_with_exit_one_for_another_gh_error_and_for_a_failed_check(repo, gh):
    d = full_spec(repo)
    other = {"err": "HTTP 502: Bad Gateway\n", "code": 1}
    assert checks_await(repo, gh, d, [other]).returncode == 1
    gh.answers("pr checks", [checks("fail")])
    gh.answers("run view", [{"out": {"attempt": 2}}, {"out": "AssertionError: boom"}])
    assert ci_await(repo, d).returncode == 1


# --- R4: 読めない待ちの記録の Stop hook・見回り役の文 ---

def bad_awaits(d, line):
    """line 行目が切れた記録の awaits.jsonl（その前の行は読める記録）。"""
    ok = json.dumps({"kind": "ci", "pr": 7, "sha": "h", "result": "success", "started_at": 1.0, "at": time.time()}) + "\n"
    (d / "awaits.jsonl").write_text(ok * (line - 1) + CUT_ROW, encoding="utf-8")


def hook_reason(repo):
    return json.loads(stop_hook(repo).stdout)["reason"]


def watch_reason(repo):
    import autopilot
    import watch
    [why] = watch.reasons(autopilot, "s1")
    return why


def block_only_spec(repo):
    return full_spec(repo, "マージまで")


def full_before_merge(repo, gh):
    return full_spec(repo)


def full_after_merge(repo, gh):
    d = full_spec(repo)
    merged(repo, gh, d)
    return d


@pytest.mark.parametrize("make,line,rollback", [
    (lambda repo, gh: block_only_spec(repo), 1, False),
    (lambda repo, gh: full_before_merge(repo, gh), 3, True),
    (lambda repo, gh: full_after_merge(repo, gh), 2, True),
], ids=["scope-merge", "full-before-merge", "full-after-merge"])
@pytest.mark.parametrize("reader", [hook_reason, watch_reason], ids=["stop-hook", "watch"])
def test_an_unreadable_await_row_is_handed_to_the_human_without_the_path_or_a_fix_and_continue(repo, gh, make, line, rollback, reader):
    d = make(repo, gh)
    bad_awaits(d, line)
    text = reader(repo)
    assert d.name in text and f"awaits.jsonl:{line}" in text, text
    assert str(repo) not in text and str(d.resolve()) not in text and str(d) not in text, text
    assert "行を消さず" in text and "autopilot.py block" in text, text
    assert "直して続ける" not in text, text
    if rollback:
        assert "--no-rollback" in text and "戻せない理由" in text, text


def test_an_unreadable_await_row_after_the_merge_tells_to_roll_back_first(repo, gh):
    d = full_after_merge(repo, gh)
    bad_awaits(d, 2)
    assert "ロールバック" in hook_reason(repo) and "ロールバック" in watch_reason(repo)


def test_other_unreadable_things_keep_the_fix_and_continue_sentence(repo):
    d = full_spec(repo, "マージまで")
    set_state(d, merged_at="not a time")
    text = hook_reason(repo)
    assert "直して続ける" in text and "ValueError" in text, text


def test_a_failure_while_building_the_await_sentence_still_stops(repo, gh, monkeypatch):
    import autopilot
    import deploy
    import stop
    d = full_after_merge(repo, gh)
    bad_awaits(d, 1)

    def boom(*_a, **_k):
        raise RuntimeError("boom")
    monkeypatch.setattr(deploy, "production_errors", boom)
    why, _ = stop.judge(autopilot, d, record=False)
    assert why and d.name in why


def test_a_failure_inside_production_errors_names_its_type_in_the_stop_text_for_a_merge_only_spec(repo, monkeypatch):
    import autopilot
    import deploy
    import stop
    d = full_spec(repo, "マージまで")
    bad_awaits(d, 1)

    def boom(*_a, **_k):
        raise RuntimeError("boom")
    monkeypatch.setattr(deploy, "production_errors", boom)
    why, _ = stop.judge(autopilot, d, record=False)
    assert "本番を調べられない（RuntimeError）" in why, why
    assert "行を消さず" in why and "autopilot.py block" in why, why
