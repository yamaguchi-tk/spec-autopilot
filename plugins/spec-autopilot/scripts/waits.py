"""依る spec から後の spec への、着手待ちの記録の扱い。autopilot.py・light.py が使う（state・session・after だけを import する下の層）。"""
import sys

from session import record_spec


def take_over(d, session, what):
    """自走を引き受けるセッションの記録に spec を足す。足せなければ state を変えずに止める（記録の無い自走は Stop hook が止めない）。"""
    try:
        ok = record_spec(d, session)
    except OSError as e:
        sys.exit(f"このセッションの spec の記録を書けない（{type(e).__name__}）ので{what}しない")
    if not ok:
        sys.exit(f"{what}したセッションが分からない（CLAUDE_CODE_SESSION_ID も発言の記録の session_id も無い）ので{what}しない")
