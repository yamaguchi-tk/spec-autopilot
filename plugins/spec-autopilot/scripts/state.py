"""state.json の読み書き。autopilot.py・goal.py が使う（stages.py のほかの scripts を import しない下の層）。"""
import json
import os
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


def load_state(d):
    return json.loads((d / "state.json").read_text(encoding="utf-8"))


def save_state(d, s):
    s["last_active_at"] = time.time()  # 中断の後の再開で、止まっていた時間を予算から外すために残す
    tmp = d / f".state.json.{os.getpid()}"  # 書きかけを Stop hook に読ませない（読めない spec は続行中に放される）
    tmp.write_text(json.dumps(s, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, d / "state.json")
