"""人への問いの形を Stop hook が守らせること（cna-5 の R1）を、入口（init・Stop hook の CLI）から確かめる。
押し返しの本文は hook が出した reason をそのまま transcript に写す（Stop hook の押し返しの行の形）。"""
import json
import sys
from pathlib import Path

import pytest

from test_autopilot import approved, repo, run, stop_hook  # noqa: F401
from test_watch import home

PLUGIN = Path(__file__).resolve().parents[1]
for sub in ("hooks", "scripts"):
    sys.path.insert(0, str(PLUGIN / sub))  # stop.decide を直に呼ぶ
from stop import QUESTION_KINDS  # noqa: E402

GOOD = (
    "背景: spec の草案を示したら、人が文言を直すよう返したので、直した版で承認してよいか確かめたい。\n"
    "問いの種類: 目的を変える決定\n"
    "推奨: 直した版で承認する。\n"
    "この草案で承認してよいですか？"
)
ASK = "この草案で承認してよいですか？"


def human_row():
    return {"type": "user", "origin": {"kind": "human"}, "message": {"role": "user", "content": "目的 OK"}}


def feedback_row(reason):
    return {"type": "user", "isMeta": True, "message": {"role": "user", "content": "Stop hook feedback:\n" + reason}}


def write_transcript(tmp_path, *rows):
    path = tmp_path / "main.jsonl"
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return path


def stop(repo, tmp_path, *rows, session="s1", active=False, transcript=None):
    """transcript に rows を置いて Stop hook を 1 回回し、出力の JSON（出なければ {}）を返す。"""
    path = transcript or write_transcript(tmp_path, *rows)
    r = stop_hook(repo, {"session_id": session, "transcript_path": str(path), "stop_hook_active": active})
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout) if r.stdout.strip() else {}


def reply(text):
    return {"type": "assistant", "message": {"role": "assistant", "stop_reason": "end_turn",
                                              "content": [{"type": "text", "text": text}]}}


def record(session="s1", paths=()):
    f = home() / "sessions" / f"{session}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(list(paths)), encoding="utf-8")


def evidence_launch():
    """反証探し役を前景で起動した行。推奨か問いの返事の反証探しの求め（test_counter_evidence.py）を、問いの形の検査から外す。"""
    return {"type": "assistant", "message": {"role": "assistant", "stop_reason": "tool_use", "content": [
        {"type": "tool_use", "id": "toolu_ce", "name": "Agent",
         "input": {"subagent_type": "spec-autopilot:counter-evidence", "prompt": "x", "run_in_background": False}}]}}


def asked(repo, tmp_path, text, *pushes, active=False):
    return stop(repo, tmp_path, human_row(), evidence_launch(), reply(text), *[feedback_row(p) for p in pushes], active=active)


def blocked(out):
    return out.get("decision") == "block"


@pytest.fixture
def recorded_session(repo):
    """このセッションが spec を扱った後（記録の並びは空）。"""
    record()


# --- 対象のセッション（記録のファイル）---

def test_init_creates_an_empty_session_record_and_does_not_add_the_draft(repo):
    assert run(repo, "init", "game").returncode == 0
    assert json.loads((home() / "sessions" / "s1.json").read_text(encoding="utf-8")) == []


def test_init_keeps_an_existing_session_record_as_it_is(repo):
    record(paths=["/x/docs/specs/2026-01-01-a"])
    assert run(repo, "init", "game").returncode == 0
    assert json.loads((home() / "sessions" / "s1.json").read_text(encoding="utf-8")) == ["/x/docs/specs/2026-01-01-a"]


def test_init_without_a_session_id_creates_no_record_and_succeeds(repo):
    assert run(repo, "init", "game", session=None).returncode == 0
    assert not (home() / "sessions").exists()


def test_stop_blocks_a_question_without_the_three_lines_in_a_discovery_only_session(repo, tmp_path):
    run(repo, "init", "game")
    out = asked(repo, tmp_path, ASK)
    assert blocked(out) and ASK in out["reason"]


def test_stop_blocks_a_question_without_the_three_lines_after_the_record_was_emptied(repo, tmp_path, recorded_session):
    assert blocked(asked(repo, tmp_path, ASK))


def test_stop_lets_a_question_go_in_a_session_without_a_record_file(repo, tmp_path):
    assert not blocked(asked(repo, tmp_path, ASK))


# --- 問いの形 ---

def test_stop_lets_a_question_with_the_three_lines_and_one_question_line_go(repo, tmp_path, recorded_session):
    assert not blocked(asked(repo, tmp_path, GOOD))


def test_stop_lets_a_question_in_closing_brackets_with_the_three_lines_go(repo, tmp_path, recorded_session):
    assert not blocked(asked(repo, tmp_path, GOOD.replace(ASK, "（" + ASK + "）")))


@pytest.mark.parametrize("kind", QUESTION_KINDS)
def test_stop_accepts_each_of_the_question_kinds(repo, tmp_path, recorded_session, kind):
    assert not blocked(asked(repo, tmp_path, GOOD.replace("目的を変える決定", kind)))


def test_stop_blocks_and_quotes_the_question_line_and_says_to_go_on_without_asking(repo, tmp_path, recorded_session):
    out = asked(repo, tmp_path, "前置き\n" + ASK)
    assert blocked(out) and ASK in out["reason"] and "問わずに進" in out["reason"]


@pytest.mark.parametrize("name, text", [
    ("two_question_lines", GOOD + "\nそれとも別の案にしますか？"),
    ("kind_outside_the_question_kinds", GOOD.replace("目的を変える決定", "戻せる作業の確認")),
    ("kind_line_missing", "\n".join(x for x in GOOD.split("\n") if not x.startswith("問いの種類:"))),
    ("two_kind_lines", GOOD + "\n問いの種類: 操作の許可"),
    ("background_line_missing", "\n".join(x for x in GOOD.split("\n") if not x.startswith("背景:"))),
    ("recommendation_line_missing", "\n".join(x for x in GOOD.split("\n") if not x.startswith("推奨:"))),
    ("question_in_strong_marks", "**この草案で承認してよいですか？**"),
])
def test_stop_blocks_a_question_that_breaks_the_shape(repo, tmp_path, recorded_session, name, text):
    assert blocked(asked(repo, tmp_path, text)), name


@pytest.mark.parametrize("name, text", [
    ("report_without_a_question", "実装を終えた。テストは通った。"),
    ("half_width_question_mark", "この草案で承認してよいですか?"),
    ("question_only_in_a_code_block", "結果:\n```\nwhy？\n```\n終わり。"),
    ("question_only_in_a_quote", "人の発言:\n> 本当に OK ですか？\n以上。"),
    ("question_only_in_a_table_row", "| 項目 | 内容 |\n|---|---|\n| 問い | これでよいですか？ |\n以上。"),
    ("indented_quote_and_table", "  > 引用の問い？\n  | 表の問い？ |\n以上。"),
])
def test_stop_lets_a_report_without_a_question_line_go(repo, tmp_path, recorded_session, name, text):
    assert not blocked(asked(repo, tmp_path, text)), name


def test_stop_reads_only_the_last_assistant_text(repo, tmp_path, recorded_session):
    out = stop(repo, tmp_path, human_row(), reply(ASK), reply("答えを待たずに進めた。"))
    assert not blocked(out)


# --- 放す条件 ---

@pytest.mark.parametrize("pushed, blocks", [(0, True), (1, True), (2, False), (3, False)])
def test_stop_lets_go_after_the_same_reason_was_pushed_twice_in_a_row(repo, tmp_path, recorded_session, pushed, blocks):
    reason = asked(repo, tmp_path, ASK)["reason"]
    out = asked(repo, tmp_path, ASK, *[reason] * pushed, active=bool(pushed))
    assert blocked(out) == blocks, out


def test_stop_blocks_again_when_the_question_was_rewritten_and_the_reason_changed(repo, tmp_path, recorded_session):
    old = asked(repo, tmp_path, ASK)["reason"]
    assert not blocked(asked(repo, tmp_path, ASK, old, old, active=True))
    other = "別の言い方で、続けてよいですか？"
    new = asked(repo, tmp_path, other, old, old, active=True)
    assert blocked(new) and other in new["reason"]


def test_stop_lets_go_when_the_transcript_cannot_be_read(repo, tmp_path, recorded_session):
    out = stop(repo, tmp_path, transcript=tmp_path / "missing.jsonl")
    assert not blocked(out)


def test_a_bug_inside_the_question_check_is_not_swallowed_and_reaches_the_hook_main_handler(repo, tmp_path, recorded_session, monkeypatch):
    import autopilot
    import stop
    import transcript

    def boom(*_a, **_k):
        raise TypeError("boom")
    monkeypatch.setattr(transcript, "question_lines", boom)
    path = write_transcript(tmp_path, human_row(), reply(ASK))
    with pytest.raises(TypeError):
        stop.decide(autopilot, {"session_id": "s1", "transcript_path": str(path)})


def test_a_transcript_that_is_overdue_or_unreadable_in_the_question_check_still_lets_go(repo, tmp_path, recorded_session, monkeypatch):
    import autopilot
    import stop
    import transcript

    path = write_transcript(tmp_path, human_row(), reply(ASK))
    for err in (transcript.Overdue(), OSError("gone"), ValueError("bad")):
        def boom(*_a, _e=err, **_k):
            raise _e
        monkeypatch.setattr(transcript, "last_reply", boom)
        assert stop.decide(autopilot, {"session_id": "s1", "transcript_path": str(path)}) is None


# --- ほかの止める理由との順 ---

def test_stop_puts_the_check_reason_of_a_building_spec_before_the_question_shape(repo, tmp_path):
    d = approved(repo)
    out = asked(repo, tmp_path, ASK)
    assert blocked(out) and d.name in out["reason"] and ASK not in out["reason"]
