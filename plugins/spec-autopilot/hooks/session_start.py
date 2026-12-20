#!/usr/bin/env python3
"""起動・再開・compaction の後に、承認済みで done でない spec（phase=building・merged）の状態を新しい文脈に渡す SessionStart hook。
状態は spec のディレクトリの state.json が正本で、会話の記憶に頼らない（git が追跡している state.json は読まない）。止めない（読めなかったことは文に残す）。出力は ASCII の JSON。
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

ADVISE = "人に問うのは、人しか知らない事実・1 操作ごとの許可・目的を変える決定と、壁打ちで決める後から直しにくいか影響が大きい設計だけ。人が同意した調査の報告の後の設計の判断は fable-advisor に聞く。ほかは価値観で決めて進む。"
HEADER = f"spec-autopilot: 承認済みの spec がある。手順は {Path(__file__).resolve().parents[1]}/commands/autopilot.md。状態:"
MAX_CHARS = 800
OTHER = "（別の会話が進めている。人に頼まれて続けるときだけ命令を打つ。打つとこの会話が引き継ぐ）"
OTHERS = "ほかの会話のもの以外は、`autopilot.py check <dir>` が通るまで終えない。"


def describe(d, s, head):
    if s.get("phase") == "merged":
        return f"{d.name}: マージ済み。`autopilot.py qa {d}` を打つか、次の PR の要件と受入テストを書いて `autopilot.py lock {d}` を打つ"
    import core

    green = (s.get("green") or {}).get("sha")
    review = core.review_passed(s, head)
    return f"{d.name}: lock={'済' if s.get('ruler') else '未'}、評価={'済' if review else '未'}、check={'通った' if green == head else '未'}"


def failed(e):
    return f"状態を読めなかった（{type(e).__name__}: {e}）"


def main():
    text = ADVISE
    try:
        import core

        payload = json.loads(sys.stdin.buffer.read() or b"{}")
        root = core.repo_root(payload.get("cwd") or os.getcwd())
        head = core.head_of(root)
        active, unreadable = core.scan_specs(root)
        rows = []
        active = sorted(((core.driven_by_other(s, payload.get("session_id")), d, s) for d, s in active), key=lambda x: x[0])  # 長さで切れても残るよう、この会話の spec を先に出す
        for other, d, s in active:
            try:
                row = describe(d, s, head)
            except Exception as e:  # noqa: BLE001（1 つの spec の読み違いで、ほかの spec を隠さない）
                row = f"{d.name}: {failed(e)}"
            rows.append(row + (OTHER if other else ""))
        rows += [f"{d.name}: state.json を読めなかった（{why}）" for d, why in unreadable]
        if rows:
            text = "\n".join([ADVISE, HEADER, *rows] + ([OTHERS] if unreadable or not all(x[0] for x in active) else []))
    except Exception as e:  # noqa: BLE001（再開を止めない。読めなかったことは出力に残す）
        text = f"{ADVISE}\nspec-autopilot: {failed(e)}"
    text = text[:MAX_CHARS]
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
