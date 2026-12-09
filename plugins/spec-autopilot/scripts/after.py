"""依る spec の名前の読み取りと、後の spec と依る spec の対の記録（repo の外のファイル）。
autopilot.py・lineup.py・light.py が使う下の層（stages だけに依る）。"""
import fcntl
import json
import os
import re
import time
from pathlib import Path

from stages import COMMENT_BLOCK, section

AFTER = re.compile(r"^- 依る spec:\s*(\S+)\s*$", re.M)
NEXT = "lineup.py next"
PAIRS_NAME = "lineup-after.json"


def after_name(d):
    return (AFTER.search(COMMENT_BLOCK.sub("", section((d / "spec.md").read_text(encoding="utf-8"), "制約") or "")) or [None, None])[1]


def pairs_file():
    return Path(os.environ.get("SPEC_AUTOPILOT_HOME") or Path.home() / ".claude" / "spec-autopilot") / PAIRS_NAME


def pairs():
    """「後の spec の絶対パス → 依る spec の絶対パス」。repo の外に置く（state.json は利用する repo で commit されうるので、パスは書けない）。無ければ {}、壊れていれば例外。"""
    f = pairs_file()
    if not f.exists():
        return {}
    try:
        v = json.loads(f.read_text(encoding="utf-8"))
    except Exception as e:  # 深い入れ子の RecursionError なども、読めない形として ValueError に包む
        raise ValueError(f"{f.name} が読めない（{type(e).__name__}）") from e  # block の理由は state.json に入るので、パスは書かず名前だけ
    if not isinstance(v, dict) or not all(isinstance(k, str) and isinstance(x, str) for k, x in v.items()):
        raise ValueError(f"{f.name} の形が読めない")
    return v


def remember(d, dep):
    """後の spec d と依る spec dep の対を足す。ほかのプロセスが足した対を残すため、ロックの中で読み直して足す。
    壊れていた中身は別の名前に退避し、NOTE を出して空から続ける。"""
    f = pairs_file()
    f.parent.mkdir(parents=True, exist_ok=True)
    with open(f.with_name(f.name + ".lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            cur = pairs()
        except (OSError, ValueError) as e:
            kept = f.with_name(f"{f.name}.broken-{time.time_ns()}")
            f.replace(kept)
            print(f"NOTE: {f.name} が読めない（{type(e.__cause__ or e).__name__}）。元の中身は {kept.name} に残し、空から続ける")
            cur = {}
        cur[str(d.resolve())] = str(dep.resolve())
        tmp = f.with_name(f"{f.name}.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(cur, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp.replace(f)
