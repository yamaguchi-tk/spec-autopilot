#!/usr/bin/env python3
"""spec ごとに、実装役の起動の回数・承認から done までの分数・最初の評価役の high の数・評価役の巡の数・main の入力トークンと
何もしないで起きた回（done が state.json に残したもの）を 1 行で出す。

  stats.py <spec のディレクトリ>...

state.json を読むだけで書かない。承認し直した spec は、history の前の巡も足して数える。
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import runlog  # noqa: E402


def rounds(s):
    """history の巡（並びの順）と、最上位の今の巡。欄の無い行は空とみなす。"""
    return [r for r in s.get("history") or [] if isinstance(r, dict)] + [s]


def dispatch_count(s):
    """base と at が同じ dispatch は 1 回（承認し直しで持ち越した dispatch は history と最上位の両方に残る）。"""
    seen = {(x.get("base"), x.get("at")) for r in rounds(s) for x in r.get("dispatches") or [] if isinstance(x, dict)}
    return len(seen)


def first_high(s):
    """reviews が空でない最初の巡の最初の行の high の数。reviews が 1 行も無ければ None。"""
    for r in rounds(s):
        for row in r.get("reviews") or []:
            high = row.get("high") if isinstance(row, dict) else None
            return len(high) if isinstance(high, list) else 0
    return None


def usage(u):
    """done が残した main の量。この版より前の done・done の前は「計っていない」。"""
    if not isinstance(u, dict):
        return "main 計っていない"
    return f"main 入力 {u['input_tokens']} トークン・起きた {u['wakes']} 回（何もしないで {u['idle_wakes']}）"


def line(d):
    d = Path(d)
    slug = d.resolve().name
    try:
        s = json.loads((d / "state.json").read_text(encoding="utf-8"))
        if not isinstance(s, dict):
            raise ValueError("state.json が object でない")
    except (OSError, ValueError) as e:
        return f"{slug}\t読めない（{type(e).__name__}: {e}）"
    if s.get("approved_at") is None:
        return f"{slug}\t承認していない"
    try:
        # 今の巡の終わり: done_at → wait.at（wait の途中か wait を残した block）→ blocked.at → 今（block が runlog に渡す top_end と同じ）
        end = s.get("done_at") or (s.get("wait") or {}).get("at") or (s.get("blocked") or {}).get("at") or time.time()
        minutes = runlog.active_min(s, end)
        high = first_high(s)
        return (f"{slug}\t実装役 {dispatch_count(s)} 回（dispatch の数）\t{minutes} 分\t"
                f"最初の high {'なし' if high is None else high}\t巡 {sum(len(r.get('reviews') or []) for r in rounds(s))}\t{usage(s.get('main_usage'))}")
    except (TypeError, ValueError, AttributeError) as e:
        return f"{slug}\t読めない（state.json の形が違う: {type(e).__name__}）"


def main(argv):
    if not argv:
        sys.exit("使い方: stats.py <spec のディレクトリ>...")
    for d in argv:
        print(line(d))


if __name__ == "__main__":
    main(sys.argv[1:])
