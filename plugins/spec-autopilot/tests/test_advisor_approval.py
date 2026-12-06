"""夜の間の承認し直し（approve --by-advisor）を、入口（autopilot.py の CLI）から通して確かめる。
承認を記録した spec（人の承認の無い軽量フローの spec を含む）の、block の後の承認し直しだけを、fable-advisor と advice-checker の起動の記録で通す。"""
import datetime
import json
import os
import re
import sys
import time
from pathlib import Path

import pytest

from test_autopilot import GOOD_SPEC, PLUGIN, approved, init_spec, repo, run, state, user_says  # noqa: F401

sys.path.insert(0, str(PLUGIN / "scripts"))
import advisor_approval  # noqa: E402

OK_ADVISOR = "推奨: 案 A\n理由: 前提の取り違えを直すだけ\n承認: 可\n"
OK_CHECKER = "判定: 反証なし（確かめられない 0 / 3）\n主張ごとの結果:\n- 主張: 成り立つ — spec.md:3\n"
PREFIX = "相談役（fable-advisor・advice-checker 反証なし）: "


def stamp(ago=0.0):
    t = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(seconds=ago)
    return t.isoformat(timespec="milliseconds").replace("+00:00", "Z")


def asking(d):
    """相談役・検証役の起動の prompt。行の先頭が `spec のディレクトリ:` の行で、どの spec についての相談かを書く（references/advisor-rule.md・references/stages/return.md の渡し方）。"""
    return f"次の spec を承認してよいか相談する。\nspec のディレクトリ: {d}\n"


def subagent_ran(name, reply, form="text", session="s1", ago=0.0, agent_type=None, tool_output="ok", prompt="相談", asked=None):
    """host が subagent の記録（meta.json と transcript）を書く。最後の assistant の行に reply が入る（text か SubagentHandback）。
    prompt が最初の user の行の本文。asked（spec のディレクトリ）を渡すと、prompt は `spec のディレクトリ: <asked>` の行を持つ。"""
    prompt = asking(asked) if asked is not None else prompt
    sub = Path(os.environ["CLAUDE_CONFIG_DIR"]) / "projects" / "p" / session / "subagents"
    sub.mkdir(parents=True, exist_ok=True)
    agent = f"agent-a{time.time_ns():x}"
    (sub / f"{agent}.meta.json").write_text(json.dumps({"agentType": agent_type or f"spec-autopilot:{name}"}), encoding="utf-8")
    block = ({"type": "text", "text": reply} if form == "text"
             else {"type": "tool_use", "id": "toolu_1", "name": "SubagentHandback", "input": {"message": reply}})
    rows = [{"type": "user", "timestamp": stamp(ago), "message": {"role": "user", "content": prompt}},
            {"type": "assistant", "timestamp": stamp(ago), "message": {"model": "claude-fable-5-2", "content": [{"type": "thinking", "thinking": "..."}]}},
            {"type": "assistant", "timestamp": stamp(ago), "message": {"model": "claude-fable-5-2", "content": [block]}},
            {"type": "user", "timestamp": stamp(ago), "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "toolu_1", "content": tool_output}]}}]
    (sub / f"{agent}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    time.sleep(0.02)


def both_ran(advisor=OK_ADVISOR, checker=OK_CHECKER, form="text", tool_output="ok", asked=None):
    subagent_ran("fable-advisor", advisor, form, tool_output=tool_output, asked=asked)
    subagent_ran("advice-checker", checker, form, tool_output=tool_output, asked=asked)


def blocked_spec(repo, between=None):
    """承認を記録した spec が block し、spec.md を直した後（承認し直しが要る）。between(d) は block の後・spec.md を直す前に呼ぶ。"""
    d = approved(repo)
    assert run(repo, "block", str(d), "--req", "R1", "--reason", "前提の取り違え", "--evidence", "x").returncode == 0
    time.sleep(0.02)
    if between:
        between(d)
    (d / "spec.md").write_text((d / "spec.md").read_text(encoding="utf-8").replace("休憩中に遊べる", "休憩中に手軽に遊べる"), encoding="utf-8")
    time.sleep(0.02)
    return d


def touch_spec(d):
    """spec.md を直す（承認の起点が後ろへずれる）。"""
    (d / "spec.md").write_text((d / "spec.md").read_text(encoding="utf-8") + "\n", encoding="utf-8")
    time.sleep(0.02)


def by_advisor(repo, d, *extra):
    return run(repo, "approve", str(d), "--by", "前提を直した", "--by-advisor", *extra)


def out(r):
    return r.stdout + r.stderr


@pytest.mark.parametrize("form", ["text", "handback"])
def test_approve_by_advisor_returns_a_blocked_spec_to_building(repo, form):
    d = blocked_spec(repo)
    both_ran(form=form, asked=d)
    r = by_advisor(repo, d)
    assert r.returncode == 0, out(r)
    s = state(d)
    assert s["phase"] == "building"
    assert s["approved_by"] == PREFIX + "前提を直した"
    assert s["history"][-1]["phase"] == "blocked"


def test_approve_by_advisor_counts_a_fable_checker_record_as_the_second_stage(repo):
    d = blocked_spec(repo)
    subagent_ran("fable-advisor", OK_ADVISOR, asked=d)
    subagent_ran("advice-checker-fable", OK_CHECKER, asked=d)
    r = by_advisor(repo, d)
    assert r.returncode == 0, out(r)
    assert state(d)["phase"] == "building"


def test_approve_by_advisor_does_not_count_a_no_from_a_launch_without_the_spec_line(repo):
    """main が `spec のディレクトリ:` の行を書き忘れた起動の否は、どの spec の否にも数えない（その起動は可にも数えない）。"""
    d = blocked_spec(repo)
    subagent_ran("fable-advisor", "承認: 否\n")
    both_ran(asked=d)
    assert by_advisor(repo, d).returncode == 0


@pytest.mark.parametrize("when", ["before_fix", "after_fix"])
@pytest.mark.parametrize("who", ["advisor_no", "checker_refuted"])
def test_approve_by_advisor_refuses_a_re_ask_after_a_no_about_the_same_spec(repo, who, when):
    """block の後に、この spec について相談役が否・検証役が反証ありを返していたら、spec を直して聞き直して可が出ても断る。"""
    def no(d):
        if who == "advisor_no":
            subagent_ran("fable-advisor", "承認: 否\n", asked=d)
        else:
            subagent_ran("fable-advisor", OK_ADVISOR, asked=d)
            subagent_ran("advice-checker", "判定: 反証あり（確かめられない 0 / 3）\n", asked=d)
    d = blocked_spec(repo, between=no if when == "before_fix" else None)
    if when == "after_fix":
        no(d)
    both_ran(asked=d)
    r = by_advisor(repo, d)
    assert r.returncode == 1 and r.stdout.startswith("ERROR") and "lineup.py next" in r.stdout, out(r)
    assert state(d)["phase"] == "blocked"


def test_approve_by_advisor_ignores_a_no_that_another_spec_got(repo):
    d = blocked_spec(repo)
    subagent_ran("fable-advisor", "承認: 否\n", asked=d.parent / "2026-01-01-other")
    both_ran(asked=d)
    assert by_advisor(repo, d).returncode == 0


def test_approve_by_advisor_ignores_a_no_that_was_before_the_block(repo):
    d = approved(repo)
    subagent_ran("fable-advisor", "承認: 否\n", asked=d)
    time.sleep(0.02)
    assert run(repo, "block", str(d), "--req", "R1", "--reason", "x", "--evidence", "y").returncode == 0
    time.sleep(0.02)
    (d / "spec.md").write_text((d / "spec.md").read_text(encoding="utf-8").replace("休憩中に遊べる", "休憩中に手軽に遊べる"), encoding="utf-8")
    time.sleep(0.02)
    both_ran(asked=d)
    assert by_advisor(repo, d).returncode == 0


def test_human_approval_is_accepted_even_after_a_no_about_the_same_spec(repo):
    d = blocked_spec(repo, between=lambda d: subagent_ran("fable-advisor", "承認: 否\n", asked=d))
    user_says(repo)
    r = run(repo, "approve", str(d), "--by", "人が見て直した")
    assert r.returncode == 0, out(r)
    assert state(d)["phase"] == "building"


@pytest.mark.parametrize("name, prompt, ok", [
    ("行が無い", "相談\n", False),
    ("行が 2 本", "spec のディレクトリ: {d}\nspec のディレクトリ: {d}\n", False),
    ("別の spec の行", "spec のディレクトリ: {d}-other\n", False),
    ("行の先頭でない", "参考: spec のディレクトリ: {d}\n", False),
    ("値の前後の空白と末尾の /", "spec のディレクトリ:   {d}/  \n", True),
    ("相対の path", "spec のディレクトリ: docs/specs/{name}\n", True),
])
def test_approve_by_advisor_needs_the_last_yes_launches_to_name_the_spec_directory(repo, name, prompt, ok):
    d = blocked_spec(repo)
    text = prompt.format(d=d, name=d.name)
    subagent_ran("fable-advisor", OK_ADVISOR, prompt=text)
    subagent_ran("advice-checker", OK_CHECKER, prompt=text)
    r = by_advisor(repo, d)
    assert (r.returncode == 0) == ok, out(r)
    assert state(d)["phase"] == ("building" if ok else "blocked")


def test_approve_by_advisor_refuses_when_the_later_advisor_reply_is_no(repo):
    d = blocked_spec(repo)
    both_ran(asked=d)
    subagent_ran("fable-advisor", "承認: 否\n", asked=d)
    subagent_ran("advice-checker", OK_CHECKER, asked=d)
    r = by_advisor(repo, d)
    assert r.returncode == 1 and "承認: 可" in out(r) and state(d)["phase"] == "blocked"


@pytest.mark.parametrize("missing, advisor, checker, word", [
    ("fable-advisor が起動していない", None, OK_CHECKER, "fable-advisor"),
    ("advice-checker が起動していない", OK_ADVISOR, None, "advice-checker"),
    ("承認: 否", "承認: 否\n", OK_CHECKER, "承認: 可"),
    ("承認の行が無い", "推奨: 案 A\n", OK_CHECKER, "承認: 可"),
    ("反証あり", OK_ADVISOR, "判定: 反証あり（確かめられない 0 / 3）\n", "反証あり"),
    ("確かめられない 1", OK_ADVISOR, "判定: 反証なし（確かめられない 1 / 3）\n", "確かめられない"),
    ("判定の行が無い", OK_ADVISOR, "問題は見つからなかった\n", "判定"),
])
def test_approve_by_advisor_refuses_when_a_condition_is_missing(repo, missing, advisor, checker, word):
    d = blocked_spec(repo)
    if advisor is not None:
        subagent_ran("fable-advisor", advisor, asked=d)
    if checker is not None:
        subagent_ran("advice-checker", checker, asked=d)
    r = by_advisor(repo, d)
    assert r.returncode == 1 and r.stdout.startswith("ERROR") and word in r.stdout, out(r)
    assert state(d)["phase"] == "blocked"


@pytest.mark.parametrize("name, advisor, checker, word", [
    ("否の後に別の問の可", "承認: 否\n理由: x\n承認: 可\n", OK_CHECKER, "承認:"),
    ("可の後に否", "承認: 可\n承認: 否\n", OK_CHECKER, "承認:"),
    ("可が 2 本", "承認: 可\n承認: 可\n", OK_CHECKER, "承認:"),
    ("否に理由を続けた行と可", "承認: 否（理由）\n承認: 可\n", OK_CHECKER, "承認:"),
    ("可に理由を続けた 1 本", "承認: 可（理由）\n", OK_CHECKER, "承認: 可"),
    ("反証ありの後に別の問の反証なし", OK_ADVISOR, "判定: 反証あり（確かめられない 0 / 3）\n判定: 反証なし（確かめられない 0 / 2）\n", "判定:"),
    ("反証なしの後に反証あり", OK_ADVISOR, "判定: 反証なし（確かめられない 0 / 3）\n判定: 反証あり（確かめられない 0 / 2）\n", "判定:"),
    ("反証なしが 2 本", OK_ADVISOR, OK_CHECKER + OK_CHECKER, "判定:"),
    ("形の外れた判定と反証なし", OK_ADVISOR, "判定: 保留\n判定: 反証なし（確かめられない 0 / 2）\n", "判定:"),
])
def test_approve_by_advisor_needs_exactly_one_approval_line_and_one_verdict_line(repo, name, advisor, checker, word):
    d = blocked_spec(repo)
    subagent_ran("fable-advisor", advisor, asked=d)
    subagent_ran("advice-checker", checker, asked=d)
    r = by_advisor(repo, d)
    assert r.returncode == 1 and r.stdout.startswith("ERROR") and word in r.stdout, out(r)
    assert state(d)["phase"] == "blocked"


@pytest.mark.parametrize("late_name, late_reply", [("fable-advisor", "承認: 否\n"), ("advice-checker", OK_CHECKER)])
def test_approve_by_advisor_refuses_when_a_later_record_has_an_unreadable_meta_json(repo, late_name, late_reply):
    d = blocked_spec(repo)
    both_ran(asked=d)
    sub = Path(os.environ["CLAUDE_CONFIG_DIR"]) / "projects" / "p" / "s1" / "subagents"
    for bad in ("{", "[]", '{"agentType": 3}', ""):
        (sub / "agent-zzmeta.meta.json").write_text(bad, encoding="utf-8")
        (sub / "agent-zzmeta.jsonl").write_text(json.dumps({"type": "assistant", "timestamp": stamp(), "message": {"content": [{"type": "text", "text": late_reply}]}}) + "\n", encoding="utf-8")
        r = by_advisor(repo, d)
        assert r.returncode == 1 and "読めない" in r.stdout and state(d)["phase"] == "blocked", (bad, out(r))


def test_approve_by_advisor_ignores_an_unreadable_meta_json_written_before_the_last_change(repo):
    d = approved(repo)
    sub = Path(os.environ["CLAUDE_CONFIG_DIR"]) / "projects" / "p" / "s1" / "subagents"
    sub.mkdir(parents=True)
    (sub / "agent-zzold.meta.json").write_text("{", encoding="utf-8")
    time.sleep(0.05)
    assert run(repo, "block", str(d), "--req", "R1", "--reason", "x", "--evidence", "y").returncode == 0
    time.sleep(0.02)
    (d / "spec.md").write_text((d / "spec.md").read_text(encoding="utf-8").replace("休憩中に遊べる", "休憩中に手軽に遊べる"), encoding="utf-8")
    time.sleep(0.02)
    both_ran(asked=d)
    assert by_advisor(repo, d).returncode == 0


def test_approve_by_advisor_refuses_a_checker_launched_before_the_advisor(repo):
    d = blocked_spec(repo)
    subagent_ran("advice-checker", OK_CHECKER, asked=d)
    subagent_ran("fable-advisor", OK_ADVISOR, asked=d)
    r = by_advisor(repo, d)
    assert r.returncode == 1 and "advice-checker" in r.stdout and "より前" in r.stdout
    assert state(d)["phase"] == "blocked"


def test_approve_by_advisor_ignores_records_older_than_the_last_change_of_spec_md(repo):
    d = approved(repo)
    both_ran(asked=d)  # spec.md の最後の変更より前
    assert run(repo, "block", str(d), "--req", "R1", "--reason", "x", "--evidence", "y").returncode == 0
    time.sleep(0.02)
    (d / "spec.md").write_text((d / "spec.md").read_text(encoding="utf-8").replace("休憩中に遊べる", "休憩中に手軽に遊べる"), encoding="utf-8")
    time.sleep(0.02)
    r = by_advisor(repo, d)
    assert r.returncode == 1 and "fable-advisor" in r.stdout and state(d)["phase"] == "blocked"


def test_approve_by_advisor_ignores_records_older_than_the_block(repo):
    d = approved(repo)
    (d / "spec.md").write_text((d / "spec.md").read_text(encoding="utf-8").replace("休憩中に遊べる", "休憩中に手軽に遊べる"), encoding="utf-8")
    time.sleep(0.02)
    both_ran(asked=d)
    time.sleep(0.02)
    assert run(repo, "block", str(d), "--req", "R1", "--reason", "x", "--evidence", "y").returncode == 0
    r = by_advisor(repo, d)
    assert r.returncode == 1 and "fable-advisor" in r.stdout and state(d)["phase"] == "blocked"


def test_approve_by_advisor_ignores_records_of_another_session_and_another_agent(repo):
    d = blocked_spec(repo)
    subagent_ran("fable-advisor", OK_ADVISOR, session="other", asked=d)
    subagent_ran("advice-checker", OK_CHECKER, session="other", asked=d)
    subagent_ran("fable-advisor", OK_ADVISOR, agent_type="plain:not-fable-advisor", asked=d)
    subagent_ran("advice-checker", OK_CHECKER, agent_type="plain:advice-checker-2", asked=d)
    r = by_advisor(repo, d)
    assert r.returncode == 1 and state(d)["phase"] == "blocked"


def test_approve_by_advisor_refuses_an_unreadable_record(repo):
    d = blocked_spec(repo)
    both_ran(asked=d)
    sub = Path(os.environ["CLAUDE_CONFIG_DIR"]) / "projects" / "p" / "s1" / "subagents"
    (sub / "agent-zzbad.meta.json").write_text(json.dumps({"agentType": "spec-autopilot:fable-advisor"}), encoding="utf-8")
    (sub / "agent-zzbad.jsonl").write_text('{"type":"user","timestamp":"2099-01-01T00:00:00Z"}\n{"type":"assis', encoding="utf-8")
    r = by_advisor(repo, d)
    assert r.returncode == 1 and "読めない" in r.stdout and state(d)["phase"] == "blocked"


# U+2028・U+2029・U+0085 は生の文字で書かず、エスケープで書く（生で書くと、このファイルを読んだ実装役の transcript が切れる）
LINE_SEPARATORS = ["\u2028", "\u2029", "\x85"]


@pytest.mark.parametrize("sep", LINE_SEPARATORS, ids=["U+2028", "U+2029", "U+0085"])
def test_approve_by_advisor_reads_a_record_whose_tool_result_holds_a_line_separator(repo, sep):
    """読んだファイルの中身（user の tool_result の行）に生の改行に似た文字があっても、1 行として読み、返答の行で判定する。"""
    d = blocked_spec(repo)
    both_ran(tool_output=f"読んだ行 a{sep}b 終わり", asked=d)
    sub = Path(os.environ["CLAUDE_CONFIG_DIR"]) / "projects" / "p" / "s1" / "subagents"
    assert any(sep in f.read_text(encoding="utf-8") for f in sub.glob("*.jsonl"))  # 生の文字がファイルに残っている
    r = by_advisor(repo, d)
    assert r.returncode == 0, out(r)
    assert state(d)["phase"] == "building"


def test_approve_by_advisor_still_refuses_a_cut_line_in_a_record_with_a_line_separator(repo):
    """生の U+2028 を持つ行と、途中で切れた行が混ざる記録は、読めない記録として止める。"""
    d = blocked_spec(repo)
    both_ran(tool_output="a\u2028b", asked=d)
    sub = Path(os.environ["CLAUDE_CONFIG_DIR"]) / "projects" / "p" / "s1" / "subagents"
    (sub / "agent-zzbad.meta.json").write_text(json.dumps({"agentType": "spec-autopilot:advice-checker"}), encoding="utf-8")
    good = json.dumps({"type": "user", "timestamp": "2099-01-01T00:00:00Z", "message": {"content": "a\u2028b"}}, ensure_ascii=False)
    (sub / "agent-zzbad.jsonl").write_text(good + '\n{"type":"assis', encoding="utf-8")
    r = by_advisor(repo, d)
    assert r.returncode == 1 and "読めない" in r.stdout and state(d)["phase"] == "blocked"


def test_approve_by_advisor_without_a_session_id_is_refused(repo):
    d = blocked_spec(repo)
    both_ran(asked=d)
    r = run(repo, "approve", str(d), "--by", "x", "--by-advisor", session=None)
    assert r.returncode == 1 and state(d)["phase"] == "blocked"


# --- 人の返事が要る形 ---

def test_approve_by_advisor_approves_a_discovery_spec_with_the_two_stage_record(repo):
    """R1: 壁打ち中の spec は、人の発言なしに、相談役 2 段の記録で承認される。approved_by は相談役の印で始まる。"""
    d = init_spec(repo)
    time.sleep(0.02)  # 記録の時刻はミリ秒に切り捨てるので、spec.md の mtime より前にならないよう離す
    both_ran(asked=d)
    r = by_advisor(repo, d)
    assert r.returncode == 0, out(r)
    s = state(d)
    assert s["phase"] == "building"
    assert s["approved_by"] == PREFIX + "前提を直した"


def test_approve_by_advisor_refuses_a_discovery_spec_without_the_record(repo):
    d = init_spec(repo)
    r = by_advisor(repo, d)
    assert r.returncode == 1 and "fable-advisor" in out(r) and state(d)["phase"] == "discovery"


def test_approve_by_advisor_refuses_a_discovery_spec_when_the_checker_refutes(repo):
    d = init_spec(repo)
    time.sleep(0.02)
    both_ran(checker="判定: 反証あり（確かめられない 0 / 3）\n", asked=d)
    r = by_advisor(repo, d)
    assert r.returncode == 1 and "反証あり" in out(r) and state(d)["phase"] == "discovery"


HUMAN_ROWS = {
    "qa_target": ("- QA の書き込み先:", "- QA の書き込み先: 検証用のバケット"),
    "unconfirmed": ("- 前提: なし（新しく作るので、頼る既存の振る舞いが無い）", "- 前提: 保存先の形式は旧版と同じ\n  - 未確認: legacy.json の形式を読めていない"),
    "iac": ("- playbook: feature", "- playbook: feature、iac"),
    "deploy_command": ("- デプロイの起動:", "- デプロイの起動: コマンド: ./deploy.sh"),
}


@pytest.mark.parametrize("name", HUMAN_ROWS)
def test_approve_by_advisor_leaves_a_discovery_spec_with_a_human_only_row_to_the_human(repo, name):
    """R2: QA の書き込み先・未確認の前提・iac・許可の形の外のデプロイの起動は、相談役 2 段が通しても人の返事が要る。人の発言の承認は通る。"""
    d = init_spec(repo)
    old, new = HUMAN_ROWS[name]
    spec = d / "spec.md"
    spec.write_text(spec.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
    time.sleep(0.02)
    both_ran(asked=d)
    r = by_advisor(repo, d)
    assert r.returncode == 1 and "人の返事" in out(r) and state(d)["phase"] == "discovery"
    user_says(repo)
    r = run(repo, "approve", str(d), "--by", "OK")
    assert r.returncode == 0, out(r)
    assert state(d)["approved_by"] == "OK"


def test_approve_by_advisor_refuses_a_queued_spec(repo):
    d = init_spec(repo)
    user_says(repo)
    assert run(repo, "approve", str(d), "--by", "OK", "--queue").returncode == 0
    both_ran(asked=d)
    r = by_advisor(repo, d, "--queue")
    assert r.returncode == 1 and "人の返事" in out(r) and state(d)["phase"] == "queued"


def test_approve_by_advisor_refuses_a_changed_scope_section(repo):
    d = blocked_spec(repo)
    text = (d / "spec.md").read_text(encoding="utf-8").replace("- 範囲: PR まで", "- 範囲: マージまで")
    (d / "spec.md").write_text(text, encoding="utf-8")
    time.sleep(0.02)
    both_ran(asked=d)
    r = by_advisor(repo, d)
    assert r.returncode == 1 and "自走の範囲" in out(r) and "人の返事" in out(r) and state(d)["phase"] == "blocked"


def test_approve_by_advisor_accepts_a_scope_section_that_only_gained_a_comment(repo):
    d = blocked_spec(repo)
    text = (d / "spec.md").read_text(encoding="utf-8").replace("- 範囲: PR まで", "<!-- 注 -->\n- 範囲: PR まで")
    (d / "spec.md").write_text(text, encoding="utf-8")
    time.sleep(0.02)
    both_ran(asked=d)
    assert by_advisor(repo, d).returncode == 0


def test_approve_by_advisor_refuses_a_spec_approved_before_the_scope_was_recorded(repo):
    d = blocked_spec(repo)
    s = state(d)
    del s["scope_sha256"]
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")
    both_ran(asked=d)
    r = by_advisor(repo, d)
    assert r.returncode == 1 and "人の返事" in out(r) and state(d)["phase"] == "blocked"


def test_approve_by_advisor_refuses_a_done_spec(repo):
    d = approved(repo)
    s = state(d)
    s.update(phase="done", done_at=time.time())
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")
    both_ran(asked=d)
    r = by_advisor(repo, d)
    assert r.returncode == 1 and "人の返事" in out(r) and state(d)["phase"] == "done"


# --- 自走の範囲の節の記録 ---

def test_human_approval_records_the_scope_section_hash(repo):
    d = approved(repo)
    import autopilot
    assert state(d)["scope_sha256"] == autopilot.scope_sha(autopilot.section((d / "spec.md").read_text(encoding="utf-8"), "自走の範囲"))


def test_human_reapproval_after_a_scope_change_records_the_new_hash(repo):
    d = blocked_spec(repo)
    before = state(d)["scope_sha256"]
    (d / "spec.md").write_text((d / "spec.md").read_text(encoding="utf-8").replace("- 範囲: PR まで", "- 範囲: マージまで"), encoding="utf-8")
    time.sleep(0.02)
    user_says(repo)
    assert run(repo, "approve", str(d), "--by", "範囲を広げる").returncode == 0
    assert state(d)["scope_sha256"] != before


def test_queue_approval_records_the_scope_hash_and_survives_a_lineup_block(repo):
    d = init_spec(repo)
    user_says(repo)
    assert run(repo, "approve", str(d), "--by", "OK", "--queue").returncode == 0
    s = state(d)
    assert s["scope_sha256"]
    s.update(phase="blocked", approved_at=None, blocked={"req": "着手", "reason": "x", "evidence": "y", "at": time.time()})
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")
    time.sleep(0.02)
    (d / "spec.md").write_text((d / "spec.md").read_text(encoding="utf-8") + "\n", encoding="utf-8")
    time.sleep(0.02)
    both_ran(asked=d)
    assert by_advisor(repo, d).returncode == 0
    assert state(d)["phase"] == "building"


def test_approve_without_by_advisor_still_needs_a_human_utterance_after_block(repo):
    d = blocked_spec(repo)
    both_ran(asked=d)
    r = run(repo, "approve", str(d), "--by", "自分で")
    assert r.returncode != 0 and state(d)["phase"] == "blocked"


# --- 返答を読む関数 ---

def test_launches_read_the_last_reply_in_text_and_handback_forms(repo):
    for form in ("text", "handback"):
        subagent_ran("fable-advisor", "承認: 可\n日本語の返答", form, session=f"x-{form}")
    for form in ("text", "handback"):
        got = advisor_approval.launches(f"x-{form}", 0.0)
        assert [(n, r) for n, _, r, _ in got] == [("fable-advisor", "承認: 可\n日本語の返答")]


def test_reply_errors_is_a_function_of_the_session_since_and_the_spec_dir_only(repo):
    d = blocked_spec(repo)
    both_ran(asked=d)
    assert advisor_approval.reply_errors("s1", 0.0, d) == ([], [])
    errors, excused = advisor_approval.reply_errors("s1", time.time() + 10, d)  # 記録より後の since なら、起動の記録が無い
    assert errors and excused == []


# --- 文書の形とコードが読む形の突き合わせ ---

def _advisor_output_section():
    text = (PLUGIN / "agents" / "fable-advisor.md").read_text(encoding="utf-8")
    return text.split("\n## 出力", 1)[1]


@pytest.mark.parametrize("line, ok", [("承認: 否", False), ("承認: 可", True)])
def test_fable_advisor_definition_names_the_approval_lines_the_code_reads(repo, line, ok):
    """fable-advisor.md の出力の欄に書いた `承認: 可`・`承認: 否` の文字列を、そのまま返答に使うと、コードがそのとおりに読む。"""
    section = _advisor_output_section()
    assert "`承認: 可`" in section and "`承認: 否`" in section
    d = blocked_spec(repo)
    both_ran(advisor="推奨: 案 A\n" + line + "\n", asked=d)
    r = by_advisor(repo, d)
    assert (r.returncode == 0) == ok and (ok or "承認: 可" in out(r)) and state(d)["phase"] == ("building" if ok else "blocked")


def test_commands_autopilot_gives_the_two_stage_night_procedure_with_flags_the_cli_accepts(repo):
    text = (PLUGIN / "references" / "stages" / "return.md").read_text(encoding="utf-8")
    section = text.split("\n## 人に戻るとき", 1)[1]
    for word in ("fable-advisor", "advice-checker", "--by-advisor", "lineup.py next", "朝の報告"):
        assert word in section, word
    assert "--by-advisor" in run(repo, "approve", "--help").stdout


def test_advice_checker_definition_gives_one_verdict_line_form_that_the_gate_accepts(repo):
    """advice-checker.md の出力の節の判定の行（`判定:`・`反証なし`・括弧の形）を確かめられない 0 で埋めた行は、門が通す。
    出力の節の外には、判定の行の形（`判定: 反証あり`・`判定: 反証なし` で始まる literal）が無い（形の正本が 1 か所）。"""
    before, section = (PLUGIN / "agents" / "advice-checker.md").read_text(encoding="utf-8").split("\n## 出力", 1)
    head = re.search(r"- `(判定:)` `反証あり` / `(反証なし)` に続けて `(（確かめられない <n> / <主張の数>）)`", section)
    assert head, "出力の節から `判定:`・`反証なし`・括弧の形が読み出せない"
    label, verdict, paren = head.groups()
    line = label + " " + verdict + paren.replace("<n>", "0").replace("<主張の数>", "3")
    d = blocked_spec(repo)
    both_ran(checker=line + "\n主張ごとの結果:\n- 主張: 成り立つ — spec.md:3\n", asked=d)
    r = by_advisor(repo, d)
    assert r.returncode == 0, out(r)
    assert state(d)["phase"] == "building"
    assert re.findall(r"`判定: 反証(?:あり|なし)", before) == []


@pytest.mark.parametrize("advisor_name", ["fable-advisor-high", "fable-advisor-opus"])
def test_approve_by_advisor_counts_the_advisor_of_every_stage_in_the_table(repo, advisor_name):
    d = blocked_spec(repo)
    subagent_ran(advisor_name, OK_ADVISOR, asked=d)
    subagent_ran("advice-checker", OK_CHECKER, asked=d)
    r = by_advisor(repo, d)
    assert r.returncode == 0, out(r)
    assert state(d)["phase"] == "building"


@pytest.mark.parametrize("other", ["opus-advisor", "fable-advisor-xhigh", "autopilot-reviewer"])
def test_approve_by_advisor_does_not_count_an_agent_that_is_not_in_the_stage_table(repo, other):
    d = blocked_spec(repo)
    subagent_ran(other, OK_ADVISOR, asked=d)
    subagent_ran("advice-checker", OK_CHECKER, asked=d)
    r = by_advisor(repo, d)
    assert r.returncode == 1 and "fable-advisor" in r.stdout and state(d)["phase"] == "blocked"


def test_approve_by_advisor_uses_the_last_advisor_record_across_the_stage_names(repo):
    d = blocked_spec(repo)
    subagent_ran("fable-advisor-high", OK_ADVISOR, asked=d)
    subagent_ran("fable-advisor-opus", "承認: 否\n", asked=d)
    subagent_ran("advice-checker", OK_CHECKER, asked=d)
    r = by_advisor(repo, d)
    assert r.returncode == 1 and "承認: 可" in out(r) and state(d)["phase"] == "blocked"


# --- 要件と作り方の満たすかの列（全部 から 一部 に動いた承認し直しは人の返事が要る） ---

R1_ROW = "| R1 | 規則を純粋な JS に分け、列の判定をそこに置く | 全部 |"
R2_ROW = "| R2 | 盤面の状態を作り直す関数を Enter に結ぶ | 全部 |"
R1_PARTIAL_ROW = R1_ROW.replace("全部", "一部（Enter 以外のキーでは再開できない）")
RELAX_R1 = "- 緩めた案: R1（列の判定は Enter だけに緩める。得るもの: キー設定の画面が要らない。失うもの: 別のキーで再開できない）"


def set_fulfil(d, partial):
    """spec.md の R1 の満たすかを、全部（partial=False）か 一部（True。緩めた案の行も足す）にする。"""
    text = (d / "spec.md").read_text(encoding="utf-8").replace(R1_PARTIAL_ROW, R1_ROW).replace(f"\n\n{RELAX_R1}\n", "\n")
    if partial:
        text = text.replace(R1_ROW, R1_PARTIAL_ROW).replace(f"{R2_ROW}\n", f"{R2_ROW}\n\n{RELAX_R1}\n")
    (d / "spec.md").write_text(text, encoding="utf-8")


def blocked_fulfil(repo, before, after):
    """満たすかの列が before（一部なら True）で承認した spec が block し、列を after にして spec.md を直した後。"""
    d = init_spec(repo)
    set_fulfil(d, before)
    user_says(repo)
    assert run(repo, "approve", str(d), "--by", "OK").returncode == 0
    assert run(repo, "block", str(d), "--req", "R1", "--reason", "前提の取り違え", "--evidence", "x").returncode == 0
    time.sleep(0.02)
    set_fulfil(d, after)
    (d / "spec.md").write_text((d / "spec.md").read_text(encoding="utf-8").replace("休憩中に遊べる", "休憩中に手軽に遊べる"), encoding="utf-8")
    time.sleep(0.02)
    return d


def test_approve_by_advisor_refuses_a_requirement_that_moved_from_full_to_partial_and_names_it(repo):
    d = blocked_fulfil(repo, False, True)
    both_ran(asked=d)
    r = by_advisor(repo, d)
    assert r.returncode == 1 and "人の返事" in out(r) and "R1" in out(r) and state(d)["phase"] == "blocked", out(r)


def test_approve_by_advisor_refuses_a_state_without_the_fulfil_record_of_the_last_approval(repo):
    d = blocked_fulfil(repo, False, False)
    s = state(d)
    s.pop("fulfil", None)  # この版より前の承認（満たすかの列の控えが無い）
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")
    both_ran(asked=d)
    r = by_advisor(repo, d)
    assert r.returncode == 1 and "人の返事" in out(r) and state(d)["phase"] == "blocked", out(r)


@pytest.mark.parametrize("before, after", [(False, False), (True, False), (True, True)])
def test_approve_by_advisor_accepts_a_fulfil_column_that_did_not_move_to_partial(repo, before, after):
    d = blocked_fulfil(repo, before, after)
    both_ran(asked=d)
    r = by_advisor(repo, d)
    assert r.returncode == 0, out(r)
    assert state(d)["phase"] == "building"


def test_block_and_status_say_the_spec_cannot_be_reapproved_by_the_advisor_when_a_requirement_moved_to_partial(repo):
    d = approved(repo)
    set_fulfil(d, True)
    r = run(repo, "block", str(d), "--req", "R1", "--reason", "満たせない", "--evidence", "x")
    assert r.returncode == 0 and "相談役で承認し直せない" in r.stdout and "--by-advisor" not in r.stdout, r.stdout
    st = run(repo, "status", str(d))
    assert "人の返事を待ち" in st.stdout and "--by-advisor" not in st.stdout, st.stdout


def test_block_and_status_say_the_spec_cannot_be_reapproved_by_the_advisor_when_the_fulfil_record_is_missing(repo):
    d = approved(repo)
    s = state(d)
    s.pop("fulfil", None)  # この版より前の承認（満たすかの列の控えが無い）
    (d / "state.json").write_text(json.dumps(s), encoding="utf-8")
    r = run(repo, "block", str(d), "--req", "R1", "--reason", "x", "--evidence", "x")
    assert r.returncode == 0 and "相談役で承認し直せない" in r.stdout and "--by-advisor" not in r.stdout, r.stdout
    st = run(repo, "status", str(d))
    assert "人の返事を待ち" in st.stdout and "--by-advisor" not in st.stdout, st.stdout


def test_block_and_status_still_offer_the_advisor_reapproval_when_the_fulfil_column_did_not_move(repo):
    d = approved(repo)
    r = run(repo, "block", str(d), "--req", "R1", "--reason", "x", "--evidence", "x")
    assert r.returncode == 0 and "--by-advisor" in r.stdout and "相談役で承認し直せない" not in r.stdout, r.stdout
    assert "--by-advisor" in run(repo, "status", str(d)).stdout


@pytest.mark.parametrize("old,new", [("- デプロイの起動:", "- デプロイの起動: コマンド: ./deploy.sh"), ("- ロールバック:", "- ロールバック: コマンド: ./rollback.sh")])
def test_first_approval_refusal_for_a_command_row_does_not_speak_of_the_light_flow(old, new):
    """最初の承認の断り文は、軽量フローでない spec に「軽量フローでは」「合意ありで spec を作り直す」と言わない。入口（light.py）の文は変わらない。"""
    import light_rules
    assert old in GOOD_SPEC
    text = GOOD_SPEC.replace(old, new)
    errs = light_rules.first_errors(text)
    assert errs and all("人の返事が要る" in e and "軽量フローでは" not in e and "合意ありで spec を作り直す" not in e for e in errs), errs
    assert all("軽量フローでは" in e and "合意ありで spec を作り直す" in e for e in light_rules.command_errors(text))
