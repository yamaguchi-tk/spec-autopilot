"""phase と、次に読む手順書の段のファイルの対応。status が `次に読む: <絶対パス>` の行と、phase ごとの続け方の行を出す。

行き先の表は振り分け役（ROUTER）の「今の phase ごとに、次に読む段のファイル」と同じ（tests/test_handbook.py が突き合わせる）。
"""
from pathlib import Path

import stages
from out import AFTER_DONE

PLUGIN = Path(__file__).resolve().parent.parent
ROUTER = PLUGIN / "commands" / "autopilot.md"
STAGES = PLUGIN / "references" / "stages"


def next_file(d, s):
    """次に読む段のファイル。6 つの phase に当たらない値は、振り分け役を指す。"""
    phase = s.get("phase")
    if phase == "discovery":
        try:
            text = (Path(d) / "spec.md").read_text(encoding="utf-8")
        except FileNotFoundError:  # 無いときだけ空とみなす。権限などで読めないときは呼び出し側に上げる（prepare-a.md を黙って指さない）
            text = ""
        return STAGES / ("b-agree.md" if stages.requirements(text) else "prepare-a.md")
    if phase in ("queued", "building"):
        return STAGES / ("light.md" if s.get("light") else "c-build.md")
    return {"wait": STAGES / "return.md", "blocked": STAGES / "return.md", "done": STAGES / "c-after-done.md"}.get(phase, ROUTER)


def next_line(d, s):
    return f"次に読む: {next_file(d, s)}"


def follow(d, s):
    """blocked 以外の phase ごとの続け方の 1 行（blocked は outside.status_line が出す）。"""
    phase = s.get("phase")
    if phase == "building":
        return "続け方: /autopilot の C の手順を、上の残りを消す段から人に聞かずに続ける"
    if phase == "wait":
        return f"確認待ち: {(s.get('wait') or {}).get('reason')}。人の返事を受けてから autopilot.py resume {d}"
    if phase == "queued":
        w = (s.get("waiting_on") or {}).get("reason")
        return "承認済みで着手待ち: lineup.py next で承認した順に着手する（人の発言は要らない）" + (f"。今は待つ: {w}（戻れば次の next が着手する）" if w else "")
    if phase == "discovery":
        return "壁打ち中: /autopilot の A・B の手順で spec を詰める"
    return f"完了。{AFTER_DONE.replace('<dir>', str(d))}" if phase == "done" else "完了"
