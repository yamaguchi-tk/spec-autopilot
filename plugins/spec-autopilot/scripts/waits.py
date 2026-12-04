"""依る spec から後の spec への、着手待ちの記録の扱い。autopilot.py・light.py が使う（state・session・after だけを import する下の層）。"""
import sys
from pathlib import Path

from after import pairs, pairs_file
from session import record_spec
from state import load_state, save_state


def clear_waits_on(d):
    """依る spec が d の queued の spec（対の記録で引く）から、「d が block」の待ちの記録 waiting_on を消す。
    d はもう block ではない。A がまた止まれば、次の lineup.py next が書き直して知らせる。
    対の記録か後の spec の state.json が読めないときは、承認・再開を止めずに、消していないことを NOTE で知らせる
    （d が building の間は next が止まり、古い待ちが残り続けるため。手元のパスは出さず名前だけ）。"""
    try:
        later = [Path(k) for k, v in pairs().items() if v == str(d.resolve())]
    except (OSError, ValueError) as e:
        print(f"NOTE: {pairs_file().name} が読めないので、後の spec の着手待ちの記録を消していない（{type(e).__name__}）")
        return
    for b in later:
        try:
            s = load_state(b)
            if s.get("phase") == "queued" and s.pop("waiting_on", None) is not None:
                save_state(b, s)
        except (OSError, ValueError, AttributeError) as e:
            print(f"NOTE: {b.name} の state.json が読めないので、後の spec の着手待ちの記録を消していない（{type(e).__name__}）")


def take_over(d, session, what):
    """自走を引き受けるセッションの記録に spec を足し、d の block を待っていた後の spec の待ちの記録を消す。足せなければ state を変えずに止める（記録の無い自走は Stop hook が止めない）。"""
    try:
        ok = record_spec(d, session)
    except OSError as e:
        sys.exit(f"このセッションの spec の記録を書けない（{type(e).__name__}）ので{what}しない")
    if not ok:
        sys.exit(f"{what}したセッションが分からない（CLAUDE_CODE_SESSION_ID も発言の記録の session_id も無い）ので{what}しない")
    clear_waits_on(d)
