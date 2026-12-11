"""transcript を読んで、自走の異常を型ごとに数える（autopilot.py anomalies・done の報告・Stop hook の知らせ・human_said_at が使う）。"""
import datetime
import os
import re
import tempfile
import time
from pathlib import Path

import stages

# 自走の異常: 手順（振り分け役と references/stages/ の段のファイル）の約束から外れた動きを、main の transcript から型ごとに数える。
# 止める・放すには使わず、Stop hook の知らせ・done の報告・過去の transcript の集計にだけ使う
ANOMALY_KINDS = ("空の turn の block", "裏で走った agent", "承認後に人へ問い", "待ちの poll")
ASK_KIND = "承認後に人へ問い"
EMPTY_BLOCKS = 3  # tool を呼ばない turn が続けてこの回数止められたら 1 件（待ちのたびに止め続けた ECS の型）
POLL_SEC = 30
APPROVED_OUT = re.compile(r"approved: 予算 \d+ 分。ここから自走する")
DONE_OUT = re.compile(r"done: 承認から [\d.]+ 分")
WAIT_OUT = re.compile(r"^wait: 確認を人に 1 通で示す")
RESUME_OUT = re.compile(r"^resume: 自走に戻る")
_LOOP = re.compile(r"\b(until|while)\b")
_LOOP_SLEEP = re.compile(r"\bsleep\s+\d")  # _LOOP の後ろから探す（間を正規表現でつなぐと command の長さの 2 乗の時間がかかる）
_SLEEP_SEC = re.compile(r"(?:^|[;&|(]\s*|\bdo\s+)sleep\s+(\d+)")
_LONE_SLEEP = re.compile(r"[ \t]*sleep[ \t]+[0-9]+[ \t]*")
# done・block を回した Bash のコマンド（done の出力は `| tail` などで切れるので、必ず残るコマンドの行で窓の終わりを取る。
# 間は空白とタブだけ: 改行をまたぐ shell の loop の終わりの done に当てない）
_FINISH_CMD = re.compile(r"(?:autopilot\.py|\$\{?\w+\}?)[\"']?[ \t]+(?:done|block)[ \t]")
_HELP_ARG = re.compile(r"(?:^|\s)(?:-h|--help)(?=\s|$)")  # help を見ただけの done・block の文は、done・block を回していない
_STATEMENT_END = re.compile(r";|&&|\||\n")  # done・block の文の終わり（引用符の中を消した後に当てる）
# autopilot.py 自身が出す done・block の使い方の行（help と使い方の誤り）。同じ Bash のほかの文が出すトップレベルの
# `usage: autopilot.py [-h]` と、ほかの道具の usage は見ない。help の付いた done・block の文は 1 本ずつ出すので、その数より多いときだけ、
# 使い方を誤って done・block が回らなかったとみなす
_USAGE_OUT = re.compile(r"^usage: autopilot\.py (?:done|block)\b", re.M)
_FINISHED_OUT = re.compile(r"done: 承認から|blocked: R")  # done・block が回った出力（後ろの文の usage では取り消さない）
SPEC_AGENT_PREFIX = "spec-autopilot:"  # 「裏で走った agent」に数える agent（ほかの plugin・skill の agent は、起動の仕方をその手順が決める）
_QUESTION_TAIL = "*_)）」』"  # 問いの末尾の ？・? の後ろに付く強調・括弧（空白は str.isspace で落とす。選択肢の箇条書きが続く問い・code block で終わる本文は拾わない）
_NOT_HUMAN = ("<", "Stop hook feedback", "This session is being continued", "[Request interrupted",
              "Another Claude session sent a message")
# 裏で走った agent の終わりの知らせ。正規表現と定数の値は hooks/stop.py（scan・_running）と同じ。読み方は、本文のどこにあっても
# 何件あっても拾う点は同じで、次の点が違う: summary の無い task-notification も終わりとみなす、起動は Agent・Task の
# tool_use の結果だけを読む。走っていたかは、数える時点に依らないよう、subagent の transcript の行の時刻と meta.json の
# finished（時刻は meta.json の mtime）で決め、transcript の mtime は読まない（終わりの知らせを読みそこねた agent は、
# 最後の行から ALIVE_SEC の間、本文の問いの後を除いて人の発言を数えさせない）
ALIVE_SEC = 15 * 60  # 人の発言の時刻の ALIVE_SEC 前より後の行が subagent の transcript にあれば、その agent は走っていた
_AGENT_ID = re.compile(r"[A-Za-z0-9_-]+")
_NOTIFICATION = re.compile(r"<task-notification>(.*?)</task-notification>", re.S)
_TASK_ID = re.compile(r"<task-id>\s*([A-Za-z0-9_-]+)\s*</task-id>")  # agent の知らせでは agentId
_SUMMARY = re.compile(r"<summary>(.*?)</summary>", re.S)
_HAND_BACK = re.compile(r'<agent-message from="([A-Za-z0-9_-]+)">')
INTERIM_SUMMARY = "is waiting on its own background work"  # 途中の完了（agent は自分の裏の作業を待っていて、まだ走っている）


def _iso_epoch(ts):
    try:
        return datetime.datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()
    except (AttributeError, ValueError):
        return None


def _text(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(b["text"] for b in content if isinstance(b, dict) and b.get("type") == "text" and isinstance(b.get("text"), str))
    return ""


_BASH_TAGS = ("<bash-input>", "<bash-stdout>", "<bash-stderr>", "<local-command-stdout>", "<local-command-stderr>")
_REMINDER = "<system-reminder>"


def _spoken(content):
    """人の発言の本文のうち、人が打った部分（許可リスト）。bash モードの行は空。list なら system-reminder で始まる
    text の塊を除いた text の塊、文字列なら最初の system-reminder の開きタグより前だけ（閉じタグの文字列は見ない）。"""
    if isinstance(content, list):
        blocks = [b["text"] for b in content if isinstance(b, dict) and b.get("type") == "text" and isinstance(b.get("text"), str)]
        text = "".join(t for t in blocks if not t.lstrip().startswith(_REMINDER))
        whole = "".join(blocks)
    else:
        whole = content if isinstance(content, str) else ""
        text = whole.split(_REMINDER, 1)[0]
    return "" if any(tag in whole for tag in _BASH_TAGS) else text


def _human_row(o):
    """transcript の行が人の発言か。host が書く origin.kind が human のものだけを受ける（許可リスト）。
    入力中に打った発言は user 行、作業中に送った発言は queued_command の attachment に残る。"""
    if not isinstance(o, dict) or o.get("isSidechain") or o.get("isMeta"):
        return False
    if o.get("type") == "user":
        content = (o.get("message") or {}).get("content") if isinstance(o.get("message"), dict) else None
        if isinstance(content, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
            return False
        origin = o.get("origin")
    elif o.get("type") == "attachment" and isinstance(o.get("attachment"), dict) and o["attachment"].get("type") == "queued_command":
        origin = o["attachment"].get("origin")
    else:
        return False
    return isinstance(origin, dict) and origin.get("kind") == "human"


def human_texts(path, spoken=False):
    """(transcript の origin が human の行の本文の並び, 読み飛ばした壊れた行の数)。origin のある行が 1 つも無ければ
    本文の並びは None。読めなければ例外を投げる。origin を含まない行は読まない。origin を含む行が壊れていれば
    読み飛ばして数える（黙って捨てない）。spoken なら本文を人が打った部分（_spoken）だけにする。said.py と heard.py が使う。"""
    pick = _spoken if spoken else _text
    out, has_origin, broken = [], False, 0
    for line in transcript_lines(path):
        if '"origin"' not in line:
            continue
        try:
            o = stages.loads(line, "transcript の行")
        except ValueError:
            broken += 1
            continue
        if not isinstance(o, dict):
            continue
        att = o["attachment"] if isinstance(o.get("attachment"), dict) else {}
        has_origin = has_origin or isinstance(o.get("origin"), dict) or isinstance(att.get("origin"), dict)
        if not _human_row(o) or o.get("isCompactSummary"):
            continue
        if o.get("type") == "attachment":
            text = pick(att.get("prompt"))
        else:
            text = pick(o["message"].get("content")) if isinstance(o.get("message"), dict) else ""
        if text.strip():
            out.append(text)
    return (out if has_origin else None), broken


def write_texts(target, texts):
    """人の発言の並びを target に書く。同時に走っても、置き換えは 1 回で完結する（一時ファイルに書いてから置き換える）。"""
    target.parent.mkdir(parents=True, exist_ok=True)
    body = "".join(f"## 発言 {i}\n\n{t}\n\n" for i, t in enumerate(texts, 1))
    fd, tmp = tempfile.mkstemp(dir=target.parent, prefix=".said-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as h:
            h.write(body)
        os.replace(tmp, target)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def _results(content):
    """tool_result の (tool_use_id, 本文) の並び。"""
    out = []
    for b in content if isinstance(content, list) else []:
        if isinstance(b, dict) and b.get("type") == "tool_result":
            c = b.get("content")
            tid = b.get("tool_use_id")
            out.append((tid if isinstance(tid, str) else None, c if isinstance(c, str) else _text(c)))
    return out


class Overdue(Exception):
    """Stop hook の 1 回の予算（時刻）を過ぎた。"""


def transcript_lines(path, deadline=None):
    """transcript を 1 行ずつ返す。b"\\n" だけで割る（本文の U+2028 や \\r で割らない）。
    deadline（time.monotonic() の時刻）を過ぎたら Overdue を投げる。"""
    with open(path, "rb") as f:
        for raw in f:
            if deadline is not None and time.monotonic() > deadline:
                raise Overdue()
            yield raw.rstrip(b"\n").decode("utf-8", errors="replace")


def _unquoted(cmd):
    """引用符（'…'・"…"）の中を空白に置き換える。閉じない引用符はそのまま残す。1 文字ずつ 1 回だけ読む。"""
    out, i, n = [], 0, len(cmd)
    while i < n:
        c = cmd[i]
        if c == "\\":
            out.append(cmd[i:i + 2])
            i += 2
        elif c in "'\"":
            j = i + 1
            while j < n and cmd[j] != c:
                j += 2 if c == '"' and cmd[j] == "\\" else 1
            if j < n:
                out.append(" " * (j + 1 - i))
                i = j + 1
            else:
                out.append(c)
                i += 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def _polls(inp):
    cmd = inp.get("command") if isinstance(inp.get("command"), str) else ""
    if inp.get("run_in_background") is True and _LONE_SLEEP.fullmatch(cmd):  # 起こし直しの timer（手順の例外）は数えない
        return False
    cmd = _unquoted(cmd)  # 引用符の中の sleep・until・while は、待つコマンドではなく文字列
    loop = _LOOP.search(cmd)
    return bool(loop and _LOOP_SLEEP.search(cmd, loop.end())) or any(int(m.group(1)) >= POLL_SEC for m in _SLEEP_SEC.finditer(cmd))


def _record(line):
    """transcript の 1 行を record（dict）にする。壊れた行・dict でない行・subagent の行は None。"""
    try:
        r = stages.loads(line, "transcript")
    except ValueError:
        return None
    return r if isinstance(r, dict) and not r.get("isSidechain") else None


def pushed_streak(path, text, deadline=None):
    """最後の人の発言（_human が人と見分けるもの）より後の Stop hook の押し返しのうち、text を含むものが後ろから続けて何回あるか。
    text を含まない押し返しで数え直す。読めなければ OSError、deadline を過ぎれば Overdue を投げる。"""
    streak = 0
    for line in transcript_lines(path, deadline):
        r = _record(line)
        m = r.get("message") if r else None
        content = m.get("content") if isinstance(m, dict) else None
        if r is None or r.get("type") != "user" or _results(content):
            continue
        body = _text(content).strip()
        if body.startswith("Stop hook feedback"):
            streak = streak + 1 if text in body else 0
        elif body and _from_human(r) and not body.startswith(_NOT_HUMAN) and not _HAND_BACK.search(body):
            streak = 0
    return streak


def counter_evidence_ran(path, deadline=None):
    """最後の人の発言（pushed_streak と同じ見分け方）より後に、反証探し役（subagent_type の最後の `:` の後ろが counter-evidence）を
    前景で（run_in_background が true・"true" でなく）起動した Agent・Task の tool_use があるか。
    読めなければ OSError、deadline を過ぎれば Overdue を投げる。"""
    found = False
    for line in transcript_lines(path, deadline):
        r = _record(line)
        m = r.get("message") if r else None
        content = m.get("content") if isinstance(m, dict) else None
        if r is None:
            continue
        if r.get("type") == "assistant":
            for b in content if isinstance(content, list) else []:
                inp = b.get("input") if isinstance(b, dict) and isinstance(b.get("input"), dict) else {}
                if (isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") in ("Agent", "Task")
                        and str(inp.get("subagent_type") or "").rsplit(":", 1)[-1] == "counter-evidence"
                        and inp.get("run_in_background") not in (True, "true")):
                    found = True
        elif r.get("type") == "user" and not _results(content):
            body = _text(content).strip()
            if body and _from_human(r) and not body.startswith(_NOT_HUMAN) and not _HAND_BACK.search(body):
                found = False
    return found


def _started(st, r, since):
    """since があれば、その時刻の行から数え始める。まだ数え始めていなければ False。"""
    if since is None or st["on"]:
        return True
    at = _iso_epoch(r.get("timestamp"))
    if at is None or at < since:
        return False
    st["on"] = True
    return True


def _tool_use(st, b):
    inp = b.get("input") if isinstance(b.get("input"), dict) else {}
    bid = b.get("id") if isinstance(b.get("id"), str) else None  # 文字列でない id は読まない
    if bid and b.get("name") == "Bash" and "autopilot.py" in str(inp.get("command", "")):
        st["own"][bid] = True
    if not st["on"]:
        return
    st["tools"] += 1
    if bid and b.get("name") in ("Agent", "Task"):  # 手順の C は前景で起動して結果を読むと約束する
        st["agents"][bid] = inp.get("run_in_background") in (False, "false")  # 前景を明示したか（Desktop は文字列で残す）
        if str(inp.get("subagent_type") or "").startswith(SPEC_AGENT_PREFIX):
            st["spec_agents"].add(bid)  # 走る間の人の発言は、どの型の agent でも数えないが、裏で走った agent に数えるのはこの型だけ
    if b.get("name") == "AskUserQuestion":
        st["counts"]["承認後に人へ問い"] += 1
    elif b.get("name") == "Bash" and _polls(inp):
        st["counts"]["待ちの poll"] += 1
    cmd = str(inp.get("command", ""))
    if st["since"] is None and b.get("name") == "Bash" and bid and _runs_finish(cmd):
        st["marks"][bid] = dict(st["counts"])  # この自走の終わり。失敗して回し直したら、最後のもので閉じる。結果が使い方の出力なら取り消す
        st["helps"][bid] = _finish_helps(cmd).count(True)


def _runs_finish(cmd):
    """コマンドに、help の引数の無い done・block の文があるか。"""
    return False in _finish_helps(cmd)


def _finish_helps(cmd):
    """コマンドの done・block の文（当たった位置から次の ;・&&・||・|・改行まで）ごとに、help の引数が付いているかを並べる。"""
    bare = _unquoted(cmd)  # 長さを変えないので、cmd の位置で読める
    out = []
    for m in _FINISH_CMD.finditer(cmd):
        end = _STATEMENT_END.search(bare, m.end())
        out.append(bool(_HELP_ARG.search(bare[m.end():end.start() if end else len(bare)])))
    return out


def _asks(text):
    """本文が問い（末尾の空白・強調・閉じ括弧を除いて ？・? で終わる）か。後ろから 1 文字ずつ読む（正規表現の後戻りをしない）。"""
    i = len(text)
    while i and (text[i - 1].isspace() or text[i - 1] in _QUESTION_TAIL):
        i -= 1
    return i > 0 and text[i - 1] in "？?"


def question_lines(text):
    """本文から問いの行（末尾の空白・強調・閉じ括弧を除いて全角の ？ で終わる行）を、原文のまま並べる。
    コードブロックの中の行、先頭の空白の後が > の引用の行、| の表の行は読み飛ばす。"""
    out, fenced = [], False
    for line in text.split("\n"):
        s = line.strip()
        if s.startswith("```"):
            fenced = not fenced
        elif not fenced and not s.startswith((">", "|")) and s.rstrip(_QUESTION_TAIL + " \t\u3000").endswith("？"):
            out.append(s)
    return out


def last_reply(path, deadline=None):
    """最後の assistant の行（subagent の行を除く）の本文。無ければ空。読めなければ OSError、deadline を過ぎれば Overdue を投げる。"""
    text = ""
    for line in transcript_lines(path, deadline):
        r = _record(line)
        m = r.get("message") if r and r.get("type") == "assistant" else None
        if isinstance(m, dict):
            text = _text(m.get("content"))
    return text


def _assistant(st, m, content):
    for b in content if isinstance(content, list) else []:
        if isinstance(b, dict) and b.get("type") == "tool_use":
            _tool_use(st, b)
    st["ended"] = m.get("stop_reason") == "end_turn"
    if st["on"] and st["ended"] and _asks(_text(content)):
        st["asked"] = True  # 本文の問いで turn を終えた。次の人の発言を読むまで残す（Stop hook の押し返し・知らせでは消えない）


def _ran_in_background(st, r, status, tid):
    """前景のはずの agent が裏で走ったか。Desktop は前景を明示しても必ず裏で走らせるので、明示したものは数えない。"""
    return bool(st["on"] and tid in st["spec_agents"] and status == "async_launched"
                and not (st["agents"][tid] and r.get("entrypoint") == "claude-desktop"))


def _close(st):
    """今の窓の件数（done・block のコマンドで控えたものがあれば控え）を total に足し、窓ごとの状態を空にする。
    前の自走の本文の問い・確認待ちは、次の自走に持ち越さない。走っている agent（running・agents・spec_agents）は、窓を閉じても
    走っているので残す（次の窓の間の人の発言も、終わりの知らせまでは問いへの返事ではない）。"""
    for k, v in (next(reversed(st["marks"].values()), None) or st["counts"]).items():
        st["total"][k] += v
    st.update(counts=dict.fromkeys(ANOMALY_KINDS, 0), marks={},
              tools=0, streak=0, waiting=False, ended=False, asked=False)


def _own_output(st, body, since):
    """autopilot.py の出力 1 件を読む。since があるとき、done の出力なら True。
    since が無いときは、窓の中の approve の出力で窓を閉じて新しい窓を開き、done の出力では返さない（窓の終わりは done・block のコマンドの行）。"""
    if not st["on"]:
        st["on"] = since is None and bool(APPROVED_OUT.search(body))
    elif since is None and APPROVED_OUT.search(body):
        _close(st)
    elif DONE_OUT.search(body):
        return since is not None
    elif WAIT_OUT.search(body):
        st["waiting"] = True
    elif RESUME_OUT.search(body):
        st["waiting"] = False
    return False


def _tool_results(st, r, content, since):
    """tool の結果の行を読む。since があるとき、done の出力を見たら True。"""
    res = r.get("toolUseResult") if isinstance(r.get("toolUseResult"), dict) else {}
    for tid, body in _results(content):
        if tid in st["marks"] and len(_USAGE_OUT.findall(body)) > st["helps"][tid] and not _FINISHED_OUT.search(body):
            del st["marks"][tid]  # help の文の分を超える使い方の行は、done・block の使い方の誤り。done・block は回っていない
        if _ran_in_background(st, r, res.get("status"), tid):
            st["counts"]["裏で走った agent"] += 1
        agent = res.get("agentId") if tid in st["agents"] and res.get("status") == "async_launched" else (
            res.get("resumedAgentId") if res.get("success") is True else None)
        if st["on"] and isinstance(agent, str) and _AGENT_ID.fullmatch(agent):
            st["running"].add(agent)  # 終わりの知らせまでは、main が待って turn を終えてよい
            st["started"][agent] = _iso_epoch(r.get("timestamp")) or 0.0  # 起動・再開より前の finished は終わりとみなさない
            st["interim"].pop(agent, None)
        if st["own"].get(tid) and _own_output(st, body, since):
            return True
    return False


def _finish(st, r):
    """裏で走った agent の終わりを読む。知らせは user の行の本文か queued_command の attachment の prompt で届き、
    task-notification（task-id が agentId。途中の完了を除く）か hand-back（<agent-message from>）の形をとる。本文に印の無い
    peer の行（途中の連絡など）は、origin の from があっても終わりとみなさない。
    範囲: 承認後に人へ問い の数え方だけ（裏の agent が走る間の人の発言を、main が本文の問いで turn を終えた後を除いて数えない）。
    想定する脅威: 事故だけ（transcript は手元の Claude Code が書く。敵対的に作った行は考えない）。
    やらないこと: ほかの異常の型の数え方と、hooks/stop.py の判定は変えない。"""
    if not st["running"]:
        return
    m = r.get("message") if isinstance(r.get("message"), dict) else {}
    att = r.get("attachment") if isinstance(r.get("attachment"), dict) else {}
    text = _text(m.get("content")) if r.get("type") == "user" else (
        att.get("prompt") if att.get("type") == "queued_command" and isinstance(att.get("prompt"), str) else "")
    ended = set(_HAND_BACK.findall(text))
    for note in _NOTIFICATION.findall(text):
        task, summary = _TASK_ID.search(note), _SUMMARY.search(note)
        if not task:
            continue
        if summary and summary.group(1).strip().endswith(INTERIM_SUMMARY):
            st["interim"][task.group(1)] = _iso_epoch(r.get("timestamp")) or 0.0  # 途中の完了の後の finished は終わりとみなさない
        else:
            ended.add(task.group(1))
    st["running"] -= ended


def agent_state(path, interim, started, deadline=None):
    """subagent の記録を読む st（Stop hook と anomalies が同じ形で作る）。subagents は transcript と同じ session id の側、
    project は同じ project の全 session id の側を探す元。interim・started は scan が読んだ途中の完了と起動・再開の時刻。"""
    p = Path(path)
    return {"subagents": p.parent / p.stem / "subagents", "project": p.parent, "interim": interim, "started": started,
            "rows": {}, "deadline": deadline}


def _copies(st, name):
    """同じ名前の記録の写し（host は 1 つの agent の記録を、複数の session id のディレクトリに写すことがある）。
    同じ project の `*/subagents/agent-*` は、st ごとに 1 回だけ glob して索引にする（agent ごとに glob すると予算を超える）。"""
    if not st.get("project"):
        return []
    if "index" not in st:
        index = {}
        try:
            for p in st["project"].glob("*/subagents/agent-*"):
                index.setdefault(p.name, []).append(p)
        except OSError:
            pass
        st["index"] = index
    return st["index"].get(name, [])


def _agent_file(st, name):
    """subagent の記録のファイル。同じ名前の写しのうち、いちばん大きいもの（jsonl は追記だけで、写しは写した時点の中身なので、
    いちばん大きい写しが中身もいちばん新しい。大きさが同じなら更新が新しいもの、それも同じなら path が後のもの）。
    写しが無ければ transcript と同じ session id の側の path。"""
    best = None
    for p in _copies(st, name):
        try:
            s = p.stat()
        except OSError:
            continue
        key = (s.st_size, s.st_mtime, str(p))
        if best is None or key > best[0]:
            best = (key, p)
    return best[1] if best else st["subagents"] / name


def _finished_at(st, agent):
    """meta.json（_agent_file が選んだ写し）の finished が真なら、終わった時刻。写した時刻でずらさないよう、中身が同じ写しのうち
    いちばん古い mtime にする。起動・再開より前のものと、途中の完了の知らせが最後に届いた agent のもの（host は途中でも
    finished を書く）は終わりとみなさず None。stop.py の _running もこれで終わりを決める。"""
    if agent in st["interim"]:
        return None
    name = f"agent-{agent}.meta.json"
    meta = _agent_file(st, name)
    try:
        text = meta.read_text(encoding="utf-8")
        d = stages.loads(text, "meta.json")
    except (OSError, ValueError):
        return None
    if not isinstance(d, dict) or d.get("finished") in (None, False):
        return None
    times = []
    for p in _copies(st, name) or [meta]:
        try:
            if p == meta or p.read_text(encoding="utf-8") == text:
                times.append(p.stat().st_mtime)
        except (OSError, ValueError):
            continue
    at = min(times, default=None)
    return None if at is None or at < st["started"].get(agent, 0.0) else at


def _last_row(st, agent):
    """subagent の transcript の行の時刻（timestamp）の最後。行が無い・読めなければ None。transcript の mtime は読まない。"""
    if agent not in st["rows"]:
        last = None
        try:
            for line in transcript_lines(_agent_file(st, f"agent-{agent}.jsonl"), st["deadline"]):
                try:
                    row = stages.loads(line, "transcript")
                except ValueError:
                    continue
                at = _iso_epoch(row.get("timestamp")) if isinstance(row, dict) else None
                if at is not None and (last is None or at > last):
                    last = at
        except OSError:
            pass
        st["rows"][agent] = last
    return st["rows"][agent]


def _alive(st, r):
    """人の発言の時点で走っていた agent があるか。meta.json の finished が発言より前なら終わっている（後なら走っていた）。
    finished が無ければ、subagent の transcript に、発言の ALIVE_SEC 前より後の行（発言の後の行も）があるものだけを数える
    （Stop hook は発言の直後に数えるので、走っていても書いていない間がある。ALIVE_SEC より前に知らせを残さず消えた agent・
    行の無い agent は走っていない）。"""
    at = _iso_epoch(r.get("timestamp"))
    if at is None or not st["running"]:
        return False
    for agent in st["running"]:
        end = _finished_at(st, agent)
        if end is not None:
            if end >= at:
                return True
            continue
        last = _last_row(st, agent)
        if last is not None and last >= at - ALIVE_SEC:
            return True
    return False


def _from_human(r):
    """isMeta でなく、origin があれば kind が human の行（origin の無い transcript は headless などで、今までどおり人に数える）。"""
    origin = r.get("origin")
    return not r.get("isMeta") and (not isinstance(origin, dict) or origin.get("kind") == "human")


def _human(st, r, content):
    """tool の結果を含まない user の行（人の発言・Stop hook の押し返し）を読む。"""
    text = _text(content).strip()
    if text.startswith("Stop hook feedback"):
        st["streak"] = st["streak"] + 1 if st["tools"] == 0 else 0
        if st["streak"] == EMPTY_BLOCKS:
            st["counts"]["空の turn の block"] += 1
    elif text and _from_human(r) and not text.startswith(_NOT_HUMAN) and not _HAND_BACK.search(text):
        if st["ended"] and not st["waiting"]:
            alive = not st["asked"] and _alive(st, r)
            at = _iso_epoch(r.get("timestamp"))
            if at is not None:
                st["asks"]["alive" if alive else "counted"].append(at)
            st["counts"]["承認後に人へ問い"] += not alive
        st["asked"] = False
    if text:
        st["tools"], st["ended"] = 0, False


def anomalies(path, since=None, deadline=None, asks=None):
    """型ごとの件数を返す。since（epoch）があればその時刻から done の出力までを数える。無ければ transcript の中の
    spec ごとの自走の間（approve の出力から、その spec の done・block のコマンドまで。無ければ次の approve か終わりまで）を数えて足す。
    approve が見つからなければ None。subagent の行は数えない。読めなければ例外を投げる。
    deadline を過ぎたら Overdue を投げる（途中までの件数は返さない）。asks（dict）を渡すと、人の発言のうち数えたもの（counted）と、
    裏の agent が走っていたので数えなかったもの（alive）の時刻（epoch）の並びを、その dict に入れる。"""
    asks = {} if asks is None else asks
    asks.update(counted=[], alive=[])
    st = {"counts": dict.fromkeys(ANOMALY_KINDS, 0), "total": dict.fromkeys(ANOMALY_KINDS, 0), "marks": {}, "since": since,
          "helps": {},  # done・block のコマンドの id ごとの、help の付いた done・block の文の数
          "on": False, "own": {}, "agents": {}, "spec_agents": set(),
          "tools": 0, "streak": 0,
          "waiting": False,  # wait（1 操作ごとの確認）から resume までの人の返事は、問いに数えない
          "asks": asks,
          **agent_state(path, {}, {}, deadline),  # subagents・project・起動・再開と途中の完了の時刻・subagent の transcript の最後の行の時刻
          "running": set(),  # 裏で走っていて、終わりの知らせがまだの agent。その間の人の発言は、本文の問いの後を除いて問いへの返事ではない
          "ended": False,  # 直前の assistant が turn を終えたか
          "asked": False}  # 最後の人の発言の後に、main が本文の問いで turn を終えたか
    for line in transcript_lines(path, deadline):
        r = _record(line)
        if r is None or not _started(st, r, since):
            continue
        _finish(st, r)
        m = r.get("message") if isinstance(r.get("message"), dict) else {}
        content = m.get("content")
        if r.get("type") == "assistant":
            _assistant(st, m, content)
        elif r.get("type") == "user":  # Stop hook の押し返しは isMeta の行で届くので、ここでは落とさない
            if _tool_results(st, r, content, since):
                break
            if st["on"] and not _results(content):
                _human(st, r, content)
    if not st["on"]:
        return None
    _close(st)
    return st["total"]


def done_anomalies(s, path):
    """done が出す件数。Stop hook の記録（数えた発言のうち、transcript を読み直して走っていたと分かったものを外す）と、done の
    時点までの transcript（path）の数え直しの、型ごとの大きいほう。"""
    counts = dict(s.get("anomalies") or {})
    asks = {}
    try:
        now = anomalies(path, since=float(s["approved_at"]), asks=asks) if path else None
    except (OSError, ValueError, KeyError, TypeError):
        now = None
    stamps = s.get("anomaly_asks")  # Stop hook が数えた人の発言の時刻。無い（この版より前の記録）ときは大きいほうだけ
    if isinstance(stamps, list) and now is not None and ASK_KIND in counts:
        counts[ASK_KIND] = max(0, counts[ASK_KIND] - sum(t in asks["alive"] for t in stamps))  # 走っていたと分かった発言を外す
    for k, v in (now or {}).items():
        counts[k] = max(v, counts.get(k, 0))
    return counts


def anomaly_line(counts):
    hits = [f"{k} {v}" for k, v in counts.items() if v]
    return "、".join(hits) if hits else "なし"


def cmd_anomalies(a):
    for p in a.paths:
        try:
            c = anomalies(p)
        except OSError as e:
            print(f"{p}: 読めない（{type(e).__name__}）")
            continue
        print(f"{p}: 承認なし" if c is None else f"{p}: " + "、".join(f"{k} {v}" for k, v in c.items()))
    return 0


def _waiting_tool(b):
    """待ちを続けるだけの tool（Stop hook が促す裏の sleep のタイマー・TaskStop）。何もしないで起きた回の「何もしない」に数える。"""
    inp = b.get("input") if isinstance(b.get("input"), dict) else {}
    cmd = inp.get("command")
    return b.get("name") == "TaskStop" or (b.get("name") == "Bash" and inp.get("run_in_background") is True
                                            and isinstance(cmd, str) and _LONE_SLEEP.fullmatch(cmd) is not None)


def main_usage(path, since):
    """since（epoch）から後の main の入力トークン（input・cache の読み・cache の書きの和。同じ message の行は 1 回）と呼び出しの回数、
    人でない知らせ（origin の kind が human でない行。task-notification・タイマーなど）で起きた回と、そのうち待ちを続ける tool のほかを呼ばずに
    次の発言か知らせまでで終えた回（何もしないで起きた回）。path が無ければ None。読めなければ例外を投げる。"""
    if not path:
        return None
    u = {"input_tokens": 0, "calls": 0, "wakes": 0, "idle_wakes": 0}
    seen, woke, tools, origins = set(), False, 0, False
    for line in transcript_lines(path):
        r = _record(line)
        origins |= isinstance((r or {}).get("origin"), dict)  # headless かは窓の外の行（承認の発言など）も見て決める
        t = _iso_epoch(r.get("timestamp")) if r else None
        if t is None or t < since:
            continue
        m = r.get("message") if isinstance(r.get("message"), dict) else {}
        content, origin = m.get("content"), r.get("origin")
        if r.get("type") == "assistant":
            tools += sum(isinstance(b, dict) and b.get("type") == "tool_use" and not _waiting_tool(b) for b in (content if isinstance(content, list) else []))
            use = m.get("usage")
            if isinstance(use, dict) and (m.get("id") is None or m.get("id") not in seen):
                seen.add(m.get("id"))
                u["calls"] += 1
                u["input_tokens"] += sum(v for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
                                         if isinstance(v := use.get(k), int))
        elif r.get("type") == "user" and not _results(content) and not r.get("isCompactSummary") and (_from_human(r) or isinstance(origin, dict)):
            u["idle_wakes"] += woke and tools == 0
            woke, tools = isinstance(origin, dict) and origin.get("kind") != "human", 0
            u["wakes"] += woke
    u["idle_wakes"] += woke and tools == 0
    if not origins:  # headless（claude -p）の transcript は origin を書かず、起きた回を見分けられない
        u.update(wakes=None, idle_wakes=None)
    return u


def done_usage(s, path):
    """承認から done までの main の量（何もしないで起きた回を含む）。読めなければ None。"""
    try:
        return main_usage(path, float(s["approved_at"]))
    except (OSError, ValueError, KeyError, TypeError):
        return None


def usage_line(u):
    if not isinstance(u, dict):
        return "計っていない"
    woke = "は計っていない" if u["wakes"] is None else f" {u['wakes']}（何もしないで {u['idle_wakes']}）"
    return f"入力 {u['input_tokens']} トークン（呼び出し {u['calls']} 回）、起きた回{woke}"
