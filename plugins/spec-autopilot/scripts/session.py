"""セッションごとの、自走させる spec の記録の読み書き。SESSION_ID のほかに scripts を import しない下の層。"""
import json
import os
import sys
from pathlib import Path

from stages import SESSION_ID


def session_file(session):
    """セッションごとの、自走させる spec の絶対パスの記録。Stop hook は cwd によらずこれを読む。"""
    if not isinstance(session, str) or not SESSION_ID.fullmatch(session):
        return None
    home = Path(os.environ.get("SPEC_AUTOPILOT_HOME") or Path.home() / ".claude" / "spec-autopilot")
    return home / "sessions" / f"{session}.json"


def type_name(e):
    """読めない理由の型名（recorded_specs が ValueError に包んだ RecursionError などは、元の型名）。"""
    return type(e.__cause__ or e).__name__


def recorded_specs(session):
    """記録した spec のディレクトリ。記録が無ければ []。読めない形は OSError か ValueError で上げる（深い入れ子の RecursionError などは、元の型名を入れた ValueError に包む）。"""
    f = session_file(session)
    if f is None or not f.exists():
        return []
    try:
        paths = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise
    except Exception as e:
        raise ValueError(f"{f} が読めない（{type(e).__name__}）") from e
    if not isinstance(paths, list) or not all(isinstance(x, str) for x in paths):
        raise ValueError(f"{f} の形が読めない")
    return [Path(x) for x in paths]


def unreadable_line(session, e):
    """このセッションの記録が読めないときの ERROR の 1 行（記録のパスと元の型名、次の手）。"""
    return f"ERROR: このセッションの spec の記録が読めない（{type_name(e)}）: {session_file(session)}。自走中の spec が分からないので進めない。記録の中身を直してから打ち直す"


def read_recorded(session):
    """記録した spec のディレクトリ。記録が読めなければ 1 行の ERROR で断る（ValueError を受けない読み手が使う）。"""
    try:
        return recorded_specs(session)
    except (OSError, ValueError) as e:
        sys.exit(unreadable_line(session, e))


def record_spec(d, session):
    """spec をセッションの記録に足す。セッションが分からなければ False。"""
    f = session_file(session)
    if f is None:
        return False
    try:
        paths = [str(x) for x in recorded_specs(session)]
    except (OSError, ValueError):
        paths = []
    if str(d.resolve()) not in paths:
        paths.append(str(d.resolve()))
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(paths, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return True


def open_record(session):
    """記録のファイルが無ければ空の並びで作る（init。spec は足さない。Stop hook が問いの形を見る対象にする）。
    セッションが分からないときと書けないときは何もしない。ある記録は変えない。"""
    f = session_file(session)
    try:
        if f is not None and not f.exists():
            f.parent.mkdir(parents=True, exist_ok=True)
            tmp = f.with_name(f.name + ".tmp")
            tmp.write_text("[]\n", encoding="utf-8")
            tmp.replace(f)
    except OSError:
        pass


def release(d):
    """done・block の後に、このセッション（CLAUDE_CODE_SESSION_ID）の記録から spec を外す（waits.take_over が record_spec で足した分を外す）。
    外せないときは記録を残して NOTE を出す（残るのは止める側。壊れた記録は書き直さない）。"""
    session = os.environ.get("CLAUDE_CODE_SESSION_ID")
    f = session_file(session)
    try:
        if f is None:
            raise ValueError("セッションの id が無い")
        paths = [str(x) for x in recorded_specs(session)]
        if str(d.resolve()) in paths:
            paths.remove(str(d.resolve()))
            tmp = f.with_name(f.name + ".tmp")
            tmp.write_text(json.dumps(paths, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            tmp.replace(f)
    except (OSError, ValueError) as e:
        print(f"NOTE: このセッションの spec の記録から外せなかった（{type_name(e)}）。spec のディレクトリが消えると Stop hook が 1 回止める")


def release_others(d, session):
    """spec を引き受けたセッション（session）以外の記録から、spec を外す（waits.take_over が record_spec の後に呼ぶ。Issue #453）。
    見るのは記録の置き場の `<id>.json`（stem が SESSION_ID に合うもの）だけで、.host.json・.prompt.json などは見ない。
    spec を含まない記録は書かず、外す記録だけを pid 入りの tmp に書いて置き換える（release の `<id>.json.tmp` と重ならない）。
    読めない・書けない記録は変えずに飛ばし、全体で NOTE を 1 行（セッションの id と元の型名。手元のパスは出さない）出す。"""
    mine = session_file(session)
    if mine is None:
        return
    target = str(d.resolve())
    failed = []
    try:
        files = sorted(mine.parent.glob("*.json"))
    except OSError as e:
        files = []
        failed.append(f"記録の置き場: {type_name(e)}")
    for f in files:
        if f == mine or not SESSION_ID.fullmatch(f.stem):
            continue
        tmp = f.with_name(f"{f.name}.{os.getpid()}.tmp")
        try:
            paths = [str(x) for x in recorded_specs(f.stem)]
            if target in paths:
                tmp.write_text(json.dumps([x for x in paths if x != target], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                tmp.replace(f)
        except (OSError, ValueError) as e:
            failed.append(f"{f.stem}: {type_name(e)}")
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass
    if failed:
        print(f"NOTE: ほかのセッションの記録から spec を外せなかった（{', '.join(failed)}）。この spec を含んでいれば、そのセッションの Stop hook は止め続ける")
