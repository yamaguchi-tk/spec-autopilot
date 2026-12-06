"""推奨か問いの返事の前に反証探し役を回させる Stop hook（counter-evidence-before-asking の R1・R2）と、反証探し役の定義（R3）を、
入口（Stop hook の CLI）と transcript の読み取りから確かめる。押し返しの本文は hook が出した reason をそのまま transcript に写す。"""
import json
import re
import sys
from pathlib import Path

import pytest

from test_autopilot import approved, repo, run, stop_hook  # noqa: F401
from test_goal_stop import feedback_row, goal_with_children, human_row, stop, write_transcript  # noqa: F401
from test_question_shape import ASK, GOOD, reply

PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLUGIN / "scripts"))
import transcript  # noqa: E402

REC = "推奨: 既存の関数を使う。"
AGENT = "spec-autopilot:counter-evidence"


def launch(agent=AGENT, background=False, name="Agent"):
    inp = {"subagent_type": agent, "prompt": "下書き: /tmp/draft.md 作業ディレクトリ: /work"}
    if background is not None:
        inp["run_in_background"] = background
    return {"type": "assistant", "message": {"role": "assistant", "stop_reason": "tool_use", "content": [
        {"type": "tool_use", "id": "toolu_ce", "name": name, "input": inp}]}}


def blocked(out):
    return out.get("decision") == "block"


def asks_for_evidence(out):
    return blocked(out) and AGENT in out["reason"] and "前景" in out["reason"]


def record(session="s1"):
    from test_watch import home
    f = home() / "sessions" / f"{session}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("[]", encoding="utf-8")


# --- R1: 推奨か問いの返事の前に反証探し役を回させる ---

@pytest.mark.parametrize("text", [REC, "この方針で進めてよいですか？", "次の案を推奨する。"])
def test_stop_demands_counter_evidence_for_a_recommendation_or_a_question_in_a_session_without_a_record(repo, tmp_path, text):
    out = stop(repo, tmp_path, human_row(), reply(text))
    assert asks_for_evidence(out), out


def test_stop_demands_counter_evidence_for_a_well_shaped_question_in_a_recorded_session(repo, tmp_path):
    record()
    assert asks_for_evidence(stop(repo, tmp_path, human_row(), reply(GOOD)))


def test_stop_does_not_demand_counter_evidence_for_a_report_without_a_recommendation_or_a_question_line(repo, tmp_path):
    assert not blocked(stop(repo, tmp_path, human_row(), reply("実装を終えた。テストは通った。")))
    assert not blocked(stop(repo, tmp_path, human_row(), reply("この方針でよいですか?")))  # 半角は問いの行でない


def test_stop_demand_says_to_write_the_draft_outside_the_worktree_and_to_show_the_reply_again(repo, tmp_path):
    reason = stop(repo, tmp_path, human_row(), reply(REC))["reason"]
    assert "作業ディレクトリ" in reason and "下書き" in reason and "示し直" in reason and "反証が無ければ" in reason


# --- R2: 止めない場合 ---

@pytest.mark.parametrize("name", ["Agent", "Task"])
def test_stop_lets_a_reply_go_after_a_foreground_launch_of_counter_evidence(repo, tmp_path, name):
    rows = (human_row(), launch(name=name), reply(REC))
    assert not blocked(stop(repo, tmp_path, *rows))
    assert not blocked(stop(repo, tmp_path, human_row(), launch(background=None), reply(REC)))  # 前景を明示しなくても前景
    assert not blocked(stop(repo, tmp_path, human_row(), launch(agent="counter-evidence", background="false"), reply(REC)))


@pytest.mark.parametrize("background", [True, "true"])
def test_stop_still_demands_counter_evidence_after_a_background_launch(repo, tmp_path, background):
    assert asks_for_evidence(stop(repo, tmp_path, human_row(), launch(background=background), reply(REC)))


def test_stop_still_demands_counter_evidence_after_a_launch_of_another_agent_or_before_the_last_human_turn(repo, tmp_path):
    assert asks_for_evidence(stop(repo, tmp_path, human_row(), launch(agent="spec-autopilot:advice-checker"), reply(REC)))
    assert asks_for_evidence(stop(repo, tmp_path, human_row(), launch(), reply(REC), human_row(), reply(REC)))


@pytest.mark.parametrize("pushed, blocks", [(0, True), (1, True), (2, False), (3, False)])
def test_stop_lets_go_after_the_same_demand_was_pushed_twice_in_a_row(repo, tmp_path, pushed, blocks):
    reason = stop(repo, tmp_path, human_row(), reply(REC))["reason"]
    rows = (human_row(), reply(REC), *[feedback_row(reason)] * pushed)
    assert blocked(stop(repo, tmp_path, *rows, active=bool(pushed))) == blocks


def test_stop_lets_go_when_the_transcript_cannot_be_read(repo, tmp_path):
    out = stop(repo, tmp_path, transcript=tmp_path / "missing.jsonl")
    assert not blocked(out)


def test_stop_pushes_the_question_shape_first_and_without_the_counter_evidence_demand(repo, tmp_path):
    record()
    out = stop(repo, tmp_path, human_row(), reply(ASK))
    assert blocked(out) and "問いの形" in out["reason"] and AGENT not in out["reason"]


def test_stop_keeps_the_other_reason_for_a_reply_with_a_recommendation(repo, tmp_path):
    goal_with_children(repo, ("c1", "R1", "done"), ("c2", "R2", "discovery"))
    out = stop(repo, tmp_path, human_row(), reply(REC))
    assert blocked(out) and "lineup.py next" in out["reason"] and AGENT not in out["reason"]


# --- transcript.counter_evidence_ran ---

def ran(tmp_path, *rows):
    return transcript.counter_evidence_ran(write_transcript(tmp_path, *rows))


def test_counter_evidence_ran_reads_only_the_launches_after_the_last_human_turn(tmp_path):
    assert ran(tmp_path, human_row(), launch(), reply(REC))
    assert not ran(tmp_path, launch(), human_row(), reply(REC))
    assert not ran(tmp_path, human_row(), launch(background=True), reply(REC))
    assert not ran(tmp_path, human_row(), feedback_row("x"), reply(REC))


@pytest.mark.parametrize("text", ["調べた。この API は非推奨になっている。移行は済んでいる。", "非推奨の関数を消した。"])
def test_stop_does_not_demand_counter_evidence_when_the_only_recommend_word_is_inside_deprecated(repo, tmp_path, text):
    assert not blocked(stop(repo, tmp_path, human_row(), reply(text)))


@pytest.mark.parametrize("text", ["推奨は既存の関数を使うこと。", "既存の関数を使う（推奨）。", "非推奨の関数は消す。推奨: 新しい関数を使う。"])
def test_stop_still_demands_counter_evidence_for_recommend_forms_other_than_deprecated(repo, tmp_path, text):
    assert asks_for_evidence(stop(repo, tmp_path, human_row(), reply(text)))


@pytest.mark.parametrize("text", [
    "「非推奨」の中の「推奨」は数えない。",
    "`推奨:` の説明を直した。",
    "```\n推奨: 既存の関数を使う\n```\nテストは通った。",
    "『推奨』の語を引いた。",
    "「外「推奨」内」の入れ子だけ。",
])
def test_stop_does_not_demand_counter_evidence_when_every_recommend_word_is_inside_quotes_or_code(repo, tmp_path, text):
    assert not blocked(stop(repo, tmp_path, human_row(), reply(text)))


@pytest.mark.parametrize("text", [
    "「推奨」と書いた。推奨は既存の関数を使うこと。",
    "推奨は既存の関数を使うこと。`推奨:` は説明。",
    "「閉じていない括弧の推奨は既存の関数。",
    "「1 行目だけ開く\n推奨は既存の関数を使うこと。」",
    "`閉じていない推奨: 既存の関数",
    "```\n閉じていないブロック\n推奨: 既存の関数を使う",
    "「推奨」の語の扱いはこれでよいですか？",
])
def test_stop_still_demands_counter_evidence_when_a_recommend_word_or_a_question_is_outside_quotes_and_code(repo, tmp_path, text):
    assert asks_for_evidence(stop(repo, tmp_path, human_row(), reply(text)))


def test_counter_evidence_ran_compares_the_name_after_the_last_colon(tmp_path):
    assert ran(tmp_path, human_row(), launch(agent="other-plugin:counter-evidence"))
    assert not ran(tmp_path, human_row(), launch(agent="spec-autopilot:counter-evidence-x"))


# --- R3: 反証探し役の定義 ---

AGENT_MD = (PLUGIN / "agents" / "counter-evidence.md").read_text(encoding="utf-8")
FRONT = dict(re.findall(r"^(\w+): (.*)$", AGENT_MD.split("---")[1], re.M))


def test_counter_evidence_agent_is_pinned_to_opus_medium_with_read_only_tools_and_bash_for_gh():
    assert (FRONT["name"], FRONT["model"], FRONT["effort"], FRONT["tools"]) == ("counter-evidence", "opus", "medium", "Read, Grep, Glob, Bash")
