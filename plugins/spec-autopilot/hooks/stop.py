#!/usr/bin/env python3
"""Stop hook。承認済みで done でない spec（phase=building）がある worktree で、今の HEAD の check の green が state.json に無ければ、check を打つよう block を返す。
phase=merged（マージの後、期待する動作の全部が QA で確かめられるまで）の spec は、今の HEAD の待ちが無ければ、`autopilot.py qa` を打つか、次の PR の要件と受入テストを書いて `autopilot.py lock` を打つよう block を返す。

別の会話が進めている spec（state.json の session〔autopilot.py の命令を最後に打った会話〕が、この会話と違う）では止めない。どちらかの会話が分からなければ止める。
git が追跡している state.json は読まない（今進めていない spec の記録）。state.json の green の記録と、CI・デプロイの待ち（wait）の記録の HEAD の sha だけを読む（今の HEAD の待ちがあれば block しない）。受入テストも LLM も起動しない。人に戻すときは `autopilot.py block` で phase を blocked にする（hook は放す）。
payload の background_tasks に終わっていない task（status が DONE_STATUS 以外の object）が 1 つでもあれば、spec を読まずに何も出さず放す（task が終われば main が起き、その後の停止で判定する）。
同じセッションを同じ理由（打つコマンドと spec・HEAD・state.json の中身）で前に止めていたら、進展が無いので systemMessage で放す。記録を読めない・書けないときは止める。
読めない state.json と判定中の例外は、黙って終えさせず、その旨を reason に入れて block する（続行中〔stop_hook_active〕だけは systemMessage で放す）。
"""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import core  # noqa: E402

AUTOPILOT = core.PLUGIN / "scripts" / "autopilot.py"
ACTIVE = re.compile(rb'"stop_hook_active"\s*:\s*true')
DONE_STATUS = {"completed", "failed", "killed", "stopped", "cancelled"}


def emit(answer):
    print(json.dumps(answer, ensure_ascii=False))
    return 0


def reason(stale, unreadable):
    lines = []
    for cmd, d in stale:
        if cmd == "qa":
            lines.append(f"- {d.name}: マージ済み。python3 {AUTOPILOT} qa {d} を打つか、次の PR の要件と受入テストを書いて python3 {AUTOPILOT} lock {d} を打つ")
        else:
            lines.append(f"- python3 {AUTOPILOT} {cmd} {d}")
    lines += [f"- {d / 'state.json'} を読めない（{why}）。中身を直すか、承認し直す" for d, why in unreadable]
    return ("spec-autopilot: 承認済みで done でない spec に、今の HEAD で check が通った記録が無い（merged の spec は QA が全部通るまで続ける）か、state.json が読めない。次を直す"
            "（PR が無ければ先に PR を出し、評価役 1 回と CI を済ませる）。人に戻すときは autopilot.py block <dir> --reason <理由>:\n" + "\n".join(lines))


def background_running(payload):
    tasks = payload.get("background_tasks")
    return isinstance(tasks, list) and any(isinstance(t, dict) and not (isinstance(t.get("status"), str) and t["status"] in DONE_STATUS) for t in tasks)


def _content(d):
    """state.json の中身。読み出せなければ None（同じ理由で読めない間は、進展が無いとみなす）。"""
    try:
        return (d / "state.json").read_bytes().hex()
    except OSError:
        return None


def already_blocked(session, root, head, stale, unreadable):
    """このセッションを同じ理由で前に止めていたら True。違えば今の理由を記録して False。記録を読めない・書けないときも False（止める側に倒す）。"""
    prompt = core.prompt_file(session)
    if prompt is None:
        return False
    f = prompt.with_name(f"{session}.stop.sha256")
    try:
        specs = [(cmd, str(d), _content(d)) for cmd, d in stale] + [(why, str(d), _content(d)) for d, why in unreadable]
        key = hashlib.sha256(json.dumps([str(root), head, specs]).encode("utf-8")).hexdigest()
        if f.is_file() and f.read_bytes() == key.encode("ascii"):
            return True
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(key, encoding="ascii")
    except OSError:
        pass
    return False


def undecided(raw, e):
    why = f"spec-autopilot の Stop hook が判定を出せなかった（{type(e).__name__}: {e}）"
    if ACTIVE.search(raw):
        return emit({"systemMessage": why + "ので放す"})
    return emit({"decision": "block", "reason": why + "。docs/specs の state.json と成果物を確かめて続ける"})


def main():
    raw = sys.stdin.buffer.read()
    try:
        payload = json.loads(raw or b"{}")
        if background_running(payload):
            return 0
        root = core.repo_root(payload.get("cwd") or os.getcwd())
        active, unreadable = core.scan_specs(root)
        active = [(d, s) for d, s in active if not core.driven_by_other(s, payload.get("session_id"))]
        if not active and not unreadable:
            return 0
        head = core.head_of(root)
        stale = []
        for d, s in active:
            seen = [(s.get("wait") or {}).get("sha")] + ([(s.get("green") or {}).get("sha")] if s.get("phase") == "building" else [])
            if head not in seen:
                stale.append(("qa" if s.get("phase") == "merged" else "check", d))
        idle = bool(stale or unreadable) and already_blocked(payload.get("session_id"), root, head, stale, unreadable)
    except Exception as e:  # noqa: BLE001（判定が出なければ黙らず、その旨を返す）
        return undecided(raw, e)
    if idle:
        return emit({"systemMessage": "spec-autopilot: 未完了の spec があるが、前に止めた後に commit も state.json も変わっていないので放す"})
    if stale or unreadable:
        return emit({"decision": "block", "reason": reason(stale, unreadable)})
    return 0


if __name__ == "__main__":
    sys.exit(main())
