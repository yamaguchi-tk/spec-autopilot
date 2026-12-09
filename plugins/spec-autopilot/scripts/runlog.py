"""done・block と、done の後の merged・applied の記録。SPEC_AUTOPILOT_HOME（無ければ ~/.claude/spec-autopilot）の runs.jsonl に、1 回につき 1 行を追記する。"""
import json
import os
import re
import time
from pathlib import Path

import stages

REWORK = re.compile(r"^- 手戻り元:[ \t]*(\S.*?)[ \t]*$", re.M)


def log_path():
    return Path(os.environ.get("SPEC_AUTOPILOT_HOME") or Path.home() / ".claude" / "spec-autopilot") / "runs.jsonl"


def minutes(seconds):
    return round(seconds / 60, 1)


def active_min(s, top_end):
    """承認から終わりまでの分の、巡ごとの和。top_end が None なら今の巡は足さない。足せる巡が無ければ None。"""
    total, found = 0.0, False
    for r in s.get("history") or []:
        if r.get("phase") == "wait" or r.get("approved_at") is None:
            continue
        end = r.get("done_at") or (r.get("blocked") or {}).get("at")
        if end is not None:
            total += end - r["approved_at"] - (r.get("paused_sec") or 0)
            found = True
    if top_end is not None and s.get("approved_at") is not None:
        total += top_end - s["approved_at"] - (s.get("paused_sec") or 0)
        found = True
    return minutes(total) if found else None


def prs_of(s):
    """前の巡と今の巡の、記録したマージの PR 番号（重ねない）。"""
    prs = []
    for m in [m for r in s.get("history") or [] for m in r.get("merges") or []] + list(s.get("merges") or []):
        if m.get("pr") not in prs:
            prs.append(m.get("pr"))
    return prs


def record(d, s, kind, end, top_end="same"):
    """1 行を追記する。書けなければ NOTE を出す。top_end は今の巡の終わり（既定は end、None で今の巡を足さない）。"""
    d = Path(d)
    try:
        text = stages.COMMENT_BLOCK.sub("", (d / "spec.md").read_text(encoding="utf-8"))
        constraints = stages.section(text, "制約") or ""
        size = stages.stated_size(constraints)[0]
        rework = REWORK.search(constraints)
        history = s.get("history") or []
        blocks = [r["blocked"] for r in history if r.get("blocked")]
        if kind == "block" and s.get("blocked"):
            blocks.append(s["blocked"])
        row = {"kind": kind, "at": time.time(), "spec": d.resolve().name, "repo": str(stages.repo_root(d).resolve()),
               "active_min": active_min(s, end if top_end == "same" else top_end),
               "total_min": minutes(end - s["created_at"]), "size": size,
               "blocks": [{"req": b.get("req"), "reason": b.get("reason")} for b in blocks],
               "rework_of": rework.group(1) if rework else None, "prs": prs_of(s), "light": bool(s.get("light"))}
        f = log_path()
        f.parent.mkdir(parents=True, exist_ok=True)
        with f.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    except Exception as e:  # 記録が書けなくても done・block は通す
        print(f"NOTE: runs.jsonl に書けなかった（{type(e).__name__}: {e}）。この回の記録は残らない")


def readable(f):
    """runs.jsonl の読める dict の行（途中で切れた行・dict でない行は飛ばす。共有のファイルなので 1 行の傷で止めない）。"""
    for x in f.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            r = stages.loads(x, "runs.jsonl")
        except ValueError:
            continue
        if isinstance(r, dict):
            yield r


def record_after_done(d, s, kind):
    """done の後の merged・applied の 1 行。done まで・マージまで（最後のマージ）・apply までの分を並べる（範囲が「PR まで」の spec の所要時間）。
    同じ spec・同じ kind・同じ PR の行が既にあれば書かない（state の保存だけが落ちて打ち直したときに二重にしない）。書けたか既にあれば True。"""
    try:
        merges = s.get("merges") or []
        row = {"kind": kind, "at": time.time(), "spec": Path(d).resolve().name, "repo": str(stages.repo_root(d).resolve()),
               "done_min": minutes(s["done_at"] - s["created_at"]),
               "merged_min": minutes(max(m["at"] for m in merges) - s["created_at"]) if merges else None,  # stacked PR は最後のマージまで
               "applied_min": minutes(s["applied_at"] - s["created_at"]) if s.get("applied_at") is not None else None,
               "prs": prs_of(s), "light": bool(s.get("light")),
               "unreviewed": any(m.get("unreviewed") for m in merges)}  # 評価の後に code が変わった head をマージした
        f = log_path()
        key = lambda r: (r.get("kind"), r.get("spec"), r.get("repo"), r.get("prs"))  # noqa: E731
        if f.exists() and any(key(r) == key(row) for r in readable(f)):
            return True
        f.parent.mkdir(parents=True, exist_ok=True)
        with f.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        return True
    except Exception as e:
        print(f"ERROR: runs.jsonl に書けなかった（{type(e).__name__}: {e}）")
        return False
