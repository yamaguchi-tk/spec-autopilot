#!/usr/bin/env python3
"""spec-autopilot 0.2.0 の機械。合意の節（要点・目的・課題・期待する動作・QA 方法・先に決めること・自走の範囲）の承認 → 受入テストの lock → 実装 → 評価 → check → マージ → QA。期待する動作が全部 QA で確かめられるまで、次の PR を続ける。出口は check（決定論）が決める。

  autopilot.py lint <dir>                         spec.md の節・番号（D・B）・人の作業の行と、「マージ・デプロイ・QA まで」のデプロイの 2 行（起動は待つ書き方、確かめは workflow のファイル名）の検査。通ると要点と自走の範囲を表示
  autopilot.py approve <dir> --by human|--by-advisor   承認と合意の節の sha を state.json に記録。人が承認した合意の節の変更は --by human だけ
  autopilot.py lock <dir>                         受入テストが HEAD で落ちることを確かめ、守るファイルとコマンドを記録。lock の打ち直しは advisor の可が要る（不可なら所見に沿って直して見せ直す）。merged の spec に打つと次の PR が始まる
  autopilot.py check <dir>                        受入テスト・守るファイル・逃げ道・評価・CI を見て、全部満たせば HEAD の green を記録（範囲が「PR まで」なら done も）
  autopilot.py review <dir> --high <件数>         評価役の 1 回の結果を記録。同じ PR で high が 2 回以上になったら、設計を変えることと fable-advisor への相談を案内する
  autopilot.py merge <dir>                        範囲が「マージまで」か「マージ・デプロイ・QA まで」で、今の HEAD の green があればマージして phase を merged にする
  autopilot.py qa <dir>                           マージの後、期待する動作の全部に qa.md の `- B<n>: 満たす` を求め、全部満たせば done を記録（「マージ・デプロイ・QA まで」はデプロイの workflow を先に待つ。マージで起動しなかった workflow は、マージより前の最新の実行が成功なら進む）
  autopilot.py block <dir> --reason <理由>        人に戻す
  autopilot.py resume <dir>                       block の後に人の返事があり、合意の節が同じなら、承認し直さずに block の前の段階へ戻す（承認・lock・評価・check の記録を残す）
  autopilot.py runs [--first N]                   runs.jsonl から最初の N 本（既定 5）の分数・予算超え・人に戻した回数と理由（block）・承認の後の人の発言の数を出す（dir は取らない）

承認から先は state.json（spec のディレクトリ。git には入れない）が持つ。approve・done・block・resume・merged と、承認の後の人の発言（prompt）の行は runs.jsonl に版数・承認の時刻（approved_at）・承認からの分数つきで書く。
承認は合意の節の sha だけに結ぶ。要件・物差し・影響範囲などは承認の後に PR ごとに書き換えてよい。
check は CI が pending なら「CI を待つ」と出して rc 3 で終わり、その HEAD の待ちを state.json の wait に記録する。
`## 物差し` の節が無い spec（0.1.x で承認した spec）は、lint・approve・check が断る。
"""
import argparse
import json
import os
import re
import shlex
import statistics
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core  # noqa: E402
import ruler  # noqa: E402

SECTIONS = ruler.AGREEMENT + ("要件", "物差し")
BEHAVIOR = re.compile(r"^- (B\d+):", re.M)
FILLED = re.compile(r"^- (B\d+):[ \t]*\S", re.M)
DECISION = re.compile(r"^- (?:D\d+:[ \t]*\S|なし（[^）\s][^）]*）)", re.M)
OLD_FORMAT = "`## 物差し` の節が無い spec は 0.1.x の形。0.1.55 の tag で終えるか、新しい形で書き直す（plugin を v0.1.55 の tag から入れ直すと 0.1.x の spec を終えられる）"
SUMMARY_NAMES = ("できあがるもの", "できないこと", "例")
SCOPE_LINE = re.compile(r"^- 範囲:[ \t]*(\S.*?)[ \t]*$", re.M)
MERGE_SCOPE = "マージまで"
QA_SCOPE = "マージ・デプロイ・QA まで"
QA_LINE = re.compile(r"^- QA(?: (B\d+))?:[ \t]*`([^`]+)`", re.M)
QA_MD_LINE = re.compile(r"^- (B\d+):(.*)$", re.M)
SATISFIED = re.compile(r"[ \t]*満たす(?:[ \t]+—[ \t]*\S.*)?[ \t]*")  # `- B<n>: 満たす` か `- B<n>: 満たす — <結果>`
LAUNCH_LINE = re.compile(r"^- デプロイの起動:[ \t]*(.*?)[ \t]*$", re.M)
DEPLOY_START_SEC = 600  # マージから、デプロイの workflow の実行が始まるまで待つ秒数
CHAINED_START_SEC = 300  # マージの commit のほかの実行が終わってから、workflow_run で起動するデプロイが登録されるまで待つ秒数（CI の直後は、起動するデプロイがまだ一覧に無い）
HUMAN_LINE = re.compile(r"^- 人の作業:(.*)$", re.M)
NONE_WITH_REASON = re.compile(r"[な無]し\s*[（(](.*)[）)]。?")
PLACEHOLDER = re.compile(r"<[^<>]*>")
VERIFY_LINE = re.compile(r"^- デプロイの確かめ:[ \t]*(.*?)[ \t]*$", re.M)


def fail(errors):
    for e in errors:
        print(f"ERROR: {e}")
    return 1


def read_spec(d):
    return (d / "spec.md").read_text(encoding="utf-8")


def summary_lines(text):
    """`## 要点` の節の {名前: 行}（コロンの後が空白だけの行は含めない）。節が無ければ None。"""
    body = core.section(text, "要点")
    if body is None:
        return None
    found = {n: re.search(rf"^- {n}:[^\S\n]*(\S.*?)[^\S\n]*$", body, re.M) for n in SUMMARY_NAMES}
    return {n: m.group(0).rstrip() for n, m in found.items() if m}


def lint_errors(text):
    errors = [f"spec.md に `## {name}` の節が無い" for name in SECTIONS if core.section(text, name) is None]
    found = summary_lines(text)
    if found is not None:
        errors += [f"`## 要点` に `- {n}: <中身>` の行が無いか、中身が空" for n in SUMMARY_NAMES if n not in found]
    decisions, expected, method = (core.section(text, n) for n in ("先に決めること", "期待する動作", "QA 方法"))
    if decisions is not None and not DECISION.search(decisions):
        errors.append("`## 先に決めること` に `- D<n>: <決めたこと>` か `- なし（<理由>）` の行が無い")
    behaviors = list(dict.fromkeys(BEHAVIOR.findall(expected or "")))
    if expected is not None and not behaviors:
        errors.append("`## 期待する動作` に `- B<n>: <動作>` の行が 1 つも無い")
    errors += [f"`## 期待する動作` の {b} の中身が空（`- {b}: <動作>` を 1 行で書く）" for b in behaviors if b not in FILLED.findall(expected)]
    if method is not None:
        errors += [f"`## QA 方法` に {b} の行が無いか、中身が空（`- {b}: <確かめる方法>`）" for b in behaviors if b not in FILLED.findall(method)]
    if core.section(text, "物差し") is None:
        errors.append(OLD_FORMAT)
    else:
        errors += row_errors(text)
    return errors


def row_errors(text):
    """物差しの行が無い要件の ERROR。要件は承認の後も書き換えるので、check も見る。"""
    rows = set(ruler.ROW_LINE.findall(core.section(text, "物差し") or ""))
    return [f"`## 物差し` に {rid} の行が無い（`- {rid}: \\`<受入テストのコマンド>\\`` か `- {rid}: なし（<理由>）`）"
            for rid in dict.fromkeys(ruler.ROW_LINE.findall(core.section(text, "要件") or "")) if rid not in rows]


def scope_of(text):
    m = SCOPE_LINE.search(core.section(text, "自走の範囲") or "")
    return m.group(1) if m else None


def old_format(text):
    return core.section(text, "物差し") is None


def human_work_errors(text):
    """人の作業の行が無い spec の ERROR。lint と、新しい合意を承認する approve だけが見る（lock・check・merge・qa と、合意を変えない承認し直しは止めない）。"""
    m = HUMAN_LINE.search(core.section(text, "自走の範囲") or "")
    value = re.sub(r"[*「」]", "", m.group(1)).strip(" \t\u3000`") if m else ""
    if value.startswith(("なし", "無し")):  # 「なし」で始まる行は、理由の付いた形だけを通す
        none = NONE_WITH_REASON.fullmatch(value)
        value = none.group(1).strip() if none else ""
    if re.search(r"\w", value) and not PLACEHOLDER.fullmatch(value):
        return []
    return ["`## 自走の範囲` に `- 人の作業: <人にしかできない作業と許可>` か `- 人の作業: なし（<理由>）` の行が無いか、中身か理由が空。QA の入口・ログイン・権限を試してから書く"]


def scope_value_errors(text):
    """範囲の行が無い・空・3 つの値のどれとも完全に一致しない spec の ERROR。lint と、新しい合意を承認する approve だけが見る（deploy_line_errors と同じ）。
    check・merge・qa は完全一致で比べ、外れた値を「PR まで」と同じに扱うので、人が広い範囲を許したつもりでも PR で止まる。"""
    value = scope_of(text)
    if value in ("PR まで", MERGE_SCOPE, QA_SCOPE):
        return []
    read = "行が無いか空" if value is None else "「" + "".join(c if c.isprintable() else c.encode("unicode_escape").decode() for c in value) + "」"  # 全角空白など見えない文字だけをエスケープする
    return [f"`## 自走の範囲` の `- 範囲:` の行が無い・空・決まった値と一致しない（読んだ値: {read}）。「PR まで」「{MERGE_SCOPE}」「{QA_SCOPE}」のどれかだけを書く（説明は別の行に書く。説明を付けると、check・merge・qa は「PR まで」と同じに扱う）"]


def deploy_line_errors(text):
    """範囲が「マージ・デプロイ・QA まで」の spec の、デプロイの 2 行の ERROR。lint と、新しい合意を承認する approve だけが見る（human_work_errors と同じ）。
    起動が「なし」だと失敗したデプロイを見ずに QA が回り、表示名は同じ名前の workflow が 2 つあると読めない。"""
    if scope_of(text) != QA_SCOPE:
        return []
    area = core.section(text, "自走の範囲") or ""
    launch, verify = LAUNCH_LINE.search(area), VERIFY_LINE.search(area)
    names = [n.strip() for n in verify.group(1).split("、") if n.strip()] if verify else []
    errors = []
    if launch is None or not launch.group(1) or launch.group(1).startswith("なし"):
        errors.append("`## 自走の範囲` の `- デプロイの起動:` が無い・空・「なし」で始まる。「マージ・デプロイ・QA まで」はデプロイを待つので、`- デプロイの起動: マージで自動（push の workflow）` か `手で起動する（workflow_dispatch）` のように書く。デプロイを待たずに確かめられるなら、範囲を「マージまで」にする")
    if not names or not all(n.endswith((".yml", ".yaml")) and not re.search(r"[,，]|\.ya?ml.", n) for n in names):
        errors.append("`## 自走の範囲` の `- デプロイの確かめ:` が空か、`.yml`・`.yaml` で終わらない名前や、`、` 以外で区切った名前を含む。workflow のファイル名（`deploy.yml` など。同じ表示名が 2 つあると読めない）を `、` だけで区切って書く")
    return errors


def cmd_lint(a):
    text = read_spec(a.dir)
    errors = lint_errors(text) + human_work_errors(text) + scope_value_errors(text) + deploy_line_errors(text)
    if errors:
        return fail(errors)
    print("OK: spec.md の節と物差しの行がそろっている")
    print("\n".join(summary_lines(text).values()))
    print("## 自走の範囲" + core.section(text, "自走の範囲").rstrip())
    return 0


def human_error(after, what):
    """会話の記録（hook が書いた記録の transcript_path）に、after の時刻（what で名指しする）より後の人の発言があるか。"""
    f = core.prompt_file(os.environ.get("CLAUDE_CODE_SESSION_ID"))
    try:
        path = json.loads(f.read_text(encoding="utf-8"))["transcript_path"] if f else None
    except (OSError, ValueError, KeyError, TypeError):
        path = None
    ask = "人に示して、普通の文で返事をもらってから打つ（スラッシュコマンドだけの返事と headless の入力は人の発言に数えない）"
    if not isinstance(path, str) or not path:
        return f"人の発言の記録が無い（会話の記録の場所が分からない。{f or 'CLAUDE_CODE_SESSION_ID'} の記録が無いか、transcript_path が無い）。{ask}"
    read = []
    for p in core.transcripts(path):
        try:
            if core.human_spoke_after(p, after):
                return None
            read.append(str(p))
        except OSError:  # 移った会話では、記録した場所に無いことがある
            continue
    if not read:
        return f"会話の記録 {path} を読めない。{ask}"
    return f"{what}より後の人の発言が記録されていない（会話の記録 {'、'.join(read)} に無い）。{ask}。予約・agent の報告や通知も数えない。Claude Code 2.1.204 以降が要る"


def blocked_after_merge(s):
    """マージの後、次の PR の lock の前に block した記録か。"""
    return bool(s.get("merged")) and (s.get("ruler") or {}).get("at", 0) <= s["merged"].get("at", 0)


def driver(s):
    """この命令を打った会話。ID が無い・使えない形なら、今の記録のまま。"""
    session = os.environ.get("CLAUDE_CODE_SESSION_ID")
    return session if core.prompt_file(session) else s.get("session")


def start_driving(s):
    """承認の前か終わった spec を進行中にする命令が、phase を変える直前に呼ぶ（進行中だった spec は、命令の始めの drive が残していて、途中で引き継いだ会話を上書きしない）。"""
    if s.get("phase") not in core.ONGOING:
        s["session"] = driver(s)


def cmd_approve(a):
    d = a.dir
    text = read_spec(d)
    errors = lint_errors(text)
    if core.load_state(d).get("agreement_sha256") != ruler.agreement_sha(text):  # 前の版で承認した合意のままの承認し直しには求めない
        errors += human_work_errors(text) + scope_value_errors(text) + deploy_line_errors(text)
    if not errors and not (a.by or a.by_advisor):
        errors = ["承認は `--by human`（人の発言の後）か `--by-advisor`（advisor.md の `承認: 可`）で打つ"]
    if not errors:
        e = human_error((d / "spec.md").stat().st_mtime, "spec.md の最後の変更") if a.by else core.advisor_error(d)
        errors = [e] if e else []
    if errors:
        return fail(errors)
    by, root, sha = ("human" if a.by else "advisor"), core.repo_root(d), ruler.agreement_sha(text)
    snap = {}

    def record(s):
        human = s.get("human_agreement_sha256")
        if not a.by and (human not in (None, sha) or (human is None and s.get("approved_by") == "human")):
            raise RuntimeError("人が承認した合意の節が変わった（か、人が承認した記録に合意の節の sha が無い）。advisor は承認できない。人に示して返事を受けてから `--by human` で打つ")
        merged = s.get("phase") in ("merged", "blocked") and blocked_after_merge(s)
        for k in ("green", "blocked", "done_at"):
            s.pop(k, None)
        start_driving(s)
        snap["previous"] = s.get("approved_at")
        s.update(phase="merged" if merged else "building", approved_at=time.time(), approved_by=by, agreement_sha256=sha, start=core.head_of(root), reviews=[])
        if a.by:  # 人が合意した事実は、advisor が承認し直しても残す（advisor が合意の節を変えて通る抜け道を塞ぐ）
            s["human_agreement_sha256"] = sha
        snap["state"] = dict(s)
    try:
        core.update(d, record)
    except RuntimeError as e:
        return fail([str(e)])
    core.log("approve", d, snap["state"], by=by, previous=snap["previous"],
             counted=bool(core.specs_file(os.environ.get("CLAUDE_CODE_SESSION_ID"))))
    print(f"承認を記録した（{by}）。受入テストを commit したら `autopilot.py lock {d}` を打つ")
    return 0


def load_building(d, phases=("building",)):
    """(state, ERROR の一覧)。承認していない・blocked・節の無い spec は ERROR。"""
    text = read_spec(d)
    if old_format(text):
        return None, [OLD_FORMAT]
    s = core.load_state(d)
    if s.get("phase") not in phases:
        return None, [f"承認した spec（phase={'/'.join(phases)}）に打つ（今は phase={s.get('phase')}）"]
    return s, []


def cmd_lock(a):
    d = a.dir
    s, errors = load_building(d, ("building", "merged"))
    errors = errors or lint_errors(read_spec(d))
    p = ruler.parse(read_spec(d)) if not errors else None
    rec = None
    if not errors:
        errors, rec = ruler.lock(d, s, p)
    if errors:
        return fail(errors)

    def record(cur):
        if cur.get("approved_at") != s.get("approved_at") or cur.get("phase") != s.get("phase"):
            raise RuntimeError("lock を回す間に承認か phase が変わった。もう一度 lock する")
        cur["ruler"] = rec
        cur.pop("green", None)
        if cur["phase"] == "merged":  # 次の PR の始まり。承認とマージの記録は残し、評価・待ちを空にする
            cur.update(phase="building", reviews=[])
            cur.pop("wait", None)
    try:
        core.update(d, record)
    except RuntimeError as e:
        return fail([str(e)])
    print(f"lock した（HEAD {rec['sha'][:8]}、守るファイル {len(rec['files'])} 本、コマンド {len(rec['commands'])} 本）")
    return 0


def ci_errors(root, tip):
    """(ERROR の一覧, CI が pending か)。`gh pr checks` は PR の head の結果なので、head が今の HEAD のときだけ読む。"""
    try:
        v = subprocess.run(["gh", "pr", "view", "--json", "headRefOid", "--jq", ".headRefOid"], cwd=root, capture_output=True, text=True, timeout=120)
        if v.returncode != 0:
            return [f"PR の head を `gh pr view` で読めない（終了コード {v.returncode}）: {' '.join((v.stdout + v.stderr).split())[-200:]}"], False
        pushed = v.stdout.strip()
        if pushed and pushed != tip:
            return [f"PR の head（{pushed[:8]}）が今の HEAD（{tip[:8]}）と違う。push してから、その CI が終わるのを待つ"], False
        r = subprocess.run(["gh", "pr", "checks"], cwd=root, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as e:
        return [f"PR の CI を `gh` で読めない（{type(e).__name__}）"], False
    if r.returncode == 0:
        return [], False
    rows = [c for c in (line.split("\t") for line in r.stdout.splitlines()) if len(c) >= 2]
    bad = [f"{c[0]}（{c[1]}）" for c in rows if c[1] not in ("pass", "skipping", "pending")]
    if not bad and any(c[1] == "pending" for c in rows):
        return [], True
    detail = ", ".join(bad) or " ".join((r.stdout + r.stderr).split())[-200:]
    return [f"PR の CI が全部 pass ではない（`gh pr checks` が終了コード {r.returncode}）: {detail}"], False


def stale_reply_errors(root, tip):
    """PR の inline のスレッドで、人が名指しした commit の直しが今の HEAD で全部消えているものの ERROR の一覧。PR が無ければ判定しない。"""
    try:
        v = subprocess.run(["gh", "pr", "view", "--json", "number", "--jq", ".number"], cwd=root, capture_output=True, text=True, timeout=120)
        if v.returncode != 0:
            return [f"PR の番号を `gh pr view --json number` で読めない（終了コード {v.returncode}）: {' '.join((v.stdout + v.stderr).split())[-200:]}。読み直してから、もう一度 check を打つ"]
        number = v.stdout.strip()
        if not number.isdigit():
            return []
        endpoint = f"repos/{{owner}}/{{repo}}/pulls/{number}/comments"
        r = subprocess.run(["gh", "api", endpoint, "--paginate", "--jq", ".[]"], cwd=root, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as e:
        return [f"PR の inline のコメントを `gh` で読めない（{type(e).__name__}）。`gh pr view --json number` で PR を確かめ、読み直してからもう一度 check を打つ"]
    unread = f"PR の inline のコメントを読めない。`gh api {endpoint} --paginate` を読み直してから、もう一度 check を打つ"
    if r.returncode != 0:
        return [f"{unread}（終了コード {r.returncode}）: {' '.join(r.stderr.split())[-200:]}"]
    comments = []
    for line in r.stdout.splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError:
            row = None
        if not isinstance(row, dict):
            return [f"{unread}（1 行 1 JSON の object として読めない行がある）"]
        comments.append(row)
    try:
        stale = core.stale_threads(comments, root, tip)
    except core.Unreadable as e:
        return [f"対応済みの返信の検査に要るものを git で読めない: {e}"]
    return [f"スレッドの返信が名指しした commit の直しが、今の HEAD で全部消えている: {t['path']}（{t['url']}、{t['sha']}）。"
            f"元の指摘を読み直し、直し直すか、今どこで成り立つか（ファイルと行、または新しい sha）をそのスレッドに返す" for t in stale]


def check_errors(d, s, p):
    """(ERROR の一覧, 回した HEAD, CI が pending か)。"""
    root = core.repo_root(d)
    if err := ruler.agreement_error(d, s):
        return [err], None, False
    rec, commands = s.get("ruler"), {rid: cmd for rid, (cmd, _) in p["commands"].items()}
    errors = row_errors(read_spec(d))
    try:
        tip = core.head_of(root)
    except RuntimeError as e:
        return [str(e)], None, False
    if commands and not rec:
        errors.append(f"受入テストを commit してから `autopilot.py lock {d}` を打つ（物差しの lock が無い）")
    elif rec and rec.get("section_sha256") != p["sha256"]:
        errors.append(f"物差しが lock の後に変わった。fable-advisor の可を得て `autopilot.py lock {d}` を打ち直す")
    elif rec:
        errors += ruler.guard_errors(root, rec) or ruler.acceptance_errors(root, commands)
    start = ruler.escape_start(rec) if rec else s.get("start") or tip
    errors += ruler.escape_errors(root, start, tip, p["escape"])
    if not core.review_passed(s, tip):
        errors.append(f"最後の commit（{tip[:8]}）より後に、評価役の high 0 の記録が無い（か、最後の記録が high 0 でない）。high があれば直して commit し、評価役を 1 回回し、`autopilot.py review {d} --high <件数>` を打つ")
    ci, pending = ci_errors(root, tip)
    return errors + ci + stale_reply_errors(root, tip), tip, pending


def cmd_check(a):
    d = a.dir
    s, errors = load_building(d, ("building", "done"))
    p = ruler.parse(read_spec(d)) if not errors else None
    tip, pending = None, False
    if not errors:
        errors, tip, pending = check_errors(d, s, p)
    pr_only = scope_of(read_spec(d)) not in (MERGE_SCOPE, QA_SCOPE)
    first = {}

    def record(cur):
        cur.pop("wait", None)
        if not errors and not core.review_passed(cur, tip):
            errors.append("check の間に評価役の high が記録された。直してから評価と check を回し直す")
        if errors or pending:
            cur.pop("green", None)
            if pending and not errors:
                cur["wait"] = {"kind": "ci", "sha": tip, "at": time.time()}
            return
        cur["green"] = {"sha": tip, "at": time.time()}
        if not cur.get("done_at") and pr_only:  # 「マージまで」「マージ・デプロイ・QA まで」の done は qa が記録する
            cur["done_at"] = first["at"] = time.time()
            first["state"] = dict(cur)
    if s is not None:
        core.update(d, record)
    if errors:
        return fail(errors)
    if pending:
        print(f"CI を待つ: PR の CI がまだ走っている（HEAD {tip[:8]}）。終わるのを待って（`gh pr checks --watch`）、もう一度 `autopilot.py check {d}` を打つ")
        return 3
    if first:
        core.log("done", d, first["state"])
    print(f"OK: HEAD {tip[:8]} で受入テスト・守るファイル・評価・CI が全部通った")
    return 0


def cmd_review(a):
    d = a.dir
    s, errors = load_building(d)
    if errors:
        return fail(errors)
    tip = core.head_of(core.repo_root(d))

    def record(cur):
        cur.setdefault("reviews", []).append({"high": a.high, "head": tip, "at": time.time()})
        if a.high:
            cur.pop("green", None)
        return sum(1 for r in cur["reviews"] if r["high"] >= 1)
    highs = core.update(d, record)
    print(f"評価の記録: high {a.high} 件（HEAD {tip[:8]}）")
    if a.high and highs >= 2:
        print(f"同じ PR で high が {highs} 回になった。blocked にはしない。同じ原因が続くなら、直し方ではなく設計を変える。"
              "直し方に迷うなら fable-advisor に、何が high で、どう直したか（受入テストを緩めていないか）を見せて相談する。直して評価役をもう 1 回回す")
    elif a.high:
        print("直してから評価役をもう 1 回回す")
    return 0


def cmd_block(a):
    d = a.dir
    snap = {}

    def record(cur):
        if cur.get("phase") not in ("building", "done", "merged"):
            raise RuntimeError(f"承認した spec に打つ（今は phase={cur.get('phase')}）")
        start_driving(cur)
        cur.pop("done_at", None)  # 終わった後に止めた spec は、再開の後にもう一度終わりを記録する
        cur.update(phase="blocked", blocked={"reason": a.reason, "at": time.time()})
        snap["state"] = dict(cur)
    try:
        core.update(d, record)
    except RuntimeError as e:
        return fail([str(e)])
    core.log("block", d, snap["state"], reason=a.reason)
    print(f"blocked にした。人に戻す。返事を受けたら、合意の節が同じなら `autopilot.py resume {d}` で続きから進める（変えるなら承認し直す）")
    return 0


def cmd_resume(a):
    """人の返事の後に、承認し直さず block の前の段階へ戻す。承認・lock・評価・check の記録は変えない。"""
    d = a.dir
    s = core.load_state(d)
    if s.get("phase") != "blocked":
        return fail([f"block した spec に打つ（今は phase={s.get('phase')}）"])
    at = s["blocked"].get("at") if isinstance(s.get("blocked"), dict) else None
    if not at:
        return fail([f"block の時刻が記録に無く、その後の返事かを確かめられない。承認し直す（`autopilot.py approve {d}`）"])
    if err := ruler.agreement_error(d, s) or human_error(at, "block"):
        return fail([err])
    snap = {}

    def record(cur):
        if cur.get("phase") != "blocked":
            raise RuntimeError("ほかの resume か承認が先に進めた")
        for k in ("blocked", "done_at"):  # done_at は、前の版の block が残していることがある
            cur.pop(k, None)
        cur["phase"] = "merged" if blocked_after_merge(cur) else "building"
        snap["state"] = dict(cur)
    try:
        core.update(d, record)
    except RuntimeError as e:
        return fail([str(e)])
    core.log("resume", d, snap["state"], waited_min=round((time.time() - at) / 60, 1))
    print(f"再開した（phase={snap['state']['phase']}）。承認・lock・評価・check の記録は残っているので、続きから進める")
    return 0


def cmd_merge(a):
    d = a.dir
    scope = scope_of(read_spec(d))
    if scope not in (MERGE_SCOPE, QA_SCOPE):
        return fail([f"自走の範囲が「{scope or '未記入'}」なので merge しない（「{MERGE_SCOPE}」か「{QA_SCOPE}」の spec だけ）"])
    s = core.load_state(d)
    root = core.repo_root(d)
    try:
        tip = core.head_of(root)
    except RuntimeError as e:
        return fail([str(e)])
    if s.get("phase") not in ("building", "done") or (s.get("green") or {}).get("sha") != tip:
        return fail([f"今の HEAD（{tip[:8]}）で check が通った記録が無い。`autopilot.py check {d}` を打つ"])
    if err := ruler.agreement_error(d, s):
        return fail([err])
    branch = core.git(root, "branch", "--show-current").stdout.strip()
    r = subprocess.run(["gh", "pr", "merge", "--merge", "--match-head-commit", tip], cwd=root, capture_output=True, text=True)
    if r.returncode != 0:
        return fail([f"`gh pr merge` が終了コード {r.returncode} で終わった: {' '.join((r.stdout + r.stderr).split())[-300:]}"])
    snap = {}

    def record(cur):
        start_driving(cur)
        cur.pop("done_at", None)
        cur.update(phase="merged", merged={"sha": tip, "at": time.time(), "branch": branch})
        snap["state"] = dict(cur)
    core.update(d, record)
    core.log("merged", d, snap["state"], sha=tip)
    print(f"マージした（HEAD {tip[:8]}）。期待する動作の QA を `autopilot.py qa {d}` で確かめる。残りがあれば次の PR の要件と受入テストを書いて `autopilot.py lock {d}`")
    return 0


def gh_read(root, *args):
    """(標準出力, ERROR の理由)。"""
    try:
        r = subprocess.run(["gh", *args], cwd=root, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, f"`gh {' '.join(args[:2])}` を回せない（{type(e).__name__}）"
    if r.returncode != 0:
        return None, f"`gh {' '.join(args[:2])}` が終了コード {r.returncode} で終わった: {' '.join((r.stdout + r.stderr).split())[-200:]}"
    return r.stdout, None


def deploy_runs(root, name, trunk, *where):
    """workflow（name が None なら全部）の実行の一覧（新しい順）。trunk があれば、そのブランチで回ったものだけ。(行の一覧, ERROR の理由)。
    commit だけで選ぶと、マージした PR の先頭や、マージの commit から切ったブランチで回ったテストの成功を、デプロイの成功と数える。fork の main からの PR も --branch を通るので、PR の実行は別に除く。"""
    text, why = gh_read(root, "run", "list", *(["--workflow", name] if name else []), *(["--branch", trunk] if trunk else []), *where, "--json", "workflowName,status,conclusion,url,headSha,event,updatedAt", "--limit", "100")
    if why:
        return [], why
    try:
        return [r for r in json.loads(text or "[]") if not (r.get("event") or "").startswith("pull_request")], None
    except ValueError:
        return [], "`gh run list` の出力が JSON ではない"


def fetch(root):
    """直しの PR のマージを手元に写す。できなかった理由（できたら空。remote が 1 つも無ければ写すものも無いので空）を返す。"""
    if not core.git(root, "remote").stdout.strip():
        return ""
    try:
        r = subprocess.run(["git", "fetch", "-q", "origin"], cwd=root, capture_output=True, text=True, timeout=120, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
        why = " ".join(r.stderr.split())[-200:] if r.returncode else ""
    except subprocess.TimeoutExpired:
        why = "120 秒で終わらない"
    return why


def around_runs(root, name, sha, trunk, with_earlier):
    """既定のブランチでの workflow の実行のうち、sha を含み sha より新しい commit のものと、（with_earlier のときだけ）sha の祖先の commit のもの（どちらも新しい順）。(新しい方, 古い方, ERROR の理由)。"""
    rows, why = deploy_runs(root, name, trunk)
    remote = f"refs/remotes/origin/{trunk}"
    ref = remote if ruler.has_commit(root, remote) else f"refs/heads/{trunk}"

    def within(a, b):
        return core.git(root, "merge-base", "--is-ancestor", a, b).returncode == 0
    rows = [r for r in rows if r.get("headSha") not in (None, sha)]
    later = [r for r in rows if within(sha, r["headSha"]) and within(r["headSha"], ref)]
    return later, [r for r in rows if within(r["headSha"], sha)] if with_earlier and not later else [], why


def settling(rows):
    """マージの commit のほかの実行（rows）が、CHAINED_START_SEC より前に終わっていなければ、その実行の URL。updatedAt が無い行は、前に終わったものと扱う。
    push から続く実行だけを見る（schedule などは何度も終わり、待ちが終わらなくなる）。"""
    for r in rows:
        if r.get("event") not in ("push", "workflow_run"):
            continue
        try:
            ended = datetime.fromisoformat(r["updatedAt"].replace("Z", "+00:00")).timestamp()
        except (KeyError, AttributeError, ValueError):
            continue
        if time.time() - ended < CHAINED_START_SEC:
            return r.get("url")
    return None


def succeeded(rows):
    return next((r for r in rows if r.get("status") == "completed" and r.get("conclusion") == "success"), None)


def deploy_state(root, names, merged):
    """merged（state.json のマージの記録）の commit か、それを含む新しい commit の、既定のブランチでの workflow の実行。(ERROR の一覧, 失敗の一覧, 待つ workflow の一覧, 成功を認めた新しい commit の一覧)。"""
    branch = merged.get("branch")  # マージの後に別のブランチへ移っても引けるように名指しする
    oid, why = gh_read(root, "pr", "view", *([branch] if branch else []), "--json", "mergeCommit", "--jq", ".mergeCommit.oid")
    if why or not (oid or "").strip():
        return [why or "マージの commit を `gh pr view` で読めない（mergeCommit が空）"], [], [], []
    trunk, why = gh_read(root, "repo", "view", "--json", "defaultBranchRef", "--jq", ".defaultBranchRef.name")
    if why or not (trunk or "").strip():
        return [why or "既定のブランチを `gh repo view` で読めない"], [], [], []
    trunk = trunk.strip()
    sha, errors, failed, waiting, newer, unfetched = oid.strip(), [], [], [], [], None
    late = time.time() - (merged.get("at") or 0) > DEPLOY_START_SEC
    for name in names:
        rows, why = deploy_runs(root, name, trunk, "--commit", sha)
        if not why and succeeded(rows):
            continue
        earlier = []
        if not why:
            unfetched = fetch(root) if unfetched is None else unfetched
            later, earlier, why = around_runs(root, name, sha, trunk, late)
            rows = later + rows
        if why:
            errors.append(f"{name}: {why}")
        elif good := succeeded(rows):
            newer.append(f"{name} は、マージの commit を含む {good['headSha'][:8]} で成功した: {good.get('url')}")
        elif any(r.get("status") != "completed" for r in rows) or not rows and not late:
            waiting.append(f"{name} がマージの commit（か、それを含む既定のブランチの commit）でまだ終わっていない")
        elif not rows:
            # マージの commit では起動しなかったように見える。タグ・別のブランチで回っていないか、ほかの実行が終わって workflow_run のデプロイが登録されたかを先に確かめる
            previous = next((r for r in earlier if r.get("conclusion") != "skipped"), None)
            tagged, why = deploy_runs(root, name, None, "--commit", sha)
            others, why = deploy_runs(root, None, None, "--commit", sha) if previous and not tagged and not why else ([], why)
            running = next((r for r in tagged or others if r.get("status") != "completed"), None)
            if why:
                errors.append(f"{name}: {why}")
            elif tagged and running:
                waiting.append(f"{name} がマージの commit のタグか別のブランチで回っていて、まだ終わっていない: {running.get('url')}")
            elif tagged or not previous:
                failed.append(deploy_failure(name, [], trunk) + (f"。{fetch_note(unfetched)}" if unfetched else ""))
            elif running or settling(others):
                waiting.append(f"マージの commit のほかの実行 {(running or {}).get('url') or settling(others)} の終わりを待つ（終わって {CHAINED_START_SEC // 60} 分は、CI の後に起動するデプロイが一覧に載るのを待つ）")
            elif previous.get("status") != "completed":
                waiting.append(f"{name} の前の実行 {previous['headSha'][:8]} が終わっていない: {previous.get('url')}")
            elif unfetched:
                failed.append(f"デプロイの workflow {name} の実行がマージの commit に見つからないが、{fetch_note(unfetched)}")
            elif previous.get("conclusion") == "success":
                newer.append(f"{name} は起動しなかった。前の実行が成功: {previous.get('url')}")
            else:
                failed.append(f"デプロイの workflow {name} はマージで起動せず、前の実行 {previous['headSha'][:8]} が {previous.get('conclusion')} で終わった: {previous.get('url')}（直しの PR を既定のブランチへマージし、そのデプロイが成功してから qa を打ち直す）")
        else:
            failed.append(deploy_failure(name, rows, trunk) + (f"。{fetch_note(unfetched)}" if unfetched else ""))
    return errors, failed, waiting, newer


def fetch_note(unfetched):
    return f"`git fetch origin` ができず、直しのマージを確かめられていない: {unfetched}"


def deploy_failure(name, rows, trunk):
    if not rows:
        return (f"デプロイの workflow {name} の実行が、マージから {DEPLOY_START_SEC // 60} 分たっても始まっていない（数えるのは {trunk} で回った実行だけ）。先に `gh run list --workflow {shlex.quote(name)}` を見る。タグや別のブランチで回っていたら、起動し直さず（二重のデプロイになる）`autopilot.py block` で人に戻す。"
                "どこでも回っていなければ、起動の条件（on の branches・paths、名前、無効になっていないか）を見て、手で起動できるなら許可の範囲で起動して qa を打ち直し、人の操作が要るなら block で人に戻す")
    row = next((r for r in rows if r.get("conclusion") != "skipped"), rows[0])
    return (f"デプロイの workflow {name} が {row.get('conclusion')} で終わった: {row.get('url')}（直しの PR を既定のブランチへマージし、そのデプロイが成功してから qa を打ち直す。"
            "マージ済みなら、実行が始まるのを待って打ち直す）")


def qa_written(d, merged_at):
    """QA 役が、今回のマージの後に qa.md を書いたか。"""
    f = d / "qa.md"
    return f.is_file() and f.stat().st_mtime > merged_at


def qa_satisfied(d, merged_at):
    """qa.md（今回のマージより新しいもの）で、行が全部「満たす」（か「満たす — <結果>」）の B<n> の集合。同じ番号に別の行（満たさない・一部・写し残し）があれば数えない。"""
    if not qa_written(d, merged_at):
        return set()
    rows = {}
    for b, rest in QA_MD_LINE.findall((d / "qa.md").read_text(encoding="utf-8")):
        rows.setdefault(b, []).append(bool(SATISFIED.fullmatch(rest)))
    return {b for b, oks in rows.items() if all(oks)}


def cmd_qa(a):
    d = a.dir
    text = read_spec(d)
    scope = scope_of(text)
    if scope not in (MERGE_SCOPE, QA_SCOPE):
        return fail([f"自走の範囲が「{scope or '未記入'}」なので qa は打たない（「{MERGE_SCOPE}」か「{QA_SCOPE}」の spec だけ）"])
    s = core.load_state(d)
    if s.get("phase") != "merged" or not s.get("merged"):
        return fail([f"マージの記録が無い（phase={s.get('phase')}）。`autopilot.py merge {d}` の後に打つ"])
    if err := ruler.agreement_error(d, s):
        return fail([err])
    commands = [(b or None, c) for b, c in QA_LINE.findall(core.section(text, "物差し") or "")]
    behaviors = list(dict.fromkeys(BEHAVIOR.findall(core.section(text, "期待する動作") or "")))
    root, area = core.repo_root(d), core.section(text, "自走の範囲") or ""
    launch, verify = LAUNCH_LINE.search(area), VERIFY_LINE.search(area)
    skip = scope == MERGE_SCOPE or (launch is not None and launch.group(1).startswith("なし"))
    names = [] if skip or not verify else [n.strip() for n in verify.group(1).split("、") if n.strip()]
    errors, waiting, failed = [], [], set()
    if names:
        errors, deploy_failed, waiting, newer = deploy_state(root, names, s["merged"])
        errors += deploy_failed
        print("\n".join(newer), end="\n" if newer else "")
    if not errors and waiting:
        core.update(d, lambda cur: cur.__setitem__("wait", {"kind": "deploy", "sha": core.head_of(root), "at": time.time()}))
        print(f"デプロイを待つ: {'、'.join(waiting)}。終わるのを待って、もう一度 `autopilot.py qa {d}` を打つ")
        return 3
    if not errors and not qa_written(d, s["merged"].get("at") or 0):  # QA のコマンドは書き込みうるので、QA 役の後にだけ回す
        errors.append(f"今回のマージの後の `{d}/qa.md` が無く、期待する動作 {'・'.join(behaviors)} がまだ QA で確かめられていない。全部できたと見ているなら、QA 役（autopilot-reviewer を QA で）に書かせてから、もう一度 `autopilot.py qa {d}` を打つ（QA のコマンドはその後に回す）。"
                      f"作り残しがあるなら、次の PR に進む: 残りの要件と受入テストを書いて `autopilot.py lock {d}`")
    elif not errors:
        for b, cmd in commands:
            code, output = core.execute(cmd, root)
            if code is None:
                errors.append(f"QA `{cmd}` が起動できないか {int(core.limit())} 秒で終わらない")
            elif code != 0:
                errors.append(f"QA `{cmd}` が終了コード {code} で終わった。出力の最後の {ruler.TAIL_LINES} 行:\n{ruler.tail(output)}")
            if b and code != 0:
                failed.add(b)
        satisfied = qa_satisfied(d, s["merged"].get("at") or 0)
        remaining = [b for b in behaviors if b in failed or b not in satisfied]
        if remaining:
            errors.append(f"期待する動作 {'・'.join(remaining)} がまだ QA で確かめられていない（`{d}/qa.md` の `- B<n>: 満たす`（後ろは ` — <結果>` だけ。同じ番号に別の行があれば数えない）が無いか、QA のコマンドが落ちた）。"
                          f"次の PR に進む: 残りの要件と受入テストを書いて `autopilot.py lock {d}`")
    snap = {}

    def record(cur):
        cur.pop("wait", None)
        if not errors:
            cur.update(phase="done", done_at=time.time(), qa={"at": time.time(), "commands": [c for _, c in commands]})
            snap["state"] = dict(cur)
    core.update(d, record)
    if errors:
        return fail(errors)
    core.log("done", d, snap["state"])
    print(f"OK: 期待する動作 {len(behaviors)} 件が全部 QA で確かめられた（QA のコマンド {len(commands)} 本）。done を記録した")
    return 0


def spec_dir(value):
    d = Path(value)
    if not (d / "spec.md").is_file():
        raise argparse.ArgumentTypeError(f"{d / 'spec.md'} が無い（spec のディレクトリのパスを確かめる）")
    return d


def count(value):
    n = int(value)
    if n < 0:
        raise argparse.ArgumentTypeError("0 以上の整数にする")
    return n


BUDGET_LINE = re.compile(r"^- 予算:[ \t]*(\d+)[ \t]*分[ \t]*$", re.M)
VERSION_HEAD = re.compile(r"(\d+)\.(\d+)")


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def git_root(cwd):
    """git の共通ディレクトリの親（linked worktree の中でも、本体の root）。"""
    r = core.git(cwd, "rev-parse", "--git-common-dir")
    if r.returncode != 0:
        raise ValueError(r.stderr.strip() or "git の repo の中で回す")
    return (Path(cwd) / r.stdout.strip()).resolve().parent


COUNTED = ("done", "block", "resume", "merged", "approve", "prompt")


def read_runs(root):
    """(root かその下の repo・0.2 以上・approved_at ありの COUNTED の行, 飛ばした行の数)。runs.jsonl が無ければ (None, 0)。"""
    f = core.home() / "runs.jsonl"
    if not f.exists():
        return None, 0
    rows, skipped = [], 0
    for line in f.read_text(encoding="utf-8", errors="replace").split("\n"):
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except ValueError:
            r = None
        if not isinstance(r, dict):
            skipped += 1
            continue
        m = VERSION_HEAD.match(r["version"]) if isinstance(r.get("version"), str) else None
        repo = r.get("repo")
        if not (m and (int(m[1]), int(m[2])) >= (0, 2) and r.get("kind") in COUNTED and isinstance(r.get("spec"), str)
                and isinstance(repo, str) and _num(r.get("approved_at")) and _num(r.get("active_min")) and _num(r.get("at"))):
            continue
        p = Path(repo)
        if p == root or root in p.parents:
            rows.append(r)
    return rows, skipped


def worked_minutes(rows):
    """1 回の承認の、承認から最初の done か block までの分数。人の返事で再開していたら、再開からその後の最初の done か block までの分数も足す（返事を待った時間と、終わった後の空き時間は入らない）。done も block も無ければ None。"""
    minutes, idle, end = None, 0, None  # end は、止まっている間の最後の区切りの分数（動いている間は None）
    for r in sorted(rows, key=lambda r: r["at"]):
        if r["kind"] == "resume":
            idle += r["waited_min"] if _num(r.get("waited_min")) else 0
            end = None
        elif r["kind"] in ("done", "block"):
            if end is None:
                minutes = r["active_min"] - idle
            else:
                idle += r["active_min"] - end
            end = r["active_min"]
    return minutes


def by_approval(rows):
    found = {}
    for r in rows:
        found.setdefault(r["approved_at"], []).append(r)
    return found


def spec_report(rows):
    """1 本の spec の行から (最初の承認の時刻, 承認ごとの分数の和, block の行の理由の並び)。"""
    approvals = {at: m for at, rs in by_approval(rows).items() if (m := worked_minutes(rs)) is not None}
    blocks = sorted((r for r in rows if r["kind"] == "block"), key=lambda r: r["at"])
    return min(approvals), round(sum(approvals.values()), 1), [str(r.get("reason", "")).replace("\n", " ") for r in blocks]


def spoken(rows):
    """承認の後の人の発言の数。前の版で承認した分（approve の行が無い。行が 1 つも無いものは、次の承認の行の previous でわかる）と、会話の ID が無い環境で承認した分（counted が False）は数が欠けるので、そう断る。"""
    n = sum(r["kind"] == "prompt" for r in rows)
    recorded = {r["approved_at"] for r in rows if r["kind"] == "approve" and r.get("counted") is not False}
    approvals = {r["approved_at"] for r in rows} | {r["previous"] for r in rows if _num(r.get("previous"))}
    return str(n) if approvals <= recorded else f"{n} 以上" if n or recorded else "記録なし"


def budget_of(name, rows, root):
    """(予算, 状態)。最初に読めた spec.md（spec の行の repo、無ければ root） の `- 予算: <整数> 分`。状態は budget・none・unreadable。"""
    for base in [Path(r["repo"]) for r in sorted(rows, key=lambda r: r["at"])] + [root]:
        try:
            text = (base / "docs" / "specs" / name / "spec.md").read_text(encoding="utf-8")
        except (OSError, ValueError):
            continue
        m = BUDGET_LINE.search(text)
        return (int(m[1]), "budget") if m else (None, "none")
    return None, "unreadable"


def cmd_runs(a):
    root = git_root(Path.cwd())
    rows, skipped = read_runs(root)
    if rows is None:
        print(f"runs.jsonl が無い（{core.home() / 'runs.jsonl'}）。数える行が無い")
        return 0
    by_spec = {}
    for r in rows:
        by_spec.setdefault(r["spec"], []).append(r)
    by_spec = {name: rs for name, rs in by_spec.items() if any(r["kind"] in ("done", "block") for r in rs)}
    reports = sorted(((*spec_report(rs), name, rs) for name, rs in by_spec.items()), key=lambda x: (x[0], x[3]))
    if skipped:
        print(f"JSON の object として読めない行を {skipped} 行飛ばした")
    judged, unjudged, over, with_block, blocks = [], 0, 0, 0, 0
    for _, minutes, reasons, name, rs in reports:
        if len(judged) >= a.first:
            break
        budget, state = budget_of(name, rs, root)
        tail = f"block {len(reasons)}" + (f"（理由: {' / '.join(reasons)}）" if reasons else "") + f"  人の発言 {spoken(rs)}"
        if state == "budget":
            is_over = minutes > budget
            judged.append(minutes)
            over += is_over
            with_block += bool(reasons)
            blocks += len(reasons)
            print(f"{name}  {minutes:g} 分 / 予算 {budget} 分  {'予算超え' if is_over else '予算内'}  {tail}")
        else:
            unjudged += 1
            print(f"{name}  {minutes:g} 分  {'予算なし' if state == 'none' else 'spec を読めない'}  {tail}")
    print(f"分数の中央値（予算を判定できた spec）: {statistics.median(judged):g} 分" if judged else "分数の中央値（予算を判定できた spec）: なし")
    print(f"人に戻した回数（予算を判定できた spec）: block {blocks} 回（{with_block} 本）")
    print(f"予算超え {over} / {len(judged)}（判定できない {unjudged}）")
    if len(judged) < a.first:
        print(f"まだ {a.first} 本に届かない")
    return 0


def remember(d):
    """この会話が命令を打った spec の場所を残す（人の発言の hook が読む）。"""
    f = core.specs_file(os.environ.get("CLAUDE_CODE_SESSION_ID"))
    if not f:
        return
    try:
        line = json.dumps(str(Path(d).resolve()))
        text = f.read_text(encoding="utf-8", errors="replace") if f.exists() else ""
        if line not in text.split("\n"):
            f.parent.mkdir(parents=True, exist_ok=True)
            with f.open("a", encoding="utf-8") as fh:
                fh.write(("" if not text or text.endswith("\n") else "\n") + line + "\n")
    except (OSError, ValueError) as e:
        print(f"NOTE: 進めている spec の場所を残せなかった（{type(e).__name__}: {e}）。人の発言の数に入らない")


def drive(d):
    """進行中の spec に命令を打った会話を、進めている会話として state.json に残す（Stop hook はこの会話だけを止める）。同じ会話・使えない ID のときは書かない。"""
    try:
        s = core.load_state(d)
        if s.get("phase") in core.ONGOING and s.get("session") != driver(s):
            core.update(d, lambda cur: cur.update(session=driver(cur)))
    except (OSError, ValueError) as e:
        print(f"NOTE: 進めている会話を state.json に書けなかった（{type(e).__name__}: {e}）")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="autopilot.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("lint", cmd_lint), ("approve", cmd_approve), ("lock", cmd_lock), ("check", cmd_check), ("review", cmd_review), ("merge", cmd_merge), ("qa", cmd_qa), ("block", cmd_block), ("resume", cmd_resume)):
        p = sub.add_parser(name)
        p.add_argument("dir", type=spec_dir)
        p.set_defaults(fn=fn)
        if name == "approve":
            p.add_argument("--by", choices=["human"])
            p.add_argument("--by-advisor", action="store_true")
        if name == "review":
            p.add_argument("--high", type=count, required=True)
        if name == "block":
            p.add_argument("--reason", required=True)
    p = sub.add_parser("runs")
    p.add_argument("--first", type=count, default=5)
    p.set_defaults(fn=cmd_runs)
    a = ap.parse_args(argv)
    if a.cmd not in ("lint", "runs"):
        remember(a.dir)
        drive(a.dir)
    try:
        return a.fn(a)
    except (OSError, ValueError) as e:
        return fail([f"{type(e).__name__}: {e}"])


if __name__ == "__main__":
    sys.exit(main())
