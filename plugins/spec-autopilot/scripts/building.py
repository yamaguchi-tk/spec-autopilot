"""承認の対象のハッシュ（head_and_body・sha）と、承認した spec を自走中（building）にする begin。
autopilot.py・lineup.py・light.py が使う下の層（stages・consent・deploy・carry だけに依る）。"""
import hashlib
import time

import carry
import deploy
from consent import numberless, without_size_line
from stages import TASK, budgets, repo_root, section_span, strip_multiline_comments


def head_and_body(text):
    """spec を、最初の `## ` より前（先頭）と、それ以降（作り方の節を除く本文）に分ける。"""
    head, _, body = text.partition("\n## ")
    body = "\n## " + body if body else ""
    span = section_span(body, "作り方")
    if span is not None:
        body = body[:span[0]] + "\n" + body[span[1]:]
    return head, body


def sha(d):
    """承認の対象のハッシュ。作り方の節は、自走中に作り直してよい（ADR に残す）ので外す。
    先頭の `- ADR:` 行の連番の桁は、並行の branch との番号の取り合いで改番されるので外す（ディレクトリと slug は残す）。
    「## 制約」の `- 大きさ:` の行は、大きさを止める理由にしないので外す（M と L の入れ替わりで承認し直しにしない。予算の行は外さない）。
    本文は正規化しない。本文が自分の連番の ADR を名前・番号で書くのは lint が承認の前に止める。ADR があるかは check が確かめる。"""
    head, body = head_and_body((d / "spec.md").read_text(encoding="utf-8"))

    return hashlib.sha256((numberless(head) + without_size_line(body)).encode("utf-8")).hexdigest()


RECHECK_NOTE = ("確かめ直しの巡: 前の巡の dispatch を handoff が閉じたことを確かめてあり（確かめ直しの巡の続きなら、その巡が確かめている）、tasks.md は全部 [x]。dispatch を打たずに評価役を起動し、"
                "autopilot.py review から進む（承認の後に spec の置き場の外が変わるか、dispatch を打つと、今までの handoff の要求に戻る）")


def recheck_plan(d, s, prev):
    """確かめ直しの巡の起点（承認の時点の HEAD。残さないなら None）。前の phase が blocked で、最後の dispatch を handoff が閉じているか、
    今の巡に dispatch が無く今の巡が確かめ直しの巡（recheck が残っている。その巡が前の dispatch の handoff を確かめて作った）で、
    tasks.md のタスクが 1 つ以上あり全部 [x] のとき（dispatch を持ち越さない呼び出しだけ。docs/adr/2026-12-05-reapproval-recheck.md、
    docs/adr/2026-12-10-recheck-twice.md）。"""
    if prev != "blocked":
        return None
    n = len(s.get("dispatches") or []) - 1
    if n < 0 and not s.get("recheck"):
        return None
    if n >= 0 and not any(h.get("dispatch") == n for h in s.get("handoffs") or []):
        return None
    try:
        text = strip_multiline_comments((d / "tasks.md").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return None
    rows = [m for m in map(TASK.match, text.splitlines()) if m]
    tip = deploy.head(repo_root(d))
    return {"tip": tip, "at": time.time()} if rows and tip and all(m.group(1) in "xX" for m in rows) else None


def begin(d, s, by, prev):
    """承認した spec を自走中（building）にする。予算の時計はここから。"""
    budget, post = budgets((d / "spec.md").read_text(encoding="utf-8"))
    history = s.get("history", [])
    kept, note = carry.plan(repo_root(d), s, prev)  # コードが同じなら、前の巡のマージとデプロイの記録を持ち越す
    since = s.get("awaits_since") or s.get("approved_at")
    if prev != "discovery":
        history.append({**{k: s.get(k) for k in ("approved_at", "approved_by", "blocked", "done_at", "anomalies", "anomaly_asks", "main_usage", "reviews",
                                                 "fails", "streak", "reworks", "post_budget_min", "paused_sec", "light", "applied_at", *deploy.ROUND_KEYS)}, "phase": prev})
    ds = s.get("dispatches") or []
    keep = ("dispatches", "handoffs") if ds and all(x.get("prototype") for x in ds) else ()  # 承認の前の試作の dispatch（印は dispatch が打つ）は、承認の後の handoff で閉じる
    for x in ds if keep else ():
        x.pop("prototype")  # 持ち越したら印を外す。次の巡の再承認では history に移す
    dispatch_kept, dispatch_note = (False, None) if keep else carry.dispatch_plan(repo_root(d), d, s, prev)  # 閉じた dispatch で spec の外が同じなら、実装役を起こさず handoff から進める
    keep = ("dispatches", "handoffs") if dispatch_kept else keep
    recheck = None if keep else recheck_plan(d, s, prev)  # 持ち越さず、実装の済んだ spec は、dispatch なしで評価役に確かめ直させる
    for k in (*(("light", "light_base") if prev == "discovery" else ()), "size_by_user", "done_at", "applied_at", "anomalies", "anomaly_asks", "main_usage", "queued_from", "awaits_since", "outside_blocks", "wait", *(k for k in deploy.ROUND_KEYS if k not in keep)):  # 前の巡の記録は history に移した
        s.pop(k, None)
    now = time.time()
    if recheck:
        s["recheck"] = recheck
    s.update(phase="building", approved_at=now, approved_by=by, spec_sha256=sha(d), budget_min=budget,
             post_budget_min=post, history=history, blocked=None, paused_sec=0, reviews=[], fails={}, streak={}, reworks={})
    if kept:
        s.update(merges=kept, merged_at=now, paused_at_merge=0, awaits_since=since)  # マージ後の予算の時計は自走に戻した時刻から数え直す
    if note:
        print(note)
    if dispatch_note:
        print(dispatch_note)
    if recheck:
        print(RECHECK_NOTE)
    return budget
