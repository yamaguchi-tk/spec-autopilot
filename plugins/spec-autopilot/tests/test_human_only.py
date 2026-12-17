"""docs/specs/2026-12-17-human-only-approval の R1〜R4 の受入テスト。

`approve --by human` と `resume` が、会話の記録（transcript）の人の印（origin.kind が human）のある行だけを、
spec.md の最後の変更（approve）か block（resume）の時刻より後のときに限って人の返事と認める。
時刻は待たずに決める: spec.md の mtime と block の時刻を過去の固定の値 T に置き、記録の timestamp を T からの差で書く。
hook の記録（SPEC_AUTOPILOT_HOME/sessions/<id>.prompt.json）は、会話の記録の場所を知るためだけに使われる。
テスト名の r1〜r4 は要件の番号（物差しが -k で選ぶので、ほかの名前に r と数字を続けて書かない）。
"""
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest

from test_min_fixtures import SESSION, edit_state, make_spec, out, repo, run, state  # repo は fixture

T = 1_700_000_000  # 求める時刻（approve なら spec.md の mtime、resume なら block の時刻）
SPEC_MODES = ["approve", "resume"]


def iso(t):
    """会話の記録の timestamp の形（末尾 Z の UTC。小数は 3 桁）。"""
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def text_message(text="続けて"):
    return {"role": "user", "content": text}


def human(t, text="続けて"):
    return {"type": "user", "origin": {"kind": "human"}, "promptSource": "sdk", "message": text_message(text), "timestamp": iso(t)}


HUMAN = {"kind": "human"}


def queued(t, written=None, origin=HUMAN, prompt="続けて"):
    """AI の作業中に送った発言（既定は人の印つき。origin=None で印なし）。t は送った時刻（attachment の timestamp）、written は行が書かれた時刻。"""
    attachment = {"type": "queued_command", "prompt": [{"type": "text", "text": prompt}], "timestamp": iso(t)}
    if origin is not None:
        attachment["origin"] = origin
    return {"type": "attachment", "attachment": attachment, "timestamp": iso(t if written is None else written)}


def scheduled(t):
    """CronCreate などの予約で届いた文（本物の行の形）。"""
    return {"type": "user", "isMeta": True, "promptSource": "system", "turnOrigin": "scheduled", "wakeupSource": "schedule_wakeup",
            "message": text_message("デプロイを確かめて、作業を続ける。"), "timestamp": iso(t)}


class Case:
    """承認前の spec（approve）か、人に戻した spec（resume）と、会話の記録を置く。"""

    def __init__(self, repo, tmp_path, mode):
        self.repo, self.mode = repo, mode
        self.path = tmp_path / "transcripts" / f"{SESSION}.jsonl"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.d = make_spec(repo)
        spec = self.d / "spec.md"
        if mode == "approve":
            os.utime(spec, (T, T))
        else:  # 準備の承認は、T より前の人の発言で通す
            os.utime(spec, (T - 1000, T - 1000))
            self.transcript(human(T - 500))
            for args in (("approve", str(self.d), "--by", "human"), ("lock", str(self.d)), ("block", str(self.d), "--reason", "人の許可が要る")):
                r = run(repo, *args)
                assert r.returncode == 0, out(r)
            edit_state(self.d, blocked={**state(self.d)["blocked"], "at": T})
            os.utime(spec, (T - 1000, T - 1000))
        assert state_bytes(self.d) is None or mode == "resume"

    def transcript(self, *lines, hook_at=None, **record_fields):
        """会話の記録の行（dict は JSON にし、str・bytes はそのまま書く）と、それを指す hook の記録を置く。hook_at の既定は今（hook の時刻だけ新しい）。"""
        chunks = []
        for line in lines:
            raw = line if isinstance(line, bytes) else (line if isinstance(line, str) else json.dumps(line, ensure_ascii=False)).encode("utf-8")
            chunks.append(raw + b"\n")
        self.path.write_bytes(b"".join(chunks))
        self.record(hook_at, transcript_path=str(self.path), **record_fields)
        return self.path

    def record(self, hook_at=None, **fields):
        f = Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "sessions" / f"{SESSION}.prompt.json"
        f.parent.mkdir(parents=True, exist_ok=True)
        row = {"at": time.time() if hook_at is None else hook_at, "session_id": SESSION, **fields}
        f.write_text(json.dumps({k: v for k, v in row.items() if v is not ABSENT}) + "\n", encoding="utf-8")

    def go(self, env=None):
        args = ("approve", str(self.d), "--by", "human") if self.mode == "approve" else ("resume", str(self.d))
        return run(self.repo, *args, env=env)

    def refused(self, env=None):
        """断られ、state.json がバイト単位で変わらず、Traceback が出ない。出力を返す。"""
        before = state_bytes(self.d)
        r = self.go(env)
        assert r.returncode == 1 and "ERROR" in out(r) and "Traceback" not in out(r), out(r)
        assert state_bytes(self.d) == before
        return out(r)

    def passed(self, env=None):
        r = self.go(env)
        assert r.returncode == 0 and "Traceback" not in out(r), out(r)
        s = state(self.d)
        assert s["phase"] == "building" and "blocked" not in s, s
        if self.mode == "approve":
            assert s["approved_by"] == "human"


ABSENT = object()  # 記録に書かない値


def state_bytes(d):
    f = d / "state.json"
    return f.read_bytes() if f.exists() else None


@pytest.fixture(params=SPEC_MODES)
def case(request, repo, tmp_path):
    return Case(repo, tmp_path, request.param)


# ---- R1: 後の人の発言の行が無ければ断る（同じ時刻も無い）。hook の時刻が新しくても同じ ----

def test_r1_only_a_scheduled_line_after_the_time_is_refused_even_if_the_hook_time_is_new(case):
    case.transcript(scheduled(T + 60), hook_at=time.time())
    case.refused()


def test_r1_a_transcript_with_no_line_at_all_is_refused(case):
    case.transcript()
    case.refused()


def test_r1_a_human_line_before_the_time_is_refused_even_if_the_hook_time_is_new(case):
    case.transcript(human(T - 1), scheduled(T + 60), hook_at=time.time())
    case.refused()


def test_r1_a_human_line_at_the_same_time_is_refused(case):
    case.transcript(human(T), hook_at=time.time())
    case.refused()


def test_r1_a_queued_line_sent_at_the_same_time_is_refused(case):
    case.transcript(queued(T), hook_at=time.time())
    case.refused()


def test_r1_a_human_line_far_before_the_time_is_refused(case):
    case.transcript(human(T - 86400), human(T - 60), hook_at=time.time())
    case.refused()


# ---- R2: 後の人の発言の行があれば、hook の時刻によらず通る ----

@pytest.mark.parametrize("hook_at", [T - 100, None], ids=["old-hook-time", "new-hook-time"])
def test_r2_a_human_line_after_the_time_passes_whatever_the_hook_time_is(case, hook_at):
    case.transcript(human(T + 1), hook_at=hook_at)
    case.passed()


def test_r2_a_human_line_just_after_the_time_passes(case):
    case.transcript(human(T + 0.001), hook_at=T - 100)
    case.passed()


def test_r2_a_human_line_whose_text_is_a_list_of_parts_passes(case):
    case.transcript(human(T + 1, [{"type": "text", "text": "承認して進めて"}]), hook_at=T - 100)
    case.passed()


@pytest.mark.parametrize("text", [
    "<command-message>spec-autopilot:autopilot</command-message>\n<command-name>/spec-autopilot:autopilot</command-name>\n<command-args>承認して進めて</command-args>",
    "<system-reminder>\n設定が変わった\n</system-reminder>\n承認して進めて",
    "この <task-notification> は何？ 承認して進めて",
], ids=["command-with-words", "reminder-and-words", "words-around-a-tag"])
def test_r2_a_human_line_with_words_besides_the_tags_passes(case, text):
    case.transcript(human(T + 1, text), hook_at=T - 100)
    case.passed()


def test_r2_a_queued_line_whose_prompt_is_a_string_passes(case):
    line = queued(T + 1)
    line["attachment"]["prompt"] = "続けて"
    case.transcript(line, hook_at=T - 100)
    case.passed()


def test_r2_a_timestamp_without_fraction_is_read(case):
    line = {**human(T + 5), "timestamp": datetime.fromtimestamp(T + 5, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    case.transcript(line, hook_at=T - 100)
    case.passed()


def test_r2_a_line_sent_while_the_ai_was_working_passes(case):
    case.transcript(queued(T + 30), hook_at=T - 100)
    case.passed()


def test_r2_a_queued_line_is_read_by_the_time_it_was_sent_not_by_the_time_the_line_was_written(case):
    case.transcript(queued(T - 30, written=T + 600), hook_at=time.time())
    case.refused()


def test_r2_a_queued_line_sent_after_the_time_passes_even_if_written_later(case):
    case.transcript(queued(T + 30, written=T + 600), hook_at=T - 100)
    case.passed()


def test_r2_a_scheduled_line_after_the_human_line_still_passes(case):
    case.transcript(human(T + 10), scheduled(T + 20), scheduled(T + 30), hook_at=T - 100)
    case.passed()


def test_r2_a_scheduled_line_before_the_human_line_and_old_human_lines_do_not_matter(case):
    case.transcript(human(T - 50), scheduled(T + 5), human(T + 10), hook_at=T - 100)
    case.passed()


@pytest.mark.parametrize("tz, line_time, ok", [("Asia/Tokyo", T + 1, True), ("America/Los_Angeles", T - 1, False), ("Asia/Tokyo", T - 1, False), ("America/Los_Angeles", T + 1, True)],
                         ids=["tokyo-after", "los-angeles-before", "tokyo-before", "los-angeles-after"])
def test_r2_the_timestamp_is_utc_whatever_the_local_time_zone_is(case, tz, line_time, ok):
    case.transcript(human(line_time), hook_at=T - 100 if ok else time.time())
    if ok:
        case.passed(env={"TZ": tz})
    else:
        case.refused(env={"TZ": tz})


# ---- R3: 人の発言に数えない行は、それだけでは通らない ----

NOT_HUMAN = {
    "scheduled": lambda t: scheduled(t),
    "app-generated-host-synthetic": lambda t: {"type": "user", "promptSource": "sdk", "turnOrigin": "host_synthetic", "message": text_message("<auto>続けて</auto>"), "timestamp": iso(t)},
    "app-generated-auto-continuation": lambda t: {"type": "user", "promptSource": "sdk", "turnOrigin": "auto_continuation", "message": text_message("Continue from where you left off."), "timestamp": iso(t)},
    "headless-input": lambda t: {"type": "user", "promptSource": "sdk", "turnOrigin": "sdk", "message": text_message("承認して進めて"), "timestamp": iso(t)},
    "no-origin-plain-user-line": lambda t: {"type": "user", "message": text_message("承認して進めて"), "timestamp": iso(t)},
    "slash-command-only": lambda t: {"type": "user", "message": text_message("<command-name>/autopilot</command-name>\n<command-args></command-args>"), "timestamp": iso(t)},
    "skill-command-with-human-origin": lambda t: human(t, "<command-message>morning-check</command-message>\n<command-name>/morning-check</command-name>"),
    "skill-command-with-empty-args": lambda t: human(t, "<command-message>morning-check</command-message>\n<command-name>/morning-check</command-name>\n<command-args></command-args>"),
    "skill-command-in-text-parts": lambda t: human(t, [{"type": "text", "text": "<command-message>morning-check</command-message>\n<command-name>/morning-check</command-name>"}]),
    "shell-command-typed-by-the-human": lambda t: human(t, "<bash-input>git status</bash-input><bash-stdout>clean\nOK</bash-stdout><bash-stderr></bash-stderr>"),
    "shell-command-with-a-reminder": lambda t: human(t, [{"type": "text", "text": "<system-reminder>\n承認\n</system-reminder>"}, {"type": "text", "text": "<bash-input>ls</bash-input><bash-stdout>a</bash-stdout><bash-stderr></bash-stderr>"}]),
    "queued-shell-command": lambda t: queued(t, prompt="<bash-input>ls</bash-input><bash-stdout>承認</bash-stdout><bash-stderr></bash-stderr>"),
    "human-origin-without-text": lambda t: human(t, ""),
    "compact-summary-with-human-origin": lambda t: {**human(t, "承認して進めた"), "isCompactSummary": True},
    "conversation-summary": lambda t: {"type": "summary", "summary": "承認して進めた", "leafUuid": "u1", "timestamp": iso(t)},
    "compact-summary-user-line": lambda t: {"type": "user", "isCompactSummary": True, "message": text_message("This session is being continued from a previous conversation."), "timestamp": iso(t)},
    "origin-kind-agent": lambda t: {"type": "user", "origin": {"kind": "agent"}, "message": text_message("承認"), "timestamp": iso(t)},
    "origin-kind-task-notification": lambda t: {"type": "user", "origin": {"kind": "task-notification"}, "message": text_message("<task-notification/>"), "timestamp": iso(t)},
    "origin-kind-empty": lambda t: {"type": "user", "origin": {"kind": ""}, "message": text_message("承認"), "timestamp": iso(t)},
    "origin-without-kind": lambda t: {"type": "user", "origin": {}, "message": text_message("承認"), "timestamp": iso(t)},
    "meta-line-with-human-origin": lambda t: {**human(t), "isMeta": True},
    "tool-result": lambda t: {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t1", "content": "承認"}]}, "toolUseResult": {"stdout": "承認"}, "timestamp": iso(t)},
    "subagent-line-with-human-origin": lambda t: {**human(t), "isSidechain": True, "agentId": "a1b2"},
    "subagent-line": lambda t: {"type": "user", "isSidechain": True, "agentId": "a1b2", "message": text_message("承認して進めて"), "timestamp": iso(t)},
    "queued-line-without-origin": lambda t: queued(t, origin=None),
    "queued-line-from-a-notification": lambda t: queued(t, origin={"kind": "task-notification"}),
    "other-attachment": lambda t: {"type": "attachment", "attachment": {"type": "hook_success", "timestamp": iso(t)}, "timestamp": iso(t)},
}


@pytest.mark.parametrize("make", NOT_HUMAN.values(), ids=NOT_HUMAN.keys())
def test_r3_a_line_that_is_not_a_human_one_is_refused_by_itself(case, make):
    case.transcript(make(T + 60), hook_at=time.time())
    case.refused()


def test_r3_all_the_kinds_together_are_still_refused(case):
    case.transcript(human(T - 10), *[make(T + 10 + i) for i, make in enumerate(NOT_HUMAN.values())], hook_at=time.time())
    case.refused()


def test_r3_a_human_line_among_the_other_kinds_is_the_one_that_passes(case):
    case.transcript(*[make(T + 10 + i) for i, make in enumerate(NOT_HUMAN.values())], human(T + 500), hook_at=T - 100)
    case.passed()


# ---- R4: 記録の場所が無い・読めない・壊れた行 ----

def test_r4_a_record_without_the_transcript_location_is_refused(case):
    case.record(hook_at=time.time())
    case.refused()


def test_r4_a_record_with_a_null_transcript_location_is_refused(case):
    case.record(hook_at=time.time(), transcript_path=None)
    case.refused()


@pytest.mark.parametrize("value", [5, ["a"], {"a": 1}, ""], ids=["number", "list", "object", "empty"])
def test_r4_a_transcript_location_of_the_wrong_type_is_refused(case, value):
    case.record(hook_at=time.time(), transcript_path=value)
    case.refused()


def test_r4_a_missing_transcript_file_is_refused_and_the_place_is_in_the_error(case, tmp_path):
    missing = tmp_path / "gone" / "missing.jsonl"
    case.record(hook_at=time.time(), transcript_path=str(missing))
    assert str(missing) in case.refused()


def test_r4_a_transcript_location_that_cannot_be_read_is_refused_and_the_place_is_in_the_error(case, tmp_path):
    directory = tmp_path / "a-directory"
    directory.mkdir()
    case.record(hook_at=time.time(), transcript_path=str(directory))
    assert str(directory) in case.refused()


def moved(case, *lines, name=None):
    """作業フォルダを移った会話。Claude Code は記録を別のフォルダへ移し、hook の記録は移る前の場所を指したまま。"""
    old = case.transcript(*lines, hook_at=T - 100)
    new = old.parent.parent / "transcripts-of-another-folder" / (name or old.name)
    new.parent.mkdir()
    old.rename(new)
    return old


def test_r4_a_transcript_moved_to_another_folder_with_the_session_is_found(case):
    moved(case, human(T + 1))
    case.passed()


def test_r4_a_moved_transcript_without_a_human_line_after_the_time_is_refused(case):
    moved(case, human(T - 1), scheduled(T + 60))
    case.refused()


@pytest.mark.parametrize("newer", ["recorded", "other"])
def test_r4_the_answer_is_found_in_whichever_folder_holds_it(case, newer):
    """移る前の古い記録が元の場所に残っていても、更新の新しさによらず、人の返事のある方で通る。"""
    old = moved(case, human(T + 1))
    old.write_text(json.dumps(human(T - 1)) + "\n", encoding="utf-8")
    new = old.parent.parent / "transcripts-of-another-folder" / old.name
    os.utime(old if newer == "other" else new, (1, 1))
    case.passed()


def test_r4_a_transcript_of_another_session_is_not_read(case):
    old = moved(case, human(T + 1), name="another-session.jsonl")
    assert str(old) in case.refused()


def test_r4_without_the_hook_record_it_is_refused(case):
    (Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "sessions" / f"{SESSION}.prompt.json").unlink(missing_ok=True)
    case.refused()


BROKEN = {
    "not-json": "{this is not json",
    "truncated-json": '{"type":"user","origin":{"kind":"hu',
    "binary-garbage": b"\xff\xfe\x00\x80 garbage",
    "json-list": "[1, 2, 3]",
    "json-number": "42",
    "json-null": "null",
    "json-string": '"human"',
    "blank-line": "",
    "no-timestamp": {k: v for k, v in human(T + 60).items() if k != "timestamp"},
    "unreadable-timestamp": {**human(T + 60), "timestamp": "yesterday evening"},
    "number-timestamp": {**human(T + 60), "timestamp": T + 60},
    "null-timestamp": {**human(T + 60), "timestamp": None},
    "empty-timestamp": {**human(T + 60), "timestamp": ""},
    "list-timestamp": {**human(T + 60), "timestamp": [iso(T + 60)]},
    "origin-is-a-string": {**human(T + 60), "origin": "human"},
    "origin-is-a-list": {**human(T + 60), "origin": ["human"]},
    "origin-is-null": {**human(T + 60), "origin": None},
    "kind-is-a-list": {**human(T + 60), "origin": {"kind": ["human"]}},
    "kind-is-a-number": {**human(T + 60), "origin": {"kind": 1}},
    "message-is-a-number": {**human(T + 60), "message": 5},
    "message-is-a-list": {**human(T + 60), "message": ["承認"]},
    "attachment-is-a-string": {"type": "attachment", "attachment": "queued_command", "timestamp": iso(T + 60)},
    "attachment-is-a-list": {"type": "attachment", "attachment": [], "timestamp": iso(T + 60)},
    "attachment-origin-is-a-string": {"type": "attachment", "attachment": {"type": "queued_command", "origin": "human", "timestamp": iso(T + 60)}, "timestamp": iso(T + 60)},
    "attachment-without-timestamp": {"type": "attachment", "attachment": {"type": "queued_command", "origin": {"kind": "human"}}, "timestamp": iso(T + 60)},
    "attachment-unreadable-timestamp": {"type": "attachment", "attachment": {"type": "queued_command", "origin": {"kind": "human"}, "timestamp": "soon"}, "timestamp": iso(T + 60)},
}


def encode(line):
    return line if isinstance(line, (str, bytes)) else json.dumps(line, ensure_ascii=False)


def test_r4_all_the_broken_lines_before_and_after_a_good_line_do_not_hide_it(case):
    lines = [encode(b) for b in BROKEN.values()]
    case.transcript(*lines, human(T + 100), *lines, hook_at=T - 100)
    case.passed()


def test_r4_all_the_broken_lines_without_a_good_line_are_refused(case):
    case.transcript(*[encode(b) for b in BROKEN.values()], scheduled(T + 100), hook_at=time.time())
    case.refused()


@pytest.mark.parametrize("make", [NOT_HUMAN["slash-command-only"], NOT_HUMAN["scheduled"], NOT_HUMAN["headless-input"]], ids=["slash-command-only", "scheduled", "headless-input"])
def test_r4_the_refusal_tells_to_get_the_answer_in_plain_words(case, make):
    case.transcript(make(T + 60), hook_at=time.time())
    assert "普通の文" in case.refused()


def test_r4_the_refusal_for_a_missing_file_also_tells_to_get_the_answer_in_plain_words(case, tmp_path):
    case.record(hook_at=time.time(), transcript_path=str(tmp_path / "missing.jsonl"))
    assert "普通の文" in case.refused()
