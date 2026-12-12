#!/usr/bin/env python3
"""人の発言の時刻をセッションごとの記録（SPEC_AUTOPILOT_HOME/sessions/<id>.prompt.json）に書く UserPromptSubmit hook。
`autopilot.py approve --by human` が、この時刻が spec.md の最後の変更より後かを見る。記録できないときは何もしない（発言は止めない）。
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


def main():
    try:
        import core

        payload = json.loads(sys.stdin.buffer.read() or b"{}")
        f = core.prompt_file(payload.get("session_id"))
        if f:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps({"at": time.time(), "session_id": payload.get("session_id"), "transcript_path": payload.get("transcript_path")}) + "\n", encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
