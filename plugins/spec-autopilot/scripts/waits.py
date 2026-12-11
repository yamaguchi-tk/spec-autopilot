"""依る spec から後の spec への、着手待ちの記録の扱い。autopilot.py・light.py が使う（state・session・after だけを import する下の層）。"""
import sys
from pathlib import Path

from after import PAIRS_NAME, pairs
from session import record_spec, recorded_specs, release_others
from state import load_state, save_state, why


def clear_waits_on(d):
    """依る spec が d の queued の spec（対の記録で引く）から、「d が block」の待ちの記録 waiting_on を消す。
    d はもう block ではない。A がまた止まれば、次の lineup.py next が書き直して知らせる。
    対の記録か後の spec の state.json が読めないときは、承認・再開を止めずに、消していないことを NOTE で知らせる
    （d が building の間は next が止まり、古い待ちが残り続けるため。手元のパスは出さず名前だけ）。
    NOTE の型名は why で、load_state・pairs が包む前の元の型名にする（Issue #400。範囲は型名だけで、消す・消さないの扱いは変えない）。"""
    try:
        later = [Path(k) for k, v in pairs().items() if v == str(d.resolve())]
    except (OSError, ValueError) as e:
        print(f"NOTE: {PAIRS_NAME} が読めないので、後の spec の着手待ちの記録を消していない（{why(e)}）")
        return
    for b in later:
        try:
            s = load_state(b)
            if s.get("phase") == "queued" and s.pop("waiting_on", None) is not None:
                save_state(b, s)
        except (OSError, ValueError, AttributeError) as e:
            print(f"NOTE: {b.name} の state.json が読めないので、後の spec の着手待ちの記録を消していない（{why(e)}）")


def take_over(d, session, what):
    """自走を引き受けるセッションの記録に spec を足し、ほかのセッションの記録からは外し（Stop hook が止めるのは最後に引き受けたセッションだけ。Issue #453）、d の block を待っていた後の spec の待ちの記録を消す。足せなければ state を変えずに止める（記録の無い自走は Stop hook が止めない）。"""
    try:
        ok = record_spec(d, session)
    except OSError as e:
        sys.exit(f"このセッションの spec の記録を書けない（{type(e).__name__}）ので{what}しない")
    if not ok:
        sys.exit(f"{what}したセッションが分からない（CLAUDE_CODE_SESSION_ID も発言の記録の session_id も無い）ので{what}しない")
    release_others(d, session)
    clear_waits_on(d)


def running_other(d, session):
    """d が block の後で、同じセッションの記録にほかの building の spec があれば、その 1 本。無ければ None。
    block の後の承認し直しは、それを自走させずに行列に入れる（夜の行列は 1 本ずつ進める。Issue #382）。
    壁打ち中・done の後の承認は見ない（人が別々に承認した spec は、Stop hook が spec ごとに判定する）。
    state.json か記録が読めないものは数えずに、承認を止めない（壊れた記録は take_over が d だけで書き直す）。"""
    try:
        if load_state(d).get("phase") != "blocked":
            return None
        rows = recorded_specs(session)
    except (OSError, ValueError, AttributeError):
        return None
    for x in rows:
        try:
            if x.resolve() != d.resolve() and load_state(x).get("phase") == "building":
                return x
        except (OSError, ValueError, AttributeError):
            continue
    return None
