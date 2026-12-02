"""検証役の「確かめられない」が spec の未確認の前提と同じ点を指すとき、approve が数えず、朝の報告に並べる（cna-4 の R1）。
検証役の記録は fixture で置く。入口（autopilot.py approve --by-advisor・light.py approve・overnight.py report）から通す。"""
import json
import os
import re
import subprocess
import sys
import time

import pytest

from test_advisor_approval import OK_ADVISOR, PREFIX, subagent_ran  # noqa: F401
from test_autopilot import EXISTING_SECTIONS, GOOD_SPEC, NEW_PREMISES, PLUGIN, existing_repo, init_spec, repo, run, state, user_says  # noqa: F401
from test_goal_child import parent_goal, queue_by_advisor
from test_light import light

OVERNIGHT = PLUGIN / "scripts" / "overnight.py"
sys.path.insert(0, str(PLUGIN / "scripts"))
import advisor_approval  # noqa: E402

BOARD = "列を消す処理は clearLines だけにある"  # 未確認・path あり（src/board.js:1）
STORE = "保存先の形式は旧版と同じ"  # 未確認・path なし（未確認の行に legacy.json）
WIDTH = "盤面の幅は 10 列"  # path あり・未確認の行なし
PREMISES = f"""## 前提
- 目的に届く: 列が消えれば、遊ぶ人は詰まらない
- 運用: なし（手元で遊ぶだけで、配る手順が無い）
- 普通のやり方: 落ち物のゲームは、そろった列を消して上を詰める
- 過去: なし（git log -- src/board.js に関係する変更が無い）
- 前提: {BOARD}
  - path: src/board.js:1
  - 未確認: 呼び出し元を全部は探せていない
- 前提: {STORE}
  - 未確認: legacy.json の形式を読めていない
- 前提: {WIDTH}
  - path: src/game.js:1

"""
CLAIM_BOARD = f"列の消去: 確かめられない — src/board.js:1 を読んだが呼び出し元を探し切れていない（spec の未確認: {BOARD}）"
CLAIM_STORE = f"保存先: 確かめられない — legacy.json を探したが無い（spec の未確認: {STORE}）"
CLAIM_WIDTH = f"幅: 確かめられない — src/game.js:1 を読んだ（spec の未確認: {WIDTH}）"
CLAIM_NONE = "列の消去: 確かめられない — src/board.js:1 を読んだが呼び出し元を探し切れていない"
CLAIM_UNKNOWN = "列の消去: 確かめられない — src/board.js:1 を読んだ（spec の未確認: 前提の行に無い文）"
CLAIM_OTHER_FILE = f"列の消去: 確かめられない — src/game.js:40 を読んだ（spec の未確認: {BOARD}）"
CLAIM_BOARD_2 = f"盤面の消去: 確かめられない — src/board.js:1 を別の面から読んだ（spec の未確認: {BOARD}）"


def verdict(unverified, *claims):
    return (f"判定: 反証なし（確かめられない {unverified} / {len(claims) + 1}）\n主張ごとの結果:\n- 件数: 成り立つ — spec.md:3\n"
            + "".join(f"- {c}\n" for c in claims))


def premise_spec(repo, premises=PREMISES, parent=None, size="M"):
    """既存の repo の、前提の節を premises にした spec（人が承認する前）。"""
    existing_repo(repo)
    d = init_spec(repo)
    extra = f"\n- 親 spec: {parent.name}\n- 親の要件: R1、R2" if parent else ""
    (d / "spec.md").write_text(GOOD_SPEC.replace(NEW_PREMISES, premises).replace("- 大きさ: S", f"- 大きさ: {size}" + extra) + EXISTING_SECTIONS, encoding="utf-8")
    time.sleep(0.02)
    return d


def blocked_premise_spec(repo, premises=PREMISES):
    """人が承認した spec が block し、spec.md を直した後（相談役の承認し直しが要る）。"""
    d = premise_spec(repo, premises)
    user_says(repo)
    assert run(repo, "approve", str(d), "--by", "OK").returncode == 0
    assert run(repo, "block", str(d), "--req", "R1", "--reason", "前提の取り違え", "--evidence", "x").returncode == 0
    time.sleep(0.02)
    (d / "spec.md").write_text((d / "spec.md").read_text(encoding="utf-8") + "\n", encoding="utf-8")
    time.sleep(0.02)
    return d


def reapprove(repo, d, checker):
    subagent_ran("fable-advisor", OK_ADVISOR, asked=d)
    subagent_ran("advice-checker", checker, asked=d)
    return run(repo, "approve", str(d), "--by", "前提を直した", "--by-advisor")


def excused_of(d):
    return state(d).get("excused_unverified")


def test_reapproval_does_not_count_an_unverified_claim_that_cites_an_unverified_premise_with_the_same_path(repo):
    d = blocked_premise_spec(repo)
    r = reapprove(repo, d, verdict(1, CLAIM_BOARD))
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(d)["phase"] == "building" and state(d)["approved_by"] == PREFIX + "前提を直した"
    [e] = excused_of(d)
    assert CLAIM_BOARD in e["claim"] and BOARD in e["premise"]


def test_reapproval_does_not_count_an_unverified_claim_whose_file_name_is_a_word_in_the_unverified_line_of_a_premise_without_path(repo):
    d = blocked_premise_spec(repo)
    r = reapprove(repo, d, verdict(1, CLAIM_STORE))
    assert r.returncode == 0, r.stdout + r.stderr
    [e] = excused_of(d)
    assert CLAIM_STORE in e["claim"] and STORE in e["premise"]


@pytest.mark.parametrize("name, checker", [
    ("前提を引かない", verdict(1, CLAIM_NONE)),
    ("spec に無い前提を引く", verdict(1, CLAIM_UNKNOWN)),
    ("未確認の前提を引くが根拠が重ならない", verdict(1, CLAIM_OTHER_FILE)),
    ("未確認の行を持たない前提を引く", verdict(1, CLAIM_WIDTH)),
    ("同じ前提を 2 件が引く", verdict(2, CLAIM_BOARD, CLAIM_BOARD_2)),
    ("判定の行の数が確かめられないの行より多い", verdict(2, CLAIM_BOARD)),
    ("判定の行の数が確かめられないの行より少ない", verdict(1, CLAIM_BOARD, CLAIM_STORE)),
])
def test_reapproval_still_counts_an_unverified_claim_that_does_not_meet_every_condition(repo, name, checker):
    d = blocked_premise_spec(repo)
    r = reapprove(repo, d, checker)
    assert r.returncode == 1 and r.stdout.startswith("ERROR") and "確かめられない" in r.stdout, r.stdout + r.stderr
    assert state(d)["phase"] == "blocked" and "excused_unverified" not in state(d)


def test_child_approval_records_the_excused_claim_in_state_json(repo):
    parent = parent_goal(repo)  # 親は、既存の code の無い repo で承認する
    d = premise_spec(repo, parent=parent)
    subagent_ran("fable-advisor", OK_ADVISOR, asked=d)
    subagent_ran("advice-checker", verdict(1, CLAIM_BOARD), asked=d)
    r = queue_by_advisor(repo, d)
    assert r.returncode == 0, r.stdout + r.stderr
    assert state(d)["phase"] == "queued"
    [e] = excused_of(d)
    assert CLAIM_BOARD in e["claim"] and BOARD in e["premise"]


def test_light_m_approve_still_returns_a_spec_with_an_unverified_premise_to_a_human(repo):
    d = init_spec(repo)
    text = GOOD_SPEC.replace("- 大きさ: S", "- 大きさ: M").replace("- 前提: なし（新しく作るので、頼る既存の振る舞いが無い）", f"- 前提: {STORE}\n  - 未確認: legacy.json の形式を読めていない")
    (d / "spec.md").write_text(text, encoding="utf-8")
    time.sleep(0.02)
    subagent_ran("fable-advisor", OK_ADVISOR, asked=d)
    subagent_ran("advice-checker", verdict(1, CLAIM_STORE), asked=d)
    r = light(repo, "approve", str(d), "--source", "依頼文")
    assert r.returncode == 1 and "未確認" in r.stdout and state(d)["phase"] == "discovery", r.stdout + r.stderr


def test_morning_report_lists_the_excused_claim_with_the_premise_line(repo):
    d = premise_spec(repo)
    user_says(repo)
    assert run(repo, "approve", str(d), "--by", "OK").returncode == 0
    s = state(d)
    s["excused_unverified"] = [{"claim": f"- {CLAIM_BOARD}", "premise": f"- 前提: {BOARD}"}]
    (d / "state.json").write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
    r = subprocess.run([sys.executable, str(OVERNIGHT), "report", str(d)], cwd=repo, capture_output=True, text=True, env={**os.environ, "CLAUDE_CODE_SESSION_ID": "s1"})
    line = next((x for x in r.stdout.splitlines() if x.startswith("未確認の前提で数えなかった確かめられない: ")), None)
    assert line and CLAIM_BOARD in line and "（前提: " in line and BOARD in line, r.stdout + r.stderr


def block_and_touch(repo, d):
    assert run(repo, "block", str(d), "--req", "R1", "--reason", "別の取り違え", "--evidence", "y").returncode == 0
    time.sleep(0.02)
    (d / "spec.md").write_text((d / "spec.md").read_text(encoding="utf-8") + "\n", encoding="utf-8")
    time.sleep(0.02)


def test_excused_claim_from_an_earlier_approval_stays_after_a_later_reapproval_with_no_excused_claim(repo):
    d = blocked_premise_spec(repo)
    assert reapprove(repo, d, verdict(1, CLAIM_BOARD)).returncode == 0
    block_and_touch(repo, d)
    r = reapprove(repo, d, verdict(0))
    assert r.returncode == 0, r.stdout + r.stderr
    [e] = excused_of(d)
    assert CLAIM_BOARD in e["claim"] and BOARD in e["premise"]


def test_excused_claims_of_two_approvals_are_both_kept_and_the_same_claim_and_premise_is_kept_once(repo):
    d = blocked_premise_spec(repo)
    assert reapprove(repo, d, verdict(1, CLAIM_BOARD)).returncode == 0
    block_and_touch(repo, d)
    assert reapprove(repo, d, verdict(1, CLAIM_STORE)).returncode == 0
    block_and_touch(repo, d)
    assert reapprove(repo, d, verdict(1, CLAIM_BOARD)).returncode == 0
    got = excused_of(d)
    assert len(got) == 2 and CLAIM_BOARD in got[0]["claim"] and CLAIM_STORE in got[1]["claim"], got


def test_reply_verdict_reports_an_unreadable_spec_md_as_the_reason_not_as_a_wrong_verdict_form(tmp_path):
    errors, excused = advisor_approval.reply_verdict(advisor_approval.CHECKER, verdict(1, CLAIM_BOARD), tmp_path / "missing")
    assert excused == [] and len(errors) == 1 and "spec.md が読めない" in errors[0], errors


def test_child_queue_with_an_excused_claim_lists_it_with_the_premise_line_in_the_morning_report(repo):
    parent = parent_goal(repo)
    d = premise_spec(repo, parent=parent)
    subagent_ran("fable-advisor", OK_ADVISOR, asked=d)
    subagent_ran("advice-checker", verdict(1, CLAIM_BOARD), asked=d)
    r = queue_by_advisor(repo, d)
    assert r.returncode == 0, r.stdout + r.stderr
    r = subprocess.run([sys.executable, str(OVERNIGHT), "report", str(d)], cwd=repo, capture_output=True, text=True, env={**os.environ, "CLAUDE_CODE_SESSION_ID": "s1"})
    line = next((x for x in r.stdout.splitlines() if x.startswith("未確認の前提で数えなかった確かめられない: ")), None)
    assert line and CLAIM_BOARD in line and f"（前提: - 前提: {BOARD}" in line, r.stdout + r.stderr


def test_child_queue_refuses_when_the_verdict_count_and_the_unverified_lines_differ(repo):
    parent = parent_goal(repo)
    d = premise_spec(repo, parent=parent)
    subagent_ran("fable-advisor", OK_ADVISOR, asked=d)
    subagent_ran("advice-checker", verdict(2, CLAIM_BOARD), asked=d)
    r = queue_by_advisor(repo, d)
    assert r.returncode == 1 and r.stdout.startswith("ERROR") and "確かめられない" in r.stdout, r.stdout + r.stderr
    assert state(d)["phase"] == "discovery" and "excused_unverified" not in state(d)


@pytest.mark.parametrize("agent", ["advice-checker", "advice-checker-fable"])
def test_checker_definition_gives_the_unverified_quote_form_that_approve_reads(repo, agent):
    """検証役の定義の出力の節に書いた `（spec の未確認: <前提の行の原文>）` の形を、spec の前提の原文で埋めて確かめられないの行に添えると、approve が数えない（cna-7 の R1）。"""
    section = (PLUGIN / "agents" / f"{agent}.md").read_text(encoding="utf-8").split("\n## 出力", 1)[1]
    form = re.search(r"（spec の未確認: <前提の行の原文>）", section)
    assert form, f"{agent} の出力の節から `（spec の未確認: <前提の行の原文>）` の形が読み出せない"
    claim = "列の消去: 確かめられない — src/board.js:1 を読んだが呼び出し元を探し切れていない" + form.group(0).replace("<前提の行の原文>", BOARD)
    d = blocked_premise_spec(repo)
    r = reapprove(repo, d, verdict(1, claim))
    assert r.returncode == 0, r.stdout + r.stderr
    [e] = excused_of(d)
    assert claim in e["claim"] and BOARD in e["premise"]


IN_SENTENCE = "兄弟が src/board.js に列を消す処理を入れる"  # 未確認・前提の文に path が全体で出る・`path:` の行なし
IN_SENTENCE_PREMISES = PREMISES.replace(f"- 前提: {STORE}\n  - 未確認: legacy.json の形式を読めていない", f"- 前提: {IN_SENTENCE}\n  - 未確認: 先に着手する兄弟がまだ入れていない")


@pytest.mark.parametrize("written,accepted", [("board.js", False), ("src/board.js", True)], ids=["basename_only_is_not_excused", "whole_path_is_excused"])
@pytest.mark.parametrize("agent", ["advice-checker", "advice-checker-fable"])
def test_checker_definition_example_line_with_the_path_written_whole_is_excused_and_basename_only_is_not(repo, agent, written, accepted):
    """定義の例の 1 行（`—` の後ろに path、末尾に引用）を、前提の文の全体の path に替えると approve が除き、basename だけに替えると除かない（cna-7 の R1）。"""
    section = (PLUGIN / "agents" / f"{agent}.md").read_text(encoding="utf-8").split("\n## 出力", 1)[1]
    [example] = re.findall(r"`- ([^`\n]*確かめられない — [^`\n]*（spec の未確認: [^`\n]*）)`", section)
    head = example.split("—", 1)[0]
    claim = f"{head}— {written} を読んだ（spec の未確認: {IN_SENTENCE}）"
    d = blocked_premise_spec(repo, IN_SENTENCE_PREMISES)
    r = reapprove(repo, d, verdict(1, claim))
    if accepted:
        assert r.returncode == 0, r.stdout + r.stderr
        [e] = excused_of(d)
        assert claim in e["claim"] and IN_SENTENCE in e["premise"]
    else:
        assert r.returncode == 1 and "確かめられない" in r.stdout, r.stdout + r.stderr
