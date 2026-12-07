"""朝の報告の行（report）と、spec の `- 通知:` の先への知らせ（notify）。deploy・transcript・stages・state のほかに scripts を import しない下の層。
overnight.py（report・notify の CLI）と autopilot.py（done・block の後の報告と通知）が呼ぶ。"""
import json
import re
import subprocess

import transcript
from deploy import (
    FULL, MERGE, UNREADABLE_PROD, UnreadableAwaits, awaits, deploy_view, exempt_kinds, parked_ops, production_label,
    scope_of, scope_rows, _awaits,
)
from stages import QA_ROW, TASK, requirements, strip_multiline_comments
from state import LIGHT_MARK, approver_line, load_state

WORD = {"pass": "done", "fail": "失敗", "unverified": "確かめていない"}


def _unreadable_awaits(d):
    """待ちの記録が読めないときの文。読めれば None。"""
    try:
        _awaits(d)
        return None
    except UnreadableAwaits as e:  # 読めない行を残して block した夜も、block の行は朝の報告に出す
        return str(e)


def _rollbacks(s):
    """戻した記録（PR とコマンド）の文。"""
    rollbacks = [f"PR {m['pr']}（{m.get('reason')}）" for m in s.get("merges") or [] if m.get("rollback")]
    return rollbacks + [f"コマンド（{r.get('reason')}）" for r in s.get("rolled_back") or []]


def _waiting(s, parked, rollbacks, unreadable):
    """人の判断を待つものの文（戻した・block・読めない待ちの記録を含む）。"""
    waiting = [f"{p['op']}（{p['reason']}）" for p in parked]
    waiting[:0] = [f"戻した: {x}" for x in rollbacks]
    if s.get("phase") == "blocked":
        b = s.get("blocked") or {}
        waiting.insert(0, f"block: {b.get('req')}（{b.get('reason')}）")
        if b.get("no_rollback"):
            waiting.insert(0, f"本番を戻していない: {b['no_rollback']}")
    if unreadable:
        waiting.insert(0, unreadable)
    if s.get("phase") == "queued" and (s.get("waiting_on") or {}).get("reason"):
        waiting.insert(0, f"着手待ち: {s['waiting_on']['reason']}")
    return waiting


def _excused(s):
    """approve が数えなかった確かめられないの主張（state.json の excused_unverified）。形の違う要素は読まない。"""
    got = s.get("excused_unverified")
    return [e for e in got if isinstance(e, dict) and isinstance(e.get("claim"), str) and isinstance(e.get("premise"), str)] if isinstance(got, list) else []


ADVISOR_HEAD = re.compile(r"^相談役（[^）]*）: ")  # advisor_approval.BY_PREFIX の形


def _summary(by):
    """承認の要約。approved_by から相談役の印の頭と軽量フローの印を除く。"""
    summary = ADVISOR_HEAD.sub("", by, count=1)
    return summary.removeprefix(LIGHT_MARK).removeprefix(": ").strip() if summary.startswith(LIGHT_MARK) else summary


def _approver_row(by):
    summary = _summary(by)
    return approver_line({"approved_by": by}) + (f"（{summary}）" if summary else "")


def _copied(prev, row):
    """history の row が、lineup の着手（begin）が --queue の承認を写した行か。enqueue は上書きする前の承認を history に足し、そのときの blocked を queued_on に残す。
    着手の begin は同じ巡の記録を、上書きした後の承認（今の承認と同じもの）と一緒にすぐ後に足す。着手の前に lineup が block すれば blocked が変わるので、
    その後の承認（begin）が写した行（着手しなかった --queue の承認のただ 1 つの記録）は写しにしない。"""
    return "queued_on" in prev and "phase" in row and row.get("blocked") == prev["queued_on"]


def approver_lines(s):
    """承認者の行（承認の前は []）。history の承認（approved_by が文字列の行）と今の承認を古い順に 1 行ずつ、
    `承認者: <人・相談役・軽量フロー>（<承認の要約>）`。要約は approved_by から印の頭の文を除いた文。
    同じ承認を 2 行にしない: 着手の begin が写した --queue の承認の行（_copied）は数えない。要約や approved_at が同じでも、ほかの行は別の承認として数える。"""
    history = [h for h in s.get("history") or [] if isinstance(h, dict)]
    rows = [r for prev, r in zip([{}, *history], history) if not _copied(prev, r)] + [s]
    return [_approver_row(r["approved_by"]) for r in rows if isinstance(r.get("approved_by"), str) and r["approved_by"]]


def _head_lines(d, s, parked, strict, unreadable):
    """朝の報告の頭の行（見出し・承認者〔承認の後だけ。見出しの外に置き、DM にも届ける〕・本番・人の判断を待つもの）。"""
    rollbacks = _rollbacks(s)
    waiting = _waiting(s, parked, rollbacks, unreadable)
    prod = (production_label(d, s) or deploy_view(d, s)) if strict else UNREADABLE_PROD
    return [f"## 朝の報告: {d.name}", *approver_lines(s),
            f"本番: {prod or 'この夜はデプロイしていない'}" + (f"。戻した: {'、'.join(rollbacks)}" if rollbacks else ""),
            ("人の判断を待つもの: " + "、".join(waiting)) if waiting else "人の判断を待つものは無い",
            *[f"未確認の前提で数えなかった確かめられない: {e['claim']}（前提: {e['premise']}）" for e in _excused(s)]]


def _qa_rows(d):
    """qa.md の {要件: (結果, 証拠)}。複数行のコメントの中の行は読まない。"""
    rows = {}
    for line in strip_multiline_comments((d / "qa.md").read_text(encoding="utf-8")).splitlines():
        m = QA_ROW.match(line)
        if m:
            rows[m.group(1)] = (m.group(2), m.group(3).strip())
    return rows


def _stage_parks(d, s, strict, scope):
    """範囲が受けない段（マージ・デプロイ・QA）のうち、人を待つ側に積んだ種類。"""
    return exempt_kinds(d, s, strict) & ({"merge"} if scope == MERGE else {"merge", "deploy", "qa"} if scope == FULL else set())


def _req_state(result, ops, stage_parks, strict):
    """要件の状態の語。人を待っているもの・待ちの記録が読めないものを done と書かない。"""
    state = WORD.get(result, "まだ動いている")
    if result == "pass" and not strict:  # 消えた待ちの記録に積んだ段が入っていたかもしれないので、done と書かない
        return "確かめていない（待ちの記録が読めない）"
    if result == "pass" and (ops or stage_parks):  # 人を待っているものを done と書かない
        return "確かめていない（積んだ操作に頼る: " + "、".join(ops + sorted(stage_parks)) + "）"
    return state


def _merged(s):
    return "、".join(f"PR {m['pr']}" for m in s.get("merges") or []) or "なし"


def _req_lines(d, s, parked, strict, rows):
    """要件ごとの行（範囲・段の積みは spec から読む）。"""
    stage_parks = _stage_parks(d, s, strict, scope_of(d))
    merged = _merged(s)
    lines = []
    for rid in requirements((d / "spec.md").read_text(encoding="utf-8")):
        result, evidence = rows.get(rid, (None, ""))
        ops = [p["op"] for p in parked if p.get("req") == rid]
        state = _req_state(result, ops, stage_parks, strict)
        lines.append(f"- {rid}: {state}" + (f"（{evidence}）" if evidence else "")
                     + f"。マージ: {merged}。直した欠陥 {len((s.get('fails') or {}).get(rid, []))}。"
                     + f"積んだ操作: {'、'.join(ops) or 'なし'}")
    return lines


def passed_reqs(impl, reviews):
    """段を上げた要件ごとに、上げた後の最後のレビューに high が無いか。"""
    ok = {}
    for q in {r["req"] for r in impl}:
        last = max(float(r["at"]) for r in impl if r["req"] == q)
        after = [v for v in reviews if float(v["at"]) > last]
        ok[q] = bool(after) and q not in after[-1].get("high", [])
    return ok


def group_by_task(ok, rows):
    """段を上げた要件を、タスクの行ごとに束ねる。タスクに無い要件はそれだけで 1 本。"""
    tasks = {t: [q for q in qs if q in ok] for t, qs in (rows or {}).items() if any(q in ok for q in qs)}
    tasks.update({q: [q] for q in ok if not any(q in qs for qs in tasks.values())})
    return tasks


def report_lines(raises, reviews, rows=None):
    """朝の報告の行。段を上げたタスクの数と、上げた後の最後のレビューで、そのタスクの上げた要件に high が無かった割合。"""
    impl = [r for r in raises if r.get("role") == "impl"]
    if not raises:
        return []
    ok = passed_reqs(impl, reviews)
    tasks = group_by_task(ok, rows)
    passed = sum(all(ok[q] for q in qs) for qs in tasks.values())
    lines = [f"- 段を上げたタスク: {len(tasks)}（上げた後のレビューで通った割合 {round(100 * passed / len(tasks)) if tasks else 0}%）"]
    for r in raises:
        who = r["req"] if r.get("role") == "impl" else "評価"
        lines.append(f"  - {who} {r['from']}→{r['to']}（{r['reason']}）")
    return lines


def _tail_lines(d, s, parked, strict):
    """末尾の行（範囲・待ち・積んだ操作と異常・梯子・観点）。"""
    lines = [f"- 範囲: {scope_of(d) or '読めない'}。マージ: {_merged(s)}"]
    done = awaits(d, s, strict)
    bad = [a for a in done if a.get("result") != "success"]
    lines.append(f"- 待ち: {len(done)} 回（通らなかった {len(bad)} 回" + "".join(f"、{a.get('kind')} {a.get('result')}" for a in bad) + "）")
    lines.append(f"- 積んだ操作: {len(parked)} 件。異常: {transcript.anomaly_line(s.get('anomalies') or {})}")
    lines += report_lines(s.get("raises") or [], s.get("reviews") or [], task_rows(d))
    for x in s.get("lenses") or []:
        lines.append(f"- 観点「{x['name']}」: 指摘 {x['found']}・実行で再現 {x['reproduced']}・直した {x['fixed']}")
    return lines


def report(d):
    """朝の報告の行（ketchup の型）。"""
    s = load_state(d)
    unreadable = _unreadable_awaits(d)
    strict = unreadable is None
    parked = parked_ops(d, s, strict)
    lines = _head_lines(d, s, parked, strict, unreadable)
    lines += _req_lines(d, s, parked, strict, _qa_rows(d))
    return lines + _tail_lines(d, s, parked, strict)


def task_rows(d):
    """tasks.md の {タスク: [要件]}。改行を含むコメントを外してから（stages.strip_multiline_comments）、check と同じ読み手（stages.TASK）で行ごとに読む。"""
    t = d / "tasks.md"
    rows = {}
    for line in strip_multiline_comments(t.read_text(encoding="utf-8") if t.exists() else "").splitlines():
        m = TASK.match(line)
        if m:
            rows[m.group(2)] = [r.strip() for r in m.group(3).split(",") if r.strip()]
    return rows


def notify(d):
    """spec の `- 通知:` の先に知らせる。Slack の DM は朝の報告の行を main に送らせ、ほかは状態と本番の 1 行
    （読めない待ちの記録があればその場所も）を出す（デスクトップは osascript）。失敗しても止めない。"""
    rows = scope_rows((d / "spec.md").read_text(encoding="utf-8")) or {}
    where = rows.get("通知") or "なし"
    s = load_state(d)
    if where == "Slack の DM":  # DM は朝の報告の行を載せる（読んで判断できるように。本番と読めない行は報告の行が 1 回ずつ出す）
        line = "\n".join([f"{d.name}: {s.get('phase')}", *report(d)[1:]])
    else:
        try:  # 読めるかは _awaits で決める（範囲によっては本番の表示が待ちの記録を読まないので、その例外に頼らない）
            _awaits(d)
            line = f"{d.name}: {s.get('phase')}。本番: {production_label(d, s) or deploy_view(d, s) or 'デプロイなし'}"
        except UnreadableAwaits as e:  # block の後の知らせを、読めない待ちの記録で落とさず、どの行を直すかを出す
            line = f"{d.name}: {s.get('phase')}。本番: {UNREADABLE_PROD}。{e}"
        if s.get("phase") == "queued" and (s.get("waiting_on") or {}).get("reason"):
            line += f"。着手待ち: {s['waiting_on']['reason']}"
    if where == "デスクトップ":
        try:
            r = subprocess.run(["osascript", "-e", f"display notification {json.dumps(line, ensure_ascii=False)} with title \"spec-autopilot\""],
                               capture_output=True, timeout=10)
            if r.returncode != 0:
                print(f"NOTE: デスクトップの通知を出せない（osascript の終了コード {r.returncode}）")
        except (OSError, subprocess.TimeoutExpired) as e:
            print(f"NOTE: デスクトップの通知を出せない（{type(e).__name__}）")
    elif where == "Slack の DM":
        print(f"NOTE: Slack の MCP で自分宛ての DM に送る: {line}")
    return line
