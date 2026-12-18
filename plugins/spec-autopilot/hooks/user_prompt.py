#!/usr/bin/env python3
"""人の発言の時刻と会話の記録の場所（transcript_path）をセッションごとの記録（SPEC_AUTOPILOT_HOME/sessions/<id>.prompt.json）に書く UserPromptSubmit hook。
`autopilot.py approve --by human` と `resume` は、この記録の場所の会話の記録を読み、人の印（origin.kind が human）のある発言が spec.md の最後の変更（approve）か block（resume）より後にあるかを見る（この記録の時刻は見ない。判定は会話の記録だけ）。
記録できないときは何もしない（発言は止めない）。
承認の後（building・merged・blocked）に、その spec を進めている会話で人が発言したら、runs.jsonl に `prompt` の行も残す（`autopilot.py runs` が、承認の後に人が何回話したかを数える。文の中身は残さない）。
この hook は agent の報告や終わりの通知が届いたときも動くので、それらは記録しない。予約（CronCreate）の文は、hook への入力に印が無く見分けられないので記録に入りうる（`runs` の数に入る）が、承認・再開は会話の記録の人の印で見るので通らない。
"""
import contextlib
import io
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

REMINDER = re.compile(r"<system-reminder\b.*?</system-reminder[^>]*>", re.S)
NOTICE = re.compile(r"<(agent-message|task-notification|ci-monitor-event|side-sessions-event|cross-session-message)\b.*</\1[^>]*>", re.S)  # 最後の終わりの印まで（中で印を真似ても外に出さない）
BY_CLAUDE = re.compile(r"Another Claude session sent a message[^\n]*:\n|\[SYSTEM NOTIFICATION - NOT USER INPUT\]|(?:Background|Task) \(from the session that started this one\):")


def by_human(prompt):
    """書き出しの system-reminder と通知の固まりを順に外しても、文が残るか（順に外すのは、通知の本文にある system-reminder の語に引きずられないため）。
    別の会話の Claude が書いた依頼文や、説明の付いた伝言は、書き出しで見分けて全体を除く。"""
    text = prompt.strip() if isinstance(prompt, str) else ""
    while m := REMINDER.match(text) or NOTICE.match(text):
        text = text[m.end():].strip()
    return bool(text) and not BY_CLAUDE.match(text)


def count(core, payload):
    """この会話が進めている、承認済みで終わっていない spec ごとに 1 行残す（「PR まで」の spec は、終わっても phase が building のままなので、Stop hook と同じ core.done_as_approved で除く）。state.json には書かない（Stop hook が、進展が無いかを中身で見る）。"""
    f = core.specs_file(payload["session_id"])
    for line in dict.fromkeys(f.read_text(encoding="utf-8", errors="replace").split("\n")) if f.is_file() else ():
        try:
            d = json.loads(line)
            s = core.load_state(d)
            if s.get("phase") in core.ONGOING and not core.done_as_approved(d, s) and s.get("session") == payload["session_id"]:
                core.log("prompt", d, s)
        except (OSError, ValueError, TypeError, AttributeError, RuntimeError):  # 空・壊れた行と、読めない spec（深い入れ子は RecursionError）が、ほかの spec を隠さない
            continue


def main():
    try:
        import core

        payload = json.loads(sys.stdin.buffer.read() or b"{}")
        f = core.prompt_file(payload.get("session_id")) if by_human(payload.get("prompt")) else None
        if f:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps({"at": time.time(), "session_id": payload.get("session_id"), "transcript_path": payload.get("transcript_path")}) + "\n", encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):  # この hook の出力は会話に入る
                count(core, payload)
    except Exception:  # noqa: BLE001
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
