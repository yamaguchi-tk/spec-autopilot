#!/usr/bin/env python3
"""夜の間の承認し直し（autopilot.py approve --by-advisor）の門。人の発言の代わりに、相談役 2 本の起動の記録を受ける。

- 受けるのは、承認を記録した spec（人の承認の無い軽量フローの spec を含む）が block した後の承認し直しだけ（phase=blocked で、最後の承認のときの
  `## 自走の範囲` の節と今の節が同じで、「## 要件と作り方」の満たすかの列が `全部` から `一部` に動いた要件が無い）。
  初回の承認（discovery・queued）と、範囲を変える承認し直し、要件を緩める（満たすかを `一部` に下げる）承認し直し、控え（state.json の fulfil）の無い承認し直しは人の返事が要る
- 条件は、承認の起点（consent.origin。lint が通した中身なら lint が初めて見た時刻、でなければ spec.md の最後の変更。block の後ならその時刻）より後に、このセッションで fable-advisor が起動し、その後に
  advice-checker が起動していて、fable-advisor の最後の返答に `承認: 可`、advice-checker の最後の返答に
  `判定: 反証なし（確かめられない <k> / <n>）` の行が、行の先頭が `承認:`・`判定:` の行のうち
  ちょうど 1 本としてあり、k から、spec の未確認の前提と同じ点を指す主張（reply_verdict の除外。外した主張は state.json の
  excused_unverified に残り、朝の報告に並ぶ）を引いた数が 0 であること。許可の形はこの 1 つだけで、ほかは全部止める
- 数えるのは、prompt に行の先頭が `spec のディレクトリ:` の行をちょうど 1 本持ち、その値の最後のパスの部分が承認する spec のディレクトリ名と同じ起動だけ（asked_spec）。
  可として数える最後の起動はこの行が要り、block の後（子の承認なら親の目的の承認の後）にその spec について否を返した起動が 1 本でもあれば、聞き直して可が出ても断る（no_errors）
- 返答は subagent の transcript の最後の assistant の行の text か、SubagentHandback の `input.message`
- 想定するのは事故（main が人の返事も相談役の検証も無いまま承認し直すこと）。subagent の記録の偽造は守らない
"""
import glob
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ladder  # noqa: E402
import premises  # noqa: E402
import stages  # noqa: E402
import state  # noqa: E402

ADVISOR, CHECKER = "fable-advisor", "advice-checker"  # 既定の名前（BY_PREFIX・エラーの文言の呼び名）
# 数える記録の名前は、相談・検証の段の表（ladder.ADVISORS）の agent の名前だけ
NAMES = {label: {agent for agent, _, _ in ladder.ADVISORS[role].values()} for label, role in ((ADVISOR, "advisor"), (CHECKER, "checker"))}
BY_PREFIX = f"相談役（{ADVISOR}・{CHECKER} 反証なし）: "
CLAIM_QUOTE = re.compile(r"（spec の未確認: (.+)）\s*$")  # 確かめられないの主張に添える、spec の前提の原文
CLAIM_UNVERIFIED = re.compile(r": 確かめられない[ \t]*—")  # 確かめられないの主張の行
ASKED = "spec のディレクトリ:"  # 起動の prompt に、どの spec についての相談かを書く行の頭（references/advisor-rule.md・references/stages/return.md）
READ_ERRORS = (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError)


def fulfil_of(text):
    """「## 要件と作り方」の表の、要件ごとの満たすか（`全部` か `一部`）。読めない行は数えない。approve が state.json の fulfil に控える。"""
    rows, _, _ = stages.method_lines(stages.section(text, "要件と作り方") or "")
    out = {}
    for cells in filter(None, (stages.gfm_cells(line) for line in rows)):
        if len(cells) == len(stages.METHOD_HEAD) and stages.REQ_ID.fullmatch(cells[0]) and (m := stages.FULFIL.match(cells[2])):
            out[cells[0]] = "全部" if m.group(1) else "一部"
    return out


def record_approval(s, text, scope, excused):
    """承認のとき state に置く控え。fulfil: 満たすかの列が 全部 から 一部 に動いたかを次の承認し直しが見る。scope_sha256: 「最後の承認のときの節」。
    excused_unverified: R1 で数えなかった確かめられないの主張（朝の報告に並ぶ）。承認のたびに足していく（前の承認で外した主張は残し、同じ claim・premise の組は 1 件）。"""
    s.update(fulfil=fulfil_of(text), scope_sha256=scope)
    prev = s.pop("excused_unverified", None)
    kept = []
    for e in [*(prev if isinstance(prev, list) else []), *excused]:
        if e not in kept:
            kept.append(e)
    if kept:
        s["excused_unverified"] = kept


def fulfil_errors(s, text):
    """最後の承認のときの満たすかの列（state.json の fulfil）と今の spec の本文を比べた、人の返事が要る形の ERROR の一覧。
    控えが無い（この版より前の承認）か、`全部` から `一部` に動いた要件（新しく `一部` で足した要件も）があれば返す。`一部` から `全部` は返さない。"""
    saved = s.get("fulfil")
    if not isinstance(saved, dict):
        return ["最後の承認のときの満たすかの列の記録が無い（この版より前に承認した spec）。人の返事が要る"]
    moved = sorted((r for r, v in fulfil_of(text).items() if v == "一部" and saved.get(r) != "一部"), key=lambda r: int(r[1:]))
    return [f"{'・'.join(moved)} の満たすかが最後の承認のときの `全部` から `一部` に動いた（要件を緩める承認し直し）。人の返事が要る"] if moved else []


def reply_of(rows):
    """最後の assistant の行（host は text・tool_use ごとに 1 行を書く）の返答。text の文か、SubagentHandback の input.message。"""
    for row in reversed(rows):
        if row.get("type") != "assistant" or row["message"].get("model") == "<synthetic>":
            continue
        content = row["message"].get("content")
        blocks = [{"type": "text", "text": content}] if isinstance(content, str) else content
        texts = [b["text"] for b in blocks if b.get("type") == "text" and isinstance(b.get("text"), str)]
        texts += [b["input"]["message"] for b in blocks if b.get("type") == "tool_use" and b.get("name") == "SubagentHandback"
                  and isinstance(b.get("input"), dict) and isinstance(b["input"].get("message"), str)]
        if texts:
            return "\n".join(texts)
    return ""


def _written_since(path, since):
    """path が since 以後に書かれたか。mtime が読めなければ、後に書かれたとして扱う。"""
    try:
        return path.stat().st_mtime >= since
    except OSError:
        return True


def prompt_of(row):
    """起動の最初の user の行の本文（text の文字列か、text ブロックをつないだもの）。"""
    content = row["message"]["content"]
    if isinstance(content, str):
        return content
    return "\n".join(b["text"] for b in content if isinstance(b, dict) and b.get("type") == "text" and isinstance(b.get("text"), str))


def asked_spec(prompt):
    """起動の prompt が指す spec のディレクトリ名。行の先頭が `spec のディレクトリ:` の行がちょうど 1 本のときだけ、
    その値（前後の空白と末尾の `/` を除く）の最後のパスの部分。行が無い・2 本以上・値が空なら None（どの spec についての起動でもない）。"""
    values = [x[len(ASKED):] for x in prompt.splitlines() if x.startswith(ASKED)]
    return (Path(values[0].strip().rstrip("/")).name or None) if len(values) == 1 else None


def launches(session, since):
    """session で since 以後に起動した相談役・検証役（段の表の名前）の [(ADVISOR か CHECKER, 起動の時刻, 最後の返答, 起動の prompt)]。
    記録は overnight.launches と同じ <config>/projects/*/<session>/subagents/。形が読めない記録は、since の後に
    書かれたなら ValueError（照合できないまま通さない）、前なら読み飛ばす。"""
    home = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    out = []
    for meta in home.glob(f"projects/*/{glob.escape(session)}/subagents/*.meta.json"):
        try:
            name = json.loads(meta.read_text(encoding="utf-8"))["agentType"].split(":")[-1]
        except READ_ERRORS:
            if _written_since(meta, since):
                raise ValueError(f"{meta.name} の記録が読めない") from None
            continue
        role = next((r for r, names in NAMES.items() if name in names), None)  # 段の表に無い名前は数えない
        if role is None:
            continue
        log = meta.with_name(meta.name[: -len(".meta.json")] + ".jsonl")
        try:
            rows = [json.loads(x) for x in log.read_bytes().decode("utf-8").split("\n") if x.strip()]  # "\n" だけで割る（本文の U+2028 で割らない）
            start = datetime.fromisoformat(rows[0]["timestamp"].replace("Z", "+00:00")).timestamp()
            if start >= since:
                out.append((role, start, reply_of(rows), prompt_of(rows[0])))
        except READ_ERRORS:
            if _written_since(log if log.exists() else meta, since):
                raise ValueError(f"{log.stem} の記録が読めない") from None
    return out


def _lines_of(reply, head):
    """返答の中の、行の先頭が head の行（前後の空白は外す）。"""
    return [x for x in (y.strip() for y in reply.splitlines()) if x.startswith(head)]


def premise_blocks(text):
    """spec の「## 前提」の `- 前提:` ごとの [{"line": 行, "sentence": 先頭の `- 前提: ` を除いた文, "paths": [path], "unverified": [`  - 未確認:` の行]}]。
    行の種類は premises.PREMISE_KINDS で読む（別の読み方を作らない）。`- 前提:` の次の字下げの行がその前提の確かめ方で、次の `- ` の行で終わる。"""
    rows, _ = stages.classify(stages.COMMENT_BLOCK.sub("", stages.section(text, "前提") or ""), premises.PREMISE_KINDS)
    blocks, cur = [], None
    for kind, m in rows:
        line = m.string.strip()
        if kind in ("前提", "前提なし"):
            cur = {"line": line, "sentence": line.removeprefix("- 前提:").strip(), "paths": [], "unverified": []}
            blocks.append(cur)
        elif kind not in premises.HOW_ROWS and kind != "メモ":
            cur = None
        elif cur is not None and kind == "path":
            cur["paths"] += [os.path.normpath(x.group("p")) for x in premises.HOW_PATH.finditer(m.group("how"))]
        elif cur is not None and kind == "未確認":
            cur["unverified"].append(line)
    return blocks


def _as_word(word, text):
    """word が text に、前後の字が英数字・`_`・`-`・`.`・`/` でない形の部分文字列として出るか。"""
    return re.search(rf"(?<![\w./-]){re.escape(word)}(?![\w./-])", text) is not None


def _claim_paths(claim):
    """確かめられないの主張の `—` の後ろの、path の書き方（`<path>` か `<path>:<行>`）の path。括弧 `（spec の未確認: …）` の中は読まない。"""
    tail = claim.split("—", 1)[1] if "—" in claim else ""
    tail = CLAIM_QUOTE.sub("", tail)
    return [m.group("p") for tok in re.findall(r"[A-Za-z0-9_./-]+(?::\d+(?:[-〜～]\d+)?)?", tail)
            if ("/" in tok or "." in tok.split(":")[0].strip(".")) and (m := premises.HOW_PATH.fullmatch(tok))]


def _excuse(claim, blocks, used):
    """claim（確かめられないの 1 行）が、まだ外していない未確認の前提と同じ点を指すなら、その前提（blocks の要素）。"""
    quote = CLAIM_QUOTE.search(claim)
    if not quote:
        return None
    for i, b in enumerate(blocks):
        if i in used or b["sentence"] != quote.group(1).strip() or not b["unverified"]:
            continue
        paths = _claim_paths(claim)
        words = b["sentence"] + "\n" + "\n".join(b["unverified"])
        if any(os.path.normpath(x) in b["paths"] or any(_as_word(w, words) for w in (x, os.path.basename(x))) for x in paths):
            return i, b
    return None


def checker_excused(reply, unverified, d):
    """検証役の返答の確かめられないの行のうち、spec の未確認の前提と同じ点を指すので数えない主張 [{"claim", "premise"}]。
    判定の行の数（unverified）と確かめられないの行の数が合わないときは外さない。1 つの前提で外すのは 1 件まで。spec.md が読めないときは ValueError。"""
    claims = [y for y in (x.strip() for x in reply.splitlines()) if CLAIM_UNVERIFIED.search(y)]
    if len(claims) != unverified:
        return []
    try:
        blocks = premise_blocks((Path(d) / "spec.md").read_text(encoding="utf-8"))
    except READ_ERRORS as e:
        raise ValueError(f"spec.md が読めない（{type(e).__name__}）ので、未確認の前提と同じ点を指す主張を外せない") from None
    out, used = [], set()
    for c in claims:
        if hit := _excuse(c, blocks, used):
            used.add(hit[0])
            out.append({"claim": c, "premise": hit[1]["line"]})
    return out


def reply_verdict(role, reply, d):
    """返答 1 本の判定。(errors, excused)。errors は否か形の違いの理由の一覧（空なら可）、excused は R1 で数えなかった確かめられないの主張。
    role は ADVISOR（`承認:` の行）か CHECKER（`判定:` の行。確かめられないの数から、spec の未確認の前提と同じ点を指す主張を外す）。d は承認する spec のディレクトリ。"""
    errors, excused = [], []
    if role == ADVISOR:
        approvals = _lines_of(reply, "承認:")
        if len(approvals) != 1:
            errors.append(f"{ADVISOR} の最後の返答の `承認:` の行が {len(approvals)} 本（ちょうど 1 本の `承認: 可` が要る）")
        elif approvals[0] != "承認: 可":
            errors.append(f"{ADVISOR} の最後の返答に `承認: 可` の行が無い（{approvals[0]}）")
        return errors, excused
    judged = _lines_of(reply, "判定:")
    if len(judged) != 1:
        errors.append(f"{CHECKER} の最後の返答の `判定:` の行が {len(judged)} 本（ちょうど 1 本の `判定: 反証なし（確かめられない 0 / <n>）` が要る）")
    elif not (m := re.fullmatch(r"判定: (反証あり|反証なし)(.*)", judged[0])):
        errors.append(f"{CHECKER} の判定が `判定: 反証なし（確かめられない 0 / <n>）` の形でない（{judged[0]}）")
    elif m.group(1) == "反証あり":
        errors.append(f"{CHECKER} の判定が反証あり")
    elif not (c := re.fullmatch(r"（確かめられない (\d+) / \d+）", m.group(2))):
        errors.append(f"{CHECKER} の判定が `判定: 反証なし（確かめられない 0 / <n>）` の形でない（確かめられない 1 以上か、形が違う: {judged[0]}）")
    elif int(c.group(1)):
        try:
            excused = checker_excused(reply, int(c.group(1)), d)
        except ValueError as e:
            errors.append(f"{CHECKER} の判定を確かめられない: {e}")
        else:
            if len(excused) != int(c.group(1)):
                excused = []
                errors.append(f"{CHECKER} の判定が `判定: 反証なし（確かめられない 0 / <n>）` の形でない（確かめられない 1 以上か、形が違う: {judged[0]}）")
    return errors, excused


def no_errors(session, at, d):
    """at 以後に、d の spec についての起動（prompt の `spec のディレクトリ:` の行が d を指すもの）で、reply_verdict が否と見たものの errors の一覧。
    空でなければ、spec を直して聞き直した後でも `approve --by-advisor` を断る。起動の記録が読めないときも断る側に倒す。"""
    if not session:
        return []
    try:
        found = launches(session, at)
    except ValueError as e:
        return [str(e)]
    errors = []
    for role, _, reply, prompt in sorted(found, key=lambda x: x[1]):
        if asked_spec(prompt) == Path(d).name and (errs := reply_verdict(role, reply, d)[0]):
            errors.append(f"{role} が {Path(d).name} について否を返している（{errs[0]}）")
    if errors:
        errors.append("spec を直して聞き直しても、否の後は相談役では通さない。人に 1 通で示し、`lineup.py next` で次の spec に進む")
    return errors


def reply_errors(session, since, d):
    """相談役の条件（起動の順と 2 つの行）を満たさないものと、数えなかった確かめられないの主張の (errors, excused)。errors が空なら通る。
    phase と自走の範囲は見ない（autopilot.human_errors）。d は承認する spec のディレクトリ（R1 の除外が前提の節を読む）。
    block の後（d の phase が blocked）なら、block の時刻以後の d についての否も断る（since は spec を直すと後ろへずれるので、block の時刻で別に見る）。
    可として数える最後の起動の prompt も、`spec のディレクトリ:` の行が d を指すことを求める。"""
    if not session:
        return ["セッションの id（CLAUDE_CODE_SESSION_ID）が無いので、このセッションの相談役の記録を探せない"], []
    try:
        found = launches(session, since)
    except ValueError as e:
        return [str(e)], []
    last = {n: max((x for x in found if x[0] == n), key=lambda x: x[1], default=None) for n in (ADVISOR, CHECKER)}
    errors = [f"{n} の起動の記録が、承認の起点（lint が中身を初めて見た時刻か spec.md の最後の変更。block の後なら block）より後に無い" for n in (ADVISOR, CHECKER) if not last[n]]
    if all(last.values()) and last[CHECKER][1] <= last[ADVISOR][1]:
        errors.append(f"{CHECKER} の起動が {ADVISOR} の起動より前（{ADVISOR} の推奨を {CHECKER} が検証した順になっていない）")
    excused = []
    for n in (ADVISOR, CHECKER):
        if last[n]:
            if asked_spec(last[n][3]) != Path(d).name:
                errors.append(f"{n} の最後の起動の prompt に、行の先頭が `{ASKED} <承認する spec のディレクトリ>` の行がちょうど 1 本ない（どの spec の相談か分からない起動は可に数えない）")
            errs, exc = reply_verdict(n, last[n][2], d)
            errors += errs
            excused += exc
    try:
        s = state.load_state(Path(d))
    except (OSError, ValueError) as e:
        return errors + [f"{Path(d).name} の state.json が読めない（{type(e).__name__}）ので、block より前の否を数えられない"], []
    at = (s.get("blocked") or {}).get("at") if s.get("phase") == "blocked" and isinstance(s.get("blocked"), dict) else None
    if isinstance(at, (int, float)) and not isinstance(at, bool):
        errors += no_errors(session, float(at), d)
    return errors, [] if errors else excused
