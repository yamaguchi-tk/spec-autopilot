"""手順書の分割の前と後を比べる数を出す（この spec の QA の方向性と ADR が使う）。

使い方: python3 measure.py <before|after> <起点の日時 ISO 8601> [本数]
- before: 起点より前に done になった、この repo の spec（大きさ L を除く）の最後の 本数（既定 10）本
- after: 起点より後に done になった、この repo の spec（大きさ L を除く）の最初の 本数（既定 5）本
出すもの（1 本あたり）: 承認から done までの分の中央値、block の行の数、手戻りの PR の数、
  autopilot.py anomalies の 4 種の合計（その spec の名前を含む main の transcript を数える）。
手元のパスと、ほかの repo の記録は出さない（公開 repo に残すため）。
"""
import json
import os
import statistics
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]
CLI = ROOT / "plugins" / "spec-autopilot" / "scripts" / "autopilot.py"
HOME = Path(os.environ.get("SPEC_AUTOPILOT_HOME") or Path.home() / ".claude" / "spec-autopilot")
PROJECTS = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"


def runs():
    rows = [json.loads(x) for x in (HOME / "runs.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    return [r for r in rows if "/spec-autopilot" in (r.get("repo") or "")]


def window(rows, side, at, n):
    done = [r for r in rows if r["kind"] == "done" and r.get("size") != "L"]
    if side == "before":
        return [r for r in done if r["at"] < at][-n:]
    return [r for r in done if r["at"] >= at][:n]


def anomalies(names):
    paths = [p for p in PROJECTS.glob("*spec-autopilot*/*.jsonl")
             if any(n in p.read_text(encoding="utf-8", errors="replace") for n in names)]
    if not paths:
        return 0
    out = subprocess.run([sys.executable, str(CLI), "anomalies", *map(str, paths)], capture_output=True, text=True).stdout
    return sum(int(w) for line in out.splitlines() if "承認なし" not in line
               for w in line.rsplit(":", 1)[1].replace("、", " ").split() if w.isdigit())


def main():
    side, at = sys.argv[1], datetime.fromisoformat(sys.argv[2]).timestamp()
    n = int(sys.argv[3]) if len(sys.argv) > 3 else (10 if side == "before" else 5)
    rows = runs()
    picked = window(rows, side, at, n)
    names = {r["spec"] for r in picked}
    k = len(picked) or 1
    minutes = [r["active_min"] for r in picked if r.get("active_min") is not None]
    print(f"本数: {len(picked)}（{', '.join(sorted(names))}）")
    print(f"承認から done の分の中央値: {statistics.median(minutes) if minutes else '-'}")
    print(f"block の行 / 本: {sum(1 for r in rows if r['kind'] == 'block' and r['spec'] in names) / k:.2f}")
    print(f"手戻りの PR / 本: {sum(1 for r in rows if r['kind'] == 'done' and r.get('rework_of') in names) / k:.2f}")
    print(f"異常（4 種の合計） / 本: {anomalies(names) / k:.2f}")


if __name__ == "__main__":
    main()
