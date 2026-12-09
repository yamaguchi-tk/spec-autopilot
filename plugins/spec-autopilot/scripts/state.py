"""state.json の読み書き。autopilot.py・goal.py が使う（stages.py のほかの scripts を import しない下の層）。"""
import json
import os
import sys
import time

ADVISOR_MARK = "相談役（"  # advisor_approval.BY_PREFIX の頭（approved_by が相談役の承認か見分ける。テストが BY_PREFIX と突き合わせる）
LIGHT_MARK = "軽量フロー（人の承認なし）"  # light.py が approved_by の頭に書く文（同上）
APPROVER = {ADVISOR_MARK: "相談役（人は承認していない）", LIGHT_MARK: "軽量フロー（人の承認なし）"}


def approver_line(s):
    """承認者の行（人・相談役・軽量フロー）。承認の前（approved_by が無い）は None。相談役が通した M の軽量フローは頭が相談役の印なので相談役。"""
    by = s.get("approved_by")
    if not by or not isinstance(by, str):
        return None
    return "承認者: " + next((v for k, v in APPROVER.items() if by.startswith(k)), "人")


def detached_error(d, cmd):
    """state.json があり spec.md が無い spec のディレクトリ（spec のブランチの外へ切り替えた後）に打った cmd を断る 1 行。断らないなら None。
    autopilot.py・overnight.py の main が、spec.md 無しで動くと確かめたサブコマンドのほかを既定で断るのに使う。
    os.path.isfile は権限の無いディレクトリでも例外を投げず False を返す（Path.is_file は python 3.12・3.13 で PermissionError を投げる）。"""
    if d is None or not os.path.isfile(os.path.join(d, "state.json")) or os.path.isfile(os.path.join(d, "spec.md")):
        return None
    return f"ERROR: {os.path.join(d, 'spec.md')} が作業ツリーに無い（この spec のブランチでだけ追われている）。{cmd} はこの spec のブランチへ切り替えてから打つ"


def missing_line(d):
    """state.json の無い d に打ったときの 1 行。spec.md があれば spec を走らせていない作業ツリー（state.json は git が追わない）、無ければパスの打ち間違いと案内する。"""
    path = os.path.join(d, "state.json")
    if os.path.isfile(os.path.join(d, "spec.md")):
        return f"ERROR: {path} がこの作業ツリーに無い（spec を init した作業ツリーで打つ。state.json は git が追わない）"
    return f"ERROR: {path} が無い（spec のディレクトリのパスを確かめる）"


def enter(fn, a, detached_ok=False):
    """CLI の main がサブコマンド fn を呼ぶ入口。spec のディレクトリ（a.dir）の誤りは 1 行の ERROR にして終わる（traceback にしない）。
    spec.md の無い spec のディレクトリは、spec.md 無しで動くと確かめたサブコマンド（detached_ok）のほかを断る。読めない spec のディレクトリ（chmod 0）は権限の 1 行にする（Issue 195）。
    state.json の無いディレクトリとファイルのパス（Issue 298）は、範囲: サブコマンドが FileNotFoundError か NotADirectoryError で落ちたときだけ 1 行にする（前もって断らない）。
    想定する脅威: 人や agent のパスの打ち間違い（事故）だけ。やらないこと: サブコマンドごとの判定・state.json のあるディレクトリの FileNotFoundError・NotADirectoryError を変えない。"""
    if not detached_ok and (e := detached_error(getattr(a, "dir", None), a.cmd)):
        sys.exit(e)
    try:
        return fn(a)
    except PermissionError as e:
        sys.exit(f"ERROR: {e.filename or type(e).__name__} に権限が無い（{e.strerror or e}）")
    except (FileNotFoundError, NotADirectoryError):  # state.json の無いディレクトリかファイルのパス（打ち間違いなど。Issue 298）。dir を取らないサブコマンドと、state.json のあるディレクトリではそのまま投げる
        d = getattr(a, "dir", None)
        if d is None or os.path.lexists(os.path.join(d, "state.json")):
            raise
        sys.exit(missing_line(d))


MISSING = (FileNotFoundError, NotADirectoryError)  # state.json が無い（読めないとは分ける。read_specs・lineup.released で同じ集合）


def load_state(d):
    """state.json を読む。読めない形は OSError か ValueError で上げる（object でない値は ValueError、深い入れ子の RecursionError などは、元の型名を入れた ValueError に包む）。"""
    try:
        s = json.loads((d / "state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise
    except Exception as e:
        raise ValueError(f"state.json が読めない（{type(e).__name__}）") from e
    if not isinstance(s, dict):
        raise ValueError("state.json が object でない")
    return s


def why(e):
    """読めない理由の型名（load_state が包んだ RecursionError などは、元の型名）。"""
    return type(e.__cause__ or e).__name__


def read_specs(dirs, refuse=None):
    """spec のディレクトリの一覧を、(読めた (ディレクトリ, state) の list, state.json の無いディレクトリの list, 読めない (ディレクトリ, 例外) の list) に分ける。
    無い（MISSING）は行列から飛ばす側、あるのに読めない（壊れた・dict でない・深い入れ子）は自走中かもしれないので止まる側。
    refuse（理由の続きの文）があり、読めない spec があれば、その名前を書いた 1 行の ERROR で断る。"""
    rows, missing, broken = [], [], []
    for d in dirs:
        try:
            s = load_state(d)
            if not isinstance(s, dict):
                raise ValueError("dict でない")
        except MISSING:
            missing.append(d)
        except Exception as e:
            broken.append((d, e))
        else:
            rows.append((d, s))
    if refuse and broken:
        sys.exit("ERROR: " + "・".join(f"{d.name} の state.json が読めない（{why(e)}）" for d, e in broken) + "。" + refuse)
    return rows, missing, broken


def save_state(d, s):
    s["last_active_at"] = time.time()  # 中断の後の再開で、止まっていた時間を予算から外すために残す
    tmp = d / f".state.json.{os.getpid()}"  # 書きかけを Stop hook に読ませない（読めない spec は続行中に放される）
    try:
        tmp.write_text(json.dumps(s, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, d / "state.json")
    except OSError:  # 書けなかった一時ファイルを spec のディレクトリ（commit する）に残さない（Issue 216。ladder.py と同じ形）
        tmp.unlink(missing_ok=True)
        raise
