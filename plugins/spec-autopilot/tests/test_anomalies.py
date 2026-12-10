"""自走の異常（約束から外れた動き）の検知を、入口（Stop hook・`autopilot.py anomalies`・`done`）から通して確かめる。"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from test_autopilot import PLUGIN, PROMPT, approved, iso, make_done, repo, resumed, run, state, stop_hook, transcript  # noqa: F401（repo は fixture）


def say(text, ago=30):
    return {"type": "user", "timestamp": iso(ago), "message": {"role": "user", "content": text}}


def reply(text="続けます", ago=30, stop="end_turn"):
    return {"type": "assistant", "timestamp": iso(ago), "message": {"role": "assistant", "stop_reason": stop,
                                                                     "content": [{"type": "text", "text": text}]}}


def tool(name, inp, ago=30, tid="toolu_x"):
    return {"type": "assistant", "timestamp": iso(ago), "message": {"role": "assistant", "stop_reason": "tool_use",
            "content": [{"type": "tool_use", "id": tid, "name": name, "input": inp}]}}


def result(tid="toolu_x", text="ok", ago=30):
    return {"type": "user", "timestamp": iso(ago), "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": tid, "content": text}]}}


FEEDBACK = "Stop hook feedback:\n自走中の spec が完了の検査を通っていない。"


def feedback(ago=20):
    """Stop hook の押し返しは、host が isMeta の user の行で記録する（実際の transcript の形）。"""
    return {**say(FEEDBACK, ago=ago), "isMeta": True}


def empty_blocks(n, ago=20):
    """ago が負なら、承認より後（未来）の時刻にする（Stop hook は承認の時刻より後だけを数える）。"""
    rows = []
    for _ in range(n):
        rows += [reply(ago=ago), feedback(ago)]
    return rows


def approve_rows(budget=30, ago=60):
    return [tool("Bash", {"command": 'python3 "$P/autopilot.py" approve docs/specs/x --by OK'}, ago=ago, tid="toolu_ap"),
            result("toolu_ap", f"approved: 予算 {budget} 分。ここから自走する", ago=ago)]


def anomalies(repo, *paths):
    r = run(repo, "anomalies", *map(str, paths))
    assert r.returncode == 0, r.stderr
    return r.stdout


def hook(repo, path):
    r = stop_hook(repo, {"transcript_path": str(path)})
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout) if r.stdout.strip() else {}


# --- 型ごとの数え方（CLI） ---

def test_cli_counts_three_empty_blocks_in_a_row_once(repo, tmp_path):
    path = transcript(tmp_path, *approve_rows(), *empty_blocks(5))
    assert "空の turn の block 1" in anomalies(repo, path)


def test_cli_does_not_count_blocks_after_turns_that_called_tools(repo, tmp_path):
    rows = []
    for i in range(4):
        rows += [tool("Read", {"file_path": f"/a{i}"}, tid=f"t{i}"), result(f"t{i}"), reply(), feedback()]
    path = transcript(tmp_path, *approve_rows(), *rows, *empty_blocks(2))
    assert "空の turn の block 0" in anomalies(repo, path)


def test_cli_counts_asking_the_human_after_approve(repo, tmp_path):
    path = transcript(tmp_path, *approve_rows(),
                      tool("AskUserQuestion", {"questions": []}, tid="q1"), result("q1"),
                      reply("どちらにしますか？"), say("A で"))
    assert "承認後に人へ問い 2" in anomalies(repo, path)


def test_cli_does_not_count_hook_feedback_compaction_or_notifications_as_the_human(repo, tmp_path):
    path = transcript(tmp_path, *approve_rows(), reply(), feedback(),
                      reply(), say("This session is being continued from a previous conversation"),
                      reply(), say("<task-notification>\n<status>completed</status>\n</task-notification>"))
    assert "承認後に人へ問い 0" in anomalies(repo, path)


def test_cli_counts_polling_but_not_the_wake_up_timer_or_short_sleeps(repo, tmp_path):
    path = transcript(tmp_path, *approve_rows(),
                      tool("Bash", {"command": "until grep -q done tasks.md; do sleep 5; done"}, tid="p1"),
                      tool("Bash", {"command": "sleep 120"}, tid="p2"),
                      tool("Bash", {"command": "sleep 900", "run_in_background": True}, tid="p3"),
                      tool("Bash", {"command": "(python3 -m http.server &); sleep 1; curl localhost"}, tid="p4"),
                      tool("Bash", {"command": "until [ -f done ]; do sleep 5; done", "run_in_background": True}, tid="p5"))
    assert "待ちの poll 3" in anomalies(repo, path)


def test_cli_counts_only_between_approve_and_done(repo, tmp_path):
    before = [tool("AskUserQuestion", {"questions": []}, tid="q0")]
    after = [tool("Bash", {"command": 'python3 autopilot.py done docs/specs/x'}, tid="dn"),
             result("dn", "done: 承認から 5.0 分（確認待ちを除く）"), tool("AskUserQuestion", {"questions": []}, tid="q2")]
    path = transcript(tmp_path, *before, *approve_rows(), tool("AskUserQuestion", {"questions": []}, tid="q1"), *after)
    assert "承認後に人へ問い 1" in anomalies(repo, path)


def test_cli_skips_transcripts_without_approve(repo, tmp_path):
    path = transcript(tmp_path, tool("AskUserQuestion", {"questions": []}, tid="q1"))
    assert "承認なし" in anomalies(repo, path)


def test_cli_ignores_subagent_records(repo, tmp_path):
    side = tool("Bash", {"command": "sleep 60"}, tid="s1")
    side["isSidechain"] = True
    path = transcript(tmp_path, *approve_rows(), side)
    assert "待ちの poll 0" in anomalies(repo, path)


# --- Stop hook: 知らせるだけ（止める・放すは変えない） ---

def test_stop_hook_notifies_a_new_anomaly_without_changing_the_block(repo, tmp_path):
    d = approved(repo)
    path = transcript(tmp_path, *empty_blocks(3, ago=-2))
    out = hook(repo, path)
    assert out["decision"] == "block"
    assert "異常" in out["systemMessage"] and "空の turn の block" in out["systemMessage"]
    assert state(d)["anomalies"]["空の turn の block"] == 1


def test_stop_hook_notifies_each_anomaly_only_once(repo, tmp_path):
    approved(repo)
    path = transcript(tmp_path, *empty_blocks(3, ago=-2))
    hook(repo, path)
    assert "systemMessage" not in hook(repo, path)


def test_stop_hook_counts_only_after_the_recorded_approve(repo, tmp_path):
    approved(repo)
    path = transcript(tmp_path, tool("AskUserQuestion", {"questions": []}, ago=3600, tid="q0"))
    assert "systemMessage" not in hook(repo, path)


def test_stop_hook_keeps_the_decision_when_the_transcript_cannot_be_read(repo, tmp_path):
    approved(repo)
    out = hook(repo, tmp_path)  # ディレクトリは読めない
    assert out["decision"] == "block" and "systemMessage" not in out


def test_stop_hook_does_not_notify_after_done(repo, tmp_path):
    d = approved(repo)
    make_done(repo, d)
    assert run(repo, "done", str(d)).returncode == 0
    path = transcript(tmp_path, *empty_blocks(3, ago=-2))
    assert hook(repo, path) == {}


# --- done: 記録した異常の件数を出す ---

def test_done_reports_the_recorded_anomalies(repo, tmp_path):
    d = approved(repo)
    hook(repo, transcript(tmp_path, *empty_blocks(3, ago=-2)))
    make_done(repo, d)
    r = run(repo, "done", str(d))
    assert r.returncode == 0 and "異常: 空の turn の block 1" in r.stdout


def test_done_reports_no_anomalies(repo):
    d = approved(repo)
    make_done(repo, d)
    assert "異常: なし" in run(repo, "done", str(d)).stdout


# --- 型 2: 前景のはずの agent が裏で走った（Agent の結果が async_launched） ---

def launched_as(tid, background, ago=30):
    inp = {"description": "実装", "prompt": "T1", "subagent_type": "spec-autopilot:autopilot-implementer"}
    if background is not None:
        inp["run_in_background"] = background
    res = {**result(tid, "Async agent launched successfully.", ago=ago),
           "toolUseResult": {"isAsync": True, "status": "async_launched", "agentId": "a1"}}
    return [tool("Agent", inp, ago=ago, tid=tid), res]


def test_cli_counts_every_agent_that_ran_in_the_background(repo, tmp_path):
    path = transcript(tmp_path, *approve_rows(), *launched_as("g1", None), *launched_as("g2", True), *launched_as("g3", False))
    assert "裏で走った agent 3" in anomalies(repo, path)  # false を明示しても裏で走れば数える


def on_desktop(rows):
    """Claude Desktop の transcript は、行に entrypoint: claude-desktop を持つ（Desktop は前景を選べない）。"""
    return [{**r, "entrypoint": "claude-desktop"} for r in rows]


def agent_rows(path, agent, *agos, mtime_ago=None, finished_ago=None):
    """host が書く subagent の transcript（行ごとの timestamp が agos 秒前）と meta.json を作る。mtime_ago は transcript の mtime
    （既定は最後の行の時刻）、finished_ago は meta.json に finished を書いた時刻（meta.json の mtime。None なら書かない）。"""
    f = path.parent / path.stem / "subagents" / f"agent-{agent}.jsonl"
    meta = f.with_name(f"agent-{agent}.meta.json")
    f.write_text("".join(json.dumps({"type": "assistant", "timestamp": iso(a), "message": {"role": "assistant", "content": []}}) + "\n"
                         for a in agos), encoding="utf-8")
    meta.write_text(json.dumps({"requestShape": "background", **({"finished": True} if finished_ago is not None else {})}), encoding="utf-8")
    t = time.time() - (min(agos) if mtime_ago is None else mtime_ago)
    os.utime(f, (t, t))
    if finished_ago is not None:
        os.utime(meta, (time.time() - finished_ago,) * 2)


def test_cli_does_not_count_an_agent_launched_as_foreground_on_desktop(repo, tmp_path):
    """Desktop では false を明示しても必ず裏で走るので、false を明示したものは数えない。明示しなかったもの・true は数える。"""
    path = transcript(tmp_path, *approve_rows(),
                      *on_desktop(launched_as("g1", False)), *on_desktop(launched_as("g2", None)), *on_desktop(launched_as("g3", True)))
    assert "裏で走った agent 2" in anomalies(repo, path)


def test_cli_reads_the_string_false_that_desktop_records(repo, tmp_path):
    """Desktop の transcript は run_in_background を文字列（"false"・"true"）で残す（実測 198 件・255 件、bool は 0 件）。"""
    path = transcript(tmp_path, *approve_rows(),
                      *on_desktop(launched_as("g1", "false")), *on_desktop(launched_as("g2", "true")))
    assert "裏で走った agent 1" in anomalies(repo, path)


def notice(summary="Agent \"実装\" finished"):
    """host が裏の agent の終わりに書く task-notification（task-id は agentId）。"""
    return (f"<task-notification>\n<task-id>a1</task-id>\n<tool-use-id>g1</tool-use-id>\n<status>completed</status>\n"
            f"<summary>{summary}</summary>\n</task-notification>")


HAND_BACK = 'Another Claude session sent a message:\n<agent-message from="a1">\n[Subagent hand-back] 終わりました\n</agent-message>'
NOTICE_ROWS = {
    "user の行の task-notification": lambda: [say(notice())],
    "attachment の行の task-notification": lambda: [{"type": "attachment", "timestamp": iso(30),
                                                     "attachment": {"type": "queued_command", "prompt": notice()}}],
    "attachment の行の hand-back": lambda: [{"type": "attachment", "timestamp": iso(30),
                                            "attachment": {"type": "queued_command", "prompt": HAND_BACK}}],
    "origin が peer の user の行の hand-back": lambda: [{**say(HAND_BACK), "origin": {"kind": "peer", "from": "a1"}}],
    "origin の無い user の行の hand-back": lambda: [say(HAND_BACK)],
}


def waiting(tmp_path, *rows, age_sec=0):
    """Desktop で裏の agent（agentId a1）を起動して turn を終え、待つ間に人が話す。subagent の transcript は age_sec 前に書かれた。"""
    path = transcript(tmp_path, *approve_rows(), *on_desktop(launched_as("g1", False)),
                      reply("実装役が進めているので、返ってきたら評価役に渡します"), say("並列で進められるところは進めて"), *rows)
    agent_rows(path, "a1", age_sec)
    return path


@pytest.mark.parametrize("form", NOTICE_ROWS)
def test_cli_counts_the_human_only_after_the_agent_ends(repo, tmp_path, form):
    """裏の agent が走る間の人の発言は問いへの返事ではないので数えず、終わりの知らせ（どの行・形で届いても）の後の発言は数える。
    hand-back の行そのものは人の発言に数えない。"""
    path = waiting(tmp_path, reply("進めます"), *NOTICE_ROWS[form](), reply("続けます"), say("A で"))
    out = anomalies(repo, path)
    assert "承認後に人へ問い 1" in out and "承認後に人へ問い 2" not in out


@pytest.mark.parametrize("question", ["どちらにしますか？", "Which one?", "A と B のどちらにしますか？\n", "**どちらにしますか？**",
                                      "（A か B のどちら？）", "**どちらにしますか？\u3000**",
                                      "どちら？\r\n", "どちら？\u00a0", "**どちら？\u2003**"])
def test_cli_counts_the_answer_to_a_question_asked_while_the_agent_runs(repo, tmp_path, question):
    """裏の agent が走っていても、main が本文の問い（？・? で終わる）で turn を終えた後の人の発言は数える。"""
    path = waiting(tmp_path, reply(question), say("A で"))
    assert "承認後に人へ問い 1" in anomalies(repo, path)


@pytest.mark.parametrize("rows, count", [
    ([reply("どちらにしますか？"), say("A で"), reply("進めます"), say("ありがとう")], 1),  # 問いへの返事の後は、問いが消える
    ([reply("A？ B？ どちらでもよいので進めます"), say("了解")], 0),  # 本文の途中の？は問いではない
    ([reply("どちら？", stop="tool_use"), reply("待ちます"), say("まだ？")], 0),  # turn を終えていない本文の問い
    ([reply("確かめます:\n```\necho $?\n```"), say("まだ？")], 0),  # code block の中の ? は問いではない
    ([reply("どちらにしますか？"), {**say("Stop hook feedback: timer を張る"), "isMeta": True}, reply("待ちます"), say("A で")], 1),
], ids=["返事の後", "途中の？", "tool_use の turn", "code block", "押し返しを挟む"])
def test_cli_counts_only_the_answer_to_the_last_question_while_the_agent_runs(repo, tmp_path, rows, count):
    """裏の agent が走る間は、本文の問いで終えた turn の後、次の人の発言までだけを数える（Stop hook の押し返しでは問いは消えない）。"""
    path = waiting(tmp_path, *rows)
    assert f"承認後に人へ問い {count}" in anomalies(repo, path)


def test_cli_does_not_carry_a_question_from_before_the_approval(repo, tmp_path):
    """承認を頼む問いは、承認の後の区間に持ち越さない（since を渡さない CLI で、承認より前の行も読むとき）。"""
    path = transcript(tmp_path, reply("この内容で承認しますか？"), say("OK"), *approve_rows(),
                      *on_desktop(launched_as("g1", False)), reply("実装役が進めています"), say("並列で進めて"))
    agent_rows(path, "a1", 0)
    assert "承認後に人へ問い 0" in anomalies(repo, path)


@pytest.mark.parametrize("age_sec", [0, 60])
def test_cli_does_not_end_the_agent_on_an_interim_notice(repo, tmp_path, age_sec):
    """途中の完了の知らせ（agent が自分の裏の作業を待つ）では、agent はまだ走っている。subagent の transcript が
    人の発言の少し前（transcript.py の ALIVE_SEC の内）に書かれたきりでも、走っているとみなす（Stop hook は発言の直後に数える）。"""
    path = waiting(tmp_path, reply("進めます"), say(notice('Agent "実装" is waiting on its own background work')),
                   reply("待ちます"), say("まだ？"), age_sec=age_sec)
    assert "承認後に人へ問い 0" in anomalies(repo, path)


@pytest.mark.parametrize("age_sec", [3600, None])
def test_cli_counts_the_human_when_the_agent_died_without_a_notice(repo, tmp_path, age_sec):
    """終わりの知らせを残さずに消えた agent（subagent の transcript が人の発言より前で止まった・無い）は、走っているとみなさない。"""
    path = transcript(tmp_path, *approve_rows(), *on_desktop(launched_as("g1", False)),
                      reply("実装役が進めています"), say("並列で進められるところは進めて"))
    if age_sec is not None:
        agent_rows(path, "a1", age_sec)
    assert "承認後に人へ問い 1" in anomalies(repo, path)


@pytest.mark.parametrize("bad", [["a1"], {"id": "a1"}, 1, None])
def test_cli_reads_a_broken_agent_id_without_failing(repo, tmp_path, bad):
    """agentId が文字列でない起動は、走っている agent に数えない。"""
    launch, res = on_desktop(launched_as("g1", False))
    res = {**res, "toolUseResult": {**res["toolUseResult"], "agentId": bad}}
    path = transcript(tmp_path, *approve_rows(), launch, res, reply("進めます"), say("A で"))
    agent_rows(path, "a1", 0)
    assert "承認後に人へ問い 1" in anomalies(repo, path)


@pytest.mark.parametrize("bad", ["a1", ["a1"], {"id": "a1"}, 1, None])
def test_cli_does_not_end_the_agent_on_a_peer_row_without_a_mark(repo, tmp_path, bad):
    """本文に hand-back・task-notification の印の無い peer の行（途中の連絡など）は、origin の from が何でも agent の終わりに数えず、落ちない。"""
    path = waiting(tmp_path, reply("進めます"), {**say("Another Claude session sent a message: 途中です"),
                                                "origin": {"kind": "peer", "from": bad}}, reply("待ちます"), say("まだ？"))
    assert "承認後に人へ問い 0" in anomalies(repo, path)


def test_cli_reads_a_text_block_that_is_not_a_string(repo, tmp_path):
    """text の block の text が文字列でなくても落ちない（その block は読まない）。"""
    broken = {"type": "user", "timestamp": iso(30), "message": {"role": "user", "content": [{"type": "text", "text": None}]}}
    path = transcript(tmp_path, *approve_rows(), reply("どちらにしますか？"), broken, say("A で"))
    assert "承認後に人へ問い 1" in anomalies(repo, path)


def test_cli_does_not_count_the_human_reply_while_waiting(repo, tmp_path):
    """wait（1 操作ごとの確認）の後の人の返事は、resume までは問いに数えない。resume の後の返事は数える。"""
    wait = [tool("Bash", {"command": 'python3 autopilot.py wait docs/specs/x --reason "apply"'}, tid="w1"),
            result("w1", "wait: 確認を人に 1 通で示す。返事を受けたら resume で戻る")]
    resume = [tool("Bash", {"command": "python3 autopilot.py resume docs/specs/x"}, tid="r1"), result("r1", "resume: 自走に戻る")]
    path = transcript(tmp_path, *approve_rows(), *wait, reply("apply してよいですか？"), say("OK"),
                      *resume, reply("どちらにしますか？"), say("A で"))
    assert "承認後に人へ問い 1" in anomalies(repo, path)


def test_cli_does_not_count_a_foreground_agent(repo, tmp_path):
    fg = [tool("Agent", {"prompt": "T1"}, tid="g1"), result("g1", "done")]
    path = transcript(tmp_path, *approve_rows(), *fg)
    assert "裏で走った agent 0" in anomalies(repo, path)


# --- done: 最後の turn（building の停止が無い間）の異常も数える ---

def prompt_with_transcript(repo, path, session="s1"):
    """人の発言を UserPromptSubmit hook に通す。host の payload と同じく transcript_path を入れる。"""
    r = subprocess.run([sys.executable, str(PROMPT)], capture_output=True, text=True, cwd=repo,
                       input=json.dumps({"cwd": str(repo), "prompt": "OK", "session_id": session, "transcript_path": str(path)}))
    assert r.returncode == 0, r.stderr


def test_done_counts_the_transcript_up_to_done_even_without_a_stop_in_between(repo, tmp_path):
    path = transcript(tmp_path)
    d = approved(repo)  # approved() の人の発言は transcript_path を持たないので、その後の発言で記録する
    prompt_with_transcript(repo, path)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(tool("Bash", {"command": "sleep 120"}, ago=-2, tid="p1"), ensure_ascii=False) + "\n")
    make_done(repo, d)
    r = run(repo, "done", str(d))
    assert r.returncode == 0 and "異常: 待ちの poll 1" in r.stdout


# --- transcript.anomalies を直接呼ぶ（行の種類ごとの処理を抜き出しても、戻り値と例外が変わらないことの確かめ） ---

sys.path.insert(0, str(PLUGIN / "scripts"))
import transcript as tr  # noqa: E402（tests のヘルパ関数 transcript と名前が重なるので別名）

ZERO = dict.fromkeys(tr.ANOMALY_KINDS, 0)


def test_anomalies_returns_none_without_approve_and_without_since(tmp_path):
    path = transcript(tmp_path, tool("AskUserQuestion", {"questions": []}, tid="q1"), reply(), say("A で"))
    assert tr.anomalies(path) is None


def test_anomalies_counts_from_since_without_an_approve_output(tmp_path):
    rows = [tool("AskUserQuestion", {"questions": []}, ago=300, tid="q0"),
            tool("AskUserQuestion", {"questions": []}, ago=10, tid="q1"),
            tool("Bash", {"command": "sleep 60"}, ago=5, tid="p1")]
    path = transcript(tmp_path, *rows)
    counts = tr.anomalies(path, since=time.time() - 60)
    assert counts == {**ZERO, "承認後に人へ問い": 1, "待ちの poll": 1}


def test_anomalies_returns_none_when_every_line_is_before_since(tmp_path):
    path = transcript(tmp_path, tool("AskUserQuestion", {"questions": []}, ago=300, tid="q0"))
    assert tr.anomalies(path, since=time.time() - 60) is None


def test_anomalies_skips_broken_lines_non_objects_and_rows_without_a_timestamp_under_since(tmp_path):
    path = transcript(tmp_path)
    good = tool("AskUserQuestion", {"questions": []}, ago=5, tid="q1")
    no_ts = {k: v for k, v in tool("AskUserQuestion", {"questions": []}, tid="q2").items() if k != "timestamp"}
    with path.open("a", encoding="utf-8") as f:
        f.write("{壊れた行\n[1, 2]\n" + json.dumps(no_ts) + "\n" + json.dumps(good) + "\n")
    assert tr.anomalies(path, since=time.time() - 60) == {**ZERO, "承認後に人へ問い": 1}


def test_anomalies_stops_at_done_and_returns_the_counts_so_far(tmp_path):
    rows = [*approve_rows(), tool("AskUserQuestion", {"questions": []}, tid="q1"),
            tool("Bash", {"command": "python3 autopilot.py done docs/specs/x"}, tid="dn"),
            result("dn", "done: 承認から 5.0 分（確認待ちを除く）"), tool("AskUserQuestion", {"questions": []}, tid="q2")]
    assert tr.anomalies(transcript(tmp_path, *rows)) == {**ZERO, "承認後に人へ問い": 1}


def test_anomalies_counts_the_human_turn_after_an_end_turn_and_resets_the_tool_count(tmp_path):
    rows = [*approve_rows(), tool("Read", {"file_path": "/a"}, tid="t1"), result("t1"), reply(), feedback(),
            reply(), feedback(), reply(), feedback(), reply(), say("A で")]
    assert tr.anomalies(transcript(tmp_path, *rows)) == {**ZERO, "承認後に人へ問い": 1}


def test_anomalies_raises_overdue_once_the_deadline_has_passed(tmp_path):
    path = transcript(tmp_path, *approve_rows())
    with pytest.raises(tr.Overdue):
        tr.anomalies(path, deadline=time.monotonic() - 1.0)


@pytest.mark.parametrize("age_sec, count", [(tr.ALIVE_SEC - 60, 0), (tr.ALIVE_SEC + 60, 2)])
def test_cli_counts_the_human_by_the_alive_window(repo, tmp_path, age_sec, count):
    """subagent の transcript が、人の発言の ALIVE_SEC 前より後に書かれていれば走っている（数えない）、前なら消えた（数える）。"""
    path = waiting(tmp_path, reply("待ちます"), say("まだ？"), age_sec=age_sec)
    assert f"承認後に人へ問い {count}" in anomalies(repo, path)


def test_anomalies_reads_agent_notices_with_the_same_values_as_the_stop_hook():
    """終わりの知らせの正規表現と定数は、hooks/stop.py と同じ値にする（片方だけを直してずれないように）。"""
    from test_autopilot import load_stop
    stop = load_stop()
    assert (tr.ALIVE_SEC, tr.INTERIM_SUMMARY) == (stop.ALIVE_SEC, stop.INTERIM_SUMMARY)
    for name in ("_AGENT_ID", "_NOTIFICATION", "_TASK_ID", "_SUMMARY"):
        assert (getattr(tr, name).pattern, getattr(tr, name).flags) == (getattr(stop, name).pattern, getattr(stop, name).flags), name
    assert (tr._HAND_BACK.pattern, tr._HAND_BACK.flags) == (stop._HAND_BACK.pattern, stop._HAND_BACK.flags)


@pytest.mark.parametrize("bad", [["x"], {"id": "x"}])
def test_anomalies_reads_a_tool_id_that_is_not_a_string(tmp_path, bad):
    """tool_use の id・tool_result の tool_use_id が文字列でない行は、その id を読まずに数え続ける。"""
    path = transcript(tmp_path, *approve_rows(), tool("Agent", {"prompt": "T1"}, tid=bad), result(bad),
                      tool("Bash", {"command": "python3 autopilot.py done docs/specs/x"}, tid=bad),
                      result(bad, "done: 承認から 5.0 分（確認待ちを除く）"), reply("どちらにしますか？"), say("A で"))
    assert tr.anomalies(path)["承認後に人へ問い"] == 1


def test_cli_does_not_count_a_peer_message_without_origin_as_the_human(repo, tmp_path):
    """origin の無い、印も無い peer の連絡（host が書く `Another Claude session sent a message:` で始まる行）は、人の発言に数えない。"""
    path = transcript(tmp_path, *approve_rows(), reply("どちらにしますか？"), say("Another Claude session sent a message: 途中です"))
    assert "承認後に人へ問い 0" in anomalies(repo, path)


@pytest.mark.parametrize("text, asked", [
    (" " * 200_000 + "x", False),
    ("どちら？" + " " * 200_000, True),
    ("x" + " *" * 100_000 + "どちら？", True),
    ("x" + "）" * 200_000 + "y", False),
])
def test_question_check_reads_long_text_in_linear_time(text, asked):
    """本文の問いの判定は、空白・強調・閉じ括弧の長い連なりでも後戻りせず、1 秒未満で終わる。"""
    start = time.process_time()  # 壁時計は負荷で揺れるので、このプロセスの CPU 時間で測る
    assert tr._asks(text) is asked
    assert time.process_time() - start < 1


def test_done_counts_the_transcript_moved_to_another_project_directory_by_the_session_id(repo, tmp_path):
    path = transcript(tmp_path, session="s1")
    d = approved(repo)
    prompt_with_transcript(repo, path)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(tool("Bash", {"command": "sleep 120"}, ago=-2, tid="p1"), ensure_ascii=False) + "\n")
    moved = Path(os.environ["CLAUDE_CONFIG_DIR"]) / "projects" / "-moved-worktree" / "s1.jsonl"
    moved.parent.mkdir(parents=True)
    path.rename(moved)  # hook の記録の transcript_path は古いまま
    make_done(repo, d)
    r = run(repo, "done", str(d))
    assert r.returncode == 0 and "異常: 待ちの poll 1" in r.stdout, r.stdout


def test_done_does_not_count_another_sessions_transcript_when_the_recorded_path_is_gone(repo, tmp_path):
    path = transcript(tmp_path, session="s1")
    d = approved(repo)
    prompt_with_transcript(repo, path)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(tool("Bash", {"command": "sleep 120"}, ago=-2, tid="p1"), ensure_ascii=False) + "\n")
    other = Path(os.environ["CLAUDE_CONFIG_DIR"]) / "projects" / "-other" / "s2.jsonl"
    other.parent.mkdir(parents=True)
    path.rename(other)
    make_done(repo, d)
    r = run(repo, "done", str(d))
    assert r.returncode == 0 and "異常: なし" in r.stdout, r.stdout


# --- 走っていたかは、subagent の transcript の行の時刻と meta.json の finished で決める（mtime は読まない） ---

def asked(tmp_path, *between, said=30):
    """Desktop で裏の agent（a1）を 3000 秒前に起動し、main が turn を終えた said 秒前に、人が話す。"""
    return transcript(tmp_path, *approve_rows(ago=3100), *on_desktop(launched_as("g1", False, ago=3000)), *between,
                      reply("実装役が進めています", ago=said + 1), say("並列で進められるところは進めて", ago=said))


@pytest.mark.parametrize("rows_ago, mtime_ago, count", [
    ([60], 0, 0), ([60], 7200, 0),  # 発言（30 秒前）の前の 15 分の内の行がある。mtime が古くても走っていた
    ([5], 7200, 0),  # 発言の後に書いた行がある
    ([7200], 0, 1), ([7200], 7200, 1),  # 行が古い。mtime が新しくても消えていた
    ([895], 0, 0), ([935], 0, 1),  # 発言の ALIVE_SEC（900 秒）前の境（発言は 30 秒前なので、930 秒前が境）
])
def test_cli_decides_the_agent_by_the_row_times_not_the_transcript_mtime(repo, tmp_path, rows_ago, mtime_ago, count):
    """同じ transcript の行と meta.json なら、subagent の transcript の mtime だけを変えても件数が変わらない。"""
    path = asked(tmp_path)
    agent_rows(path, "a1", *rows_ago, mtime_ago=mtime_ago)
    assert f"承認後に人へ問い {count}" in anomalies(repo, path)


@pytest.mark.parametrize("mtime_ago", [0, 7200])
def test_cli_does_not_count_the_human_when_the_agent_finished_after_the_human_spoke(repo, tmp_path, mtime_ago):
    """finished の時刻（meta.json の mtime）が発言より後なら、発言の時点で agent は走っていた（行が古くても）。"""
    path = asked(tmp_path)
    agent_rows(path, "a1", 1500, mtime_ago=mtime_ago, finished_ago=10)
    assert "承認後に人へ問い 0" in anomalies(repo, path)


@pytest.mark.parametrize("mtime_ago", [0, 7200])
def test_cli_counts_the_human_when_the_agent_finished_before_the_human_spoke(repo, tmp_path, mtime_ago):
    """発言より前に終わったと記録された agent（meta.json の finished が起動の後、発言の前）の後の発言は、走っていたことにしない
    （終わる直前に書いた行が発言の 15 分の内にあっても）。"""
    path = asked(tmp_path)
    agent_rows(path, "a1", 100, mtime_ago=mtime_ago, finished_ago=100)
    assert "承認後に人へ問い 1" in anomalies(repo, path)


@pytest.mark.parametrize("mtime_ago", [0, 7200])
def test_cli_does_not_end_the_agent_on_a_finished_recorded_before_the_launch(repo, tmp_path, mtime_ago):
    """起動より前の finished（前の起動の終わり）は、終わりとみなさない。"""
    path = asked(tmp_path)
    agent_rows(path, "a1", 100, mtime_ago=mtime_ago, finished_ago=3500)
    assert "承認後に人へ問い 0" in anomalies(repo, path)


@pytest.mark.parametrize("resume, count", [(True, 0), (False, 1)])
def test_cli_does_not_end_the_agent_on_a_finished_recorded_before_the_resume(repo, tmp_path, resume, count):
    """再開（resumedAgentId）より前の finished は終わりとみなさない。再開が無ければ、同じ finished は終わり。"""
    path = asked(tmp_path, *([resumed("a1", ago=800)] if resume else []))
    agent_rows(path, "a1", 100, mtime_ago=7200, finished_ago=1000)
    assert f"承認後に人へ問い {count}" in anomalies(repo, path)


@pytest.mark.parametrize("mtime_ago", [0, 7200])
def test_cli_does_not_end_the_agent_on_a_finished_recorded_after_an_interim_notice(repo, tmp_path, mtime_ago):
    """途中の完了の知らせ（interim）の後に記録された finished（host は途中でも finished を書く）は、終わりとみなさない。"""
    interim = say(notice('Agent "実装" is waiting on its own background work'), ago=500)
    path = asked(tmp_path, interim)
    agent_rows(path, "a1", 100, mtime_ago=mtime_ago, finished_ago=400)
    assert "承認後に人へ問い 0" in anomalies(repo, path)


# --- Stop hook が数えた発言は、done が走っていたと分かったものを外す ---

def counted_at_stop(repo, tmp_path):
    """agent（a1）が書かない間に、人が 2 回話す（発言の時刻は今から 2000 秒後と 6000 秒後）。Stop hook はどちらも数える。"""
    d = approved(repo)
    path = transcript(tmp_path, *on_desktop(launched_as("g1", False, ago=-1)),
                      reply("実装役が進めています", ago=-1999), say("並列で進められるところは進めて", ago=-2000),
                      reply("待ちます", ago=-5999), say("まだ？", ago=-6000))
    agent_rows(path, "a1", 0)
    hook(repo, path)
    s = state(d)
    assert s["anomalies"]["承認後に人へ問い"] == 2 and len(s["anomaly_asks"]) == 2
    prompt_with_transcript(repo, path)
    return d, path


@pytest.mark.parametrize("wrote, shown", [
    ([-6001], "異常: なし"),  # 2 回とも、発言の後に agent が書いていた
    ([-2001], "異常: 承認後に人へ問い 1"),  # 1 回目の発言の後だけ（2 回目の発言の 15 分前までに止まっていた）
    ([], "異常: 承認後に人へ問い 2"),  # 書かなかった
])
def test_done_drops_the_human_turns_the_stop_hook_counted_while_the_agent_was_running(repo, tmp_path, wrote, shown):
    d, path = counted_at_stop(repo, tmp_path)
    if wrote:
        agent_rows(path, "a1", 0, *wrote)
    make_done(repo, d)
    r = run(repo, "done", str(d))
    assert r.returncode == 0 and shown in r.stdout, r.stdout


@pytest.mark.parametrize("wrote, shown", [
    ([-6001], "異常: なし"),  # 2 回とも、発言の後に agent が書いていた
    ([-2001], "異常: 承認後に人へ問い 1"),  # 1 回目の発言の後だけ
    ([], "異常: 承認後に人へ問い 2"),  # 書かなかった
])
def test_block_report_drops_the_human_turns_the_stop_hook_counted_while_the_agent_was_running(repo, tmp_path, wrote, shown):
    import morning
    d, path = counted_at_stop(repo, tmp_path)
    if wrote:
        agent_rows(path, "a1", 0, *wrote)
    r = run(repo, "block", str(d), "--req", "R1", "--reason", "x", "--evidence", "y")
    assert r.returncode == 0, r.stderr
    assert shown in "\n".join(morning.report(d))


def test_done_keeps_the_recorded_count_when_the_transcript_cannot_be_read(repo, tmp_path):
    d = approved(repo)
    hook(repo, transcript(tmp_path, reply("どちらにしますか？", ago=-1), say("A で", ago=-2)))
    assert state(d)["anomalies"]["承認後に人へ問い"] == 1
    make_done(repo, d)  # prompt_with_transcript を呼ばないので、done は transcript を読めない
    assert "異常: 承認後に人へ問い 1" in run(repo, "done", str(d)).stdout


@pytest.mark.parametrize("recorded, shown", [(3, "承認後に人へ問い 3"), (0, "承認後に人へ問い 1")])
def test_done_reports_the_larger_of_the_record_and_the_recount_without_the_stamps(repo, tmp_path, recorded, shown):
    """数えた発言の控え（anomaly_asks）の無い state.json（この版より前の記録）は、記録と数え直しの大きいほう。"""
    d = approved(repo)
    path = transcript(tmp_path, reply("どちらにしますか？", ago=-1), say("A で", ago=-2))
    prompt_with_transcript(repo, path)
    s = state(d)
    s["anomalies"] = {"承認後に人へ問い": recorded}
    (d / "state.json").write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
    make_done(repo, d)
    assert shown in run(repo, "done", str(d)).stdout


# --- spec ごとの自走の間（承認から done か block まで）を足す・別の session id の記録・引用符の中の sleep・数える agent（#207） ---

def counts_of(out):
    """`<path>: 型 件数、型 件数…` の出力を dict にする。"""
    return {k: int(v) for k, v in (item.rsplit(" ", 1) for item in out.strip().split(": ", 1)[1].split("、"))}


def approve_again(tid):
    return [tool("Bash", {"command": 'python3 "$P/autopilot.py" approve docs/specs/y --by OK'}, tid=tid),
            result(tid, "approved: 予算 30 分。ここから自走する")]


def ask(tid):
    return tool("AskUserQuestion", {"questions": []}, tid=tid)


def finish(tid, command, text="ERROR: x"):
    """done・block を回したコマンドの行と、出力が切れて done の行の無い結果。"""
    return [tool("Bash", {"command": command}, tid=tid), result(tid, text)]


DONE_FORMS = ['python3 "$P/autopilot.py" done docs/specs/x | tail -5', "python3 $A done $D",
              "python3 ${A} block docs/specs/x --req R1 --reason x --evidence y", "python3 '/p/scripts/autopilot.py' block docs/specs/x --req R1"]


@pytest.mark.parametrize("command", DONE_FORMS)
def test_cli_sums_each_specs_run_and_skips_the_talk_after_done(repo, tmp_path, command):
    """done の出力が切れていても、done の後の発言と次の spec の壁打ちを数えず、承認ごとの件数を足す。"""
    path = transcript(tmp_path, *approve_rows(), ask("q1"), *finish("d1", command),
                      reply("次はどうしますか"), say("こっちで"), reply("では"), say("壁打ちの続き"),
                      *approve_again("ap2"), ask("q2"), *finish("d2", command))
    assert counts_of(anomalies(repo, path))["承認後に人へ問い"] == 2


def test_cli_counts_a_run_without_done_up_to_the_next_approve_and_the_end(repo, tmp_path):
    path = transcript(tmp_path, *approve_rows(), ask("q1"), *approve_again("ap2"), ask("q2"), reply("確認です"), say("A で"))
    assert counts_of(anomalies(repo, path))["承認後に人へ問い"] == 3


def test_cli_closes_the_run_at_the_last_done_when_a_failed_done_is_run_again(repo, tmp_path):
    path = transcript(tmp_path, *approve_rows(), ask("q1"), *finish("d1", DONE_FORMS[0]), ask("q2"),
                      *finish("d2", DONE_FORMS[0]), ask("q3"))
    assert counts_of(anomalies(repo, path))["承認後に人へ問い"] == 2


def test_cli_does_not_close_the_run_at_the_done_that_ends_a_shell_loop(repo, tmp_path):
    path = transcript(tmp_path, *approve_rows(), ask("q1"),
                      *finish("l1", "for f in $FILES\ndone\n", "ok"), tool("Bash", {"command": "while true; do echo $x; done"}, tid="l2"), ask("q2"))
    assert counts_of(anomalies(repo, path))["承認後に人へ問い"] == 2


def test_cli_does_not_carry_a_wait_into_the_next_run(repo, tmp_path):
    path = transcript(tmp_path, *approve_rows(), *finish("w1", 'python3 "$P/autopilot.py" wait docs/specs/x', "wait: 確認を人に 1 通で示す"),
                      *approve_again("ap2"), reply("確認です"), say("A で"))
    assert counts_of(anomalies(repo, path))["承認後に人へ問い"] == 1


def test_cli_does_not_carry_a_question_into_the_next_run(repo, tmp_path):
    path = transcript(tmp_path, *approve_rows(), reply("どちらにしますか？"), *approve_again("ap2"),
                      *on_desktop(launched_as("g1", False)), reply("実装役が進めています"), say("並列で進めて"))
    agent_rows(path, "a1", 0)
    assert counts_of(anomalies(repo, path))["承認後に人へ問い"] == 0


def test_anomalies_with_since_still_stops_at_the_done_output_and_does_not_split_at_an_approve(tmp_path):
    rows = [*approve_rows(), ask("q1"), *finish("dn", "python3 autopilot.py done docs/specs/x", "done: 承認から 5.0 分（確認待ちを除く）"),
            *approve_again("ap2"), ask("q2")]
    assert tr.anomalies(transcript(tmp_path, *rows), since=time.time() - 3600) == {**ZERO, "承認後に人へ問い": 1}


def move_subagents(path, session="other"):
    """subagent の記録を、transcript と別の session id のディレクトリに移す。"""
    dst = path.parent / session
    dst.mkdir()
    (path.parent / path.stem / "subagents").rename(dst / "subagents")
    (path.parent / path.stem / "subagents").mkdir()


@pytest.mark.parametrize("age_sec, count", [(0, 0), (3600, 1)])
def test_cli_reads_the_subagent_record_kept_under_another_session_id(repo, tmp_path, age_sec, count):
    path = waiting(tmp_path, age_sec=age_sec)
    move_subagents(path)
    assert counts_of(anomalies(repo, path))["承認後に人へ問い"] == count


def test_cli_reads_the_finished_meta_kept_under_another_session_id(repo, tmp_path):
    path = transcript(tmp_path, *approve_rows(), *on_desktop(launched_as("g1", False, ago=7300)), reply("進めています"), say("並列で進めて", ago=30))
    agent_rows(path, "a1", 0, finished_ago=3600)  # 発言より前に終わっている
    move_subagents(path)
    assert counts_of(anomalies(repo, path))["承認後に人へ問い"] == 1


@pytest.mark.parametrize("command, polls", [
    ("grep 'x\\|sleep 900' f", 0), ('echo "while true"', 0), ('echo "until x; do sleep 5; done"', 0), ("echo 'a'; echo \"b\" 'sleep 300'", 0),
    ("sleep 120", 1), ("ls; sleep 60", 1), ("for i in 1 2; do sleep 45; done", 1), ("until [ -f x ]; do sleep 5; done", 1),
    ('echo "x" && sleep 120', 1), ("echo don't; sleep 120", 1),
])
def test_cli_counts_a_poll_by_the_command_not_by_the_words_inside_quotes(repo, tmp_path, command, polls):
    path = transcript(tmp_path, *approve_rows(), tool("Bash", {"command": command}, tid="p1"))
    assert counts_of(anomalies(repo, path))["待ちの poll"] == polls


def launch_as(tid, subagent_type, background, agent, ago=30):
    inp = {"description": "x", "prompt": "y", "subagent_type": subagent_type, "run_in_background": background}
    inp = {k: v for k, v in inp.items() if v is not None}
    res = {**result(tid, "Async agent launched successfully.", ago=ago),
           "toolUseResult": {"isAsync": True, "status": "async_launched", "agentId": agent}}
    return [tool("Agent", inp, ago=ago, tid=tid), res]


def test_cli_counts_only_spec_autopilot_agents_as_the_agents_that_ran_in_the_background(repo, tmp_path):
    path = transcript(tmp_path, *approve_rows(),
                      *launch_as("g1", "debug-and-review:independent-reviewer", True, "r1"),
                      *launch_as("g2", "spec-autopilot:autopilot-implementer", None, "a1"),
                      *launch_as("g3", "plain-writing:document-writer", True, "w1"))
    assert counts_of(anomalies(repo, path))["裏で走った agent"] == 1


def test_cli_does_not_count_the_human_while_an_agent_of_another_plugin_runs_in_the_background(repo, tmp_path):
    path = transcript(tmp_path, *approve_rows(), *launch_as("g1", "debug-and-review:independent-reviewer", True, "r1"),
                      reply("レビュー中です"), say("進めて"))
    agent_rows(path, "r1", 0)
    counts = counts_of(anomalies(repo, path))
    assert counts["承認後に人へ問い"] == 0 and counts["裏で走った agent"] == 0


# --- 評価役の指摘: done・block の見分け方が、実行でないコマンド（help・使い方の誤り）に当たらない（#207） ---

USAGE = "usage: autopilot.py block [-h] --req REQ --reason REASON --evidence EVIDENCE\n                          dir\nautopilot.py block: error: the following arguments are required: --req"


@pytest.mark.parametrize("command", ['python3 "$P/autopilot.py" block --help', 'python3 "$P/autopilot.py" done -h', "python3 $A block -h",
                                     'python3 "$P/autopilot.py" done --help | head -5'])
def test_cli_does_not_close_the_run_at_a_help_command(repo, tmp_path, command):
    path = transcript(tmp_path, *approve_rows(), ask("q1"), *finish("h1", command, "usage: autopilot.py done [-h] dir"), ask("q2"))
    assert counts_of(anomalies(repo, path))["承認後に人へ問い"] == 2


def test_cli_does_not_close_the_run_at_a_usage_error(repo, tmp_path):
    path = transcript(tmp_path, *approve_rows(), ask("q1"),
                      *finish("u1", 'python3 "$P/autopilot.py" block docs/specs/x', USAGE), ask("q2"))
    assert counts_of(anomalies(repo, path))["承認後に人へ問い"] == 2


def test_cli_keeps_the_earlier_done_when_a_later_done_only_printed_the_usage(repo, tmp_path):
    path = transcript(tmp_path, *approve_rows(), ask("q1"), *finish("d1", DONE_FORMS[0]), ask("q2"),
                      *finish("u1", "python3 $A done", USAGE), ask("q3"))
    assert counts_of(anomalies(repo, path))["承認後に人へ問い"] == 1


def test_cli_still_closes_the_run_at_a_done_that_failed_with_an_error(repo, tmp_path):
    path = transcript(tmp_path, *approve_rows(), ask("q1"), *finish("d1", DONE_FORMS[0], "ERROR: R1 の証拠が無い"), ask("q2"))
    assert counts_of(anomalies(repo, path))["承認後に人へ問い"] == 1


def test_done_does_not_count_an_agent_of_another_plugin_as_one_that_ran_in_the_background(repo, tmp_path):
    path = transcript(tmp_path)
    d = approved(repo)
    prompt_with_transcript(repo, path)
    with path.open("a", encoding="utf-8") as f:
        for row in launch_as("g1", "debug-and-review:independent-reviewer", True, "r1", ago=-2):
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    make_done(repo, d)
    r = run(repo, "done", str(d))
    assert r.returncode == 0 and "異常: なし" in r.stdout, r.stdout


# --- 評価役の 2 巡目の指摘: help・usage の判定は done・block の文と、その実行の出力にだけ当てる（#207） ---

@pytest.mark.parametrize("command, text", [
    ('python3 "$P/autopilot.py" block docs/specs/x --req R1 --reason x --evidence y; python3 "$P/autopilot.py" --help 2>&1 | head -30',
     "blocked: R1 x\nusage: autopilot.py [-h] {approve,done,block} ..."),
    ("python3 $A done $D | tail -5; du -h docs", "ERROR: x"),
    ("python3 $A done $D && ls -h", "done: 承認から 12.0 分\nusage: ls [-h]"),
    ("python3 $A block $D --req R1 --reason x --evidence y || grep --help\npython3 $A --help", "ERROR: x"),
])
def test_cli_closes_the_run_when_the_help_is_in_another_statement_than_done_or_block(repo, tmp_path, command, text):
    path = transcript(tmp_path, *approve_rows(), ask("q1"), *finish("d1", command, text), ask("q2"))
    assert counts_of(anomalies(repo, path))["承認後に人へ問い"] == 1


# --- 評価役の 3 巡目の指摘: 控えを取り消すのは、autopilot.py の done・block の使い方の行だけ（#207） ---

TOP_USAGE = "usage: autopilot.py [-h]\n                    {init,done,status,approve,block,anomalies} ..."
GREP_USAGE = "usage: grep [-abcdDEFGHhIiJLlMmnOopqRSsUVvwXxZz] [-A num] [-B num] [-C[num]]"


@pytest.mark.parametrize("command, text, asks", [
    # 出力を切った done の後ろの文で、autopilot.py のトップレベルの help を見る（done の行は tail で切れている）
    ('python3 "$P/autopilot.py" done docs/specs/x | tail -5; python3 "$P/autopilot.py" --help 2>&1 | head -30',
     f"  R1: pass\n  R2: pass\nPR: #1\n次: マージ\n\n{TOP_USAGE}", 1),
    # 出力を切った block の後ろの文で、別の道具の help を見る
    ("python3 $A block $D --req R1 --reason x --evidence y 2>&1 | tail -1; grep --help", f"  R1: x\n{GREP_USAGE}", 1),
    # 改行で続けた block の help は、block の使い方の行で取り消す
    ("python3 $A block \\\n  --help", "usage: autopilot.py block [-h] --req REQ --reason REASON --evidence EVIDENCE\n                          dir", 2),
    # 使い方を誤った done は、後ろの文が別の道具の usage を出しても、done の使い方の行で取り消す
    ("python3 $A done 2>&1; grep --help",
     f"usage: autopilot.py done [-h] dir\nautopilot.py done: error: the following arguments are required: dir\n{GREP_USAGE}", 2),
])
def test_cli_cancels_the_close_only_at_the_usage_line_of_autopilot_done_or_block(repo, tmp_path, command, text, asks):
    path = transcript(tmp_path, *approve_rows(), ask("q1"), *finish("d1", command, text), ask("q2"))
    assert counts_of(anomalies(repo, path))["承認後に人へ問い"] == asks


# --- 評価役の 4 巡目の指摘: 同じ Bash の help の文が出した使い方の行の分は、控えの取り消しに数えない（#207） ---

DONE_HELP = "usage: autopilot.py done [-h] dir\n\npositional arguments:\n  dir"
BLOCK_HELP = "usage: autopilot.py block [-h] --req REQ --reason REASON --evidence EVIDENCE\n                          [--no-rollback NO_ROLLBACK] [--outside]"


@pytest.mark.parametrize("command, text, asks", [
    # 出力を切った done の後ろの文で、done の help を見る（done の行は tail で切れている）
    ('python3 "$P/autopilot.py" done docs/specs/x | tail -5; python3 "$P/autopilot.py" done --help',
     f"  R1: pass\n  R2: pass\nPR: #1\n次: マージ\n\n{DONE_HELP}", 1),
    # 先に done の help を見てから、出力を切った done を回す
    ('python3 "$A" done --help | head -3; python3 "$A" done $D | tail -5', f"{DONE_HELP}\n  R1: pass\nPR: #1\n次: マージ", 1),
    # 手元の実物 1 件の並び: block の help の後の block が --req 抜けで使い方を誤る（使い方の行が help の文の数より多い）
    ('python3 "$A" block --help | head -2; python3 "$A" block $D --reason x --evidence y', f"{BLOCK_HELP}\n{USAGE}", 2),
])
def test_cli_cancels_the_close_only_at_more_usage_lines_than_the_help_statements(repo, tmp_path, command, text, asks):
    path = transcript(tmp_path, *approve_rows(), ask("q1"), *finish("d1", command, text), ask("q2"))
    assert counts_of(anomalies(repo, path))["承認後に人へ問い"] == asks


# --- 評価役の承認し直しの後の 1 巡目の指摘: 窓を閉じても、走っている agent の間の人の発言は問いに数えない（#207） ---

@pytest.mark.parametrize("again", [
    approve_again("ap2"),
    [tool("Bash", {"command": 'python3 "$P/autopilot.py" approve docs/specs/x --by OK'}, tid="ap2"), result("ap2", "approved: 予算 30 分。ここから自走する")],
], ids=["次の spec の承認", "同じ spec の承認し直し"])
def test_cli_does_not_count_the_human_while_an_agent_launched_before_the_next_approve_still_runs(repo, tmp_path, again):
    path = transcript(tmp_path, *approve_rows(), *launched_as("g1", True), reply("実装役が進めています"), *again,
                      reply("承認を受けて続けます"), say("並列で進めて"))
    agent_rows(path, "a1", 0)
    assert counts_of(anomalies(repo, path))["承認後に人へ問い"] == 0


def test_cli_counts_the_human_after_the_approve_when_the_agent_launched_before_it_has_already_ended(repo, tmp_path):
    path = transcript(tmp_path, *approve_rows(), *launched_as("g1", True), reply("実装役が進めています"), *approve_again("ap2"),
                      reply("承認を受けて続けます"), say("並列で進めて"))
    agent_rows(path, "a1", 3600)
    assert counts_of(anomalies(repo, path))["承認後に人へ問い"] == 1
