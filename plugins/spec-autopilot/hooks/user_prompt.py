#!/usr/bin/env python3
"""人の発言の時刻をセッションごとの記録（SPEC_AUTOPILOT_HOME/sessions/<id>.prompt.json）に書く UserPromptSubmit hook。
`autopilot.py approve --by human` が、この時刻が spec.md の最後の変更より後かを、`resume` が block より後かを見る。記録できないときは何もしない（発言は止めない）。
この hook は agent の報告や終わりの通知が届いたときも動くので、それらは記録しない（記録すると、人が返事をしていないのに承認・再開できる）。
"""
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

REMINDER = re.compile(r"<system-reminder\b.*?</system-reminder[^>]*>", re.S)
NOTICE = re.compile(r"Another Claude session sent a message|\[SYSTEM NOTIFICATION|<(?:agent-message|task-notification|ci-monitor-event|side-sessions-event|cross-session-message)\b")


def by_human(prompt):
    """system-reminder を除いた残りが、通知や agent の報告で始まらない文か。"""
    text = REMINDER.sub("", prompt).strip() if isinstance(prompt, str) else ""
    return bool(text) and not NOTICE.match(text)


def main():
    try:
        import core

        payload = json.loads(sys.stdin.buffer.read() or b"{}")
        f = core.prompt_file(payload.get("session_id")) if by_human(payload.get("prompt")) else None
        if f:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps({"at": time.time(), "session_id": payload.get("session_id"), "transcript_path": payload.get("transcript_path")}) + "\n", encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
