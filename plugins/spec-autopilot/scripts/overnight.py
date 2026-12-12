#!/usr/bin/env python3
"""spec-autopilot の PR の後のループ（範囲がマージ以上の spec。手順は references/after-pr.md。範囲が「PR まで」の spec も、done の後の merged・applied で時刻を残す）。

使い方:
  overnight.py dispatch <dir> --task T<n>...        （building と、discovery の試作〔大きさ S、新しく作る repo の M〕）実装役に渡す時点の HEAD を記録し、起動する実装役の段の agent を最後の行に出す（渡すたびに打つ）
  overnight.py agent <dir> --role impl|review [--task T<n>...]  今の段の agent の名前（実装役は受け持つ要件の段の最大）
  overnight.py raise <dir> --role review --reason 判定が決まらない  評価役の段を 1 つ上げる（実装役は review の巡で自動）
  overnight.py handoff <dir> --task T<n>...         実装役の報告を確かめ、最後の dispatch を閉じる（開いていれば、その時点から commit が
                                                    増えた・dispatch が指した実装役が定義の model と effort で動いた・commit していないコードが無い・タスクが [x]。
                                                    閉じた後は同じ HEAD で記録済み、HEAD が動いた後は増分も起動も見ないが、閉じた後の 2 つの形は見分ける: 閉じたときの tip が読めない、
                                                    spec のファイルの外で閉じた tip と中身が違い統合先が変えたのでもないファイル〔main が書いたコード〕があれば拒む。
                                                    rebase・統合先の merge・spec のファイルだけの変更は通す。見分けない残り: 統合先も変えたファイルへの main の書き込み。dispatch を打たない実装役の起動は hooks/agent_gate.py が止める）。review は最後の dispatch を今の HEAD で閉じた後だけ受ける。
                                                    通した行には、今の HEAD でこの spec が変えたファイル（done の後の merged が読む）を残す
  overnight.py await <dir> --kind ci --pr <n>       CI を待つ（background の Bash で 1 本だけ起動する）
  overnight.py await <dir> --kind deploy   記録だけでない最後のマージの commit で、spec の `- デプロイの確かめ:` の workflow を全部待つ
      1 本でも失敗したら、すぐに exit 1。失敗のログが flake の型（run の 1 回目）なら exit 3 で返し、再実行は main が打つ。
      全部が通れば exit 0（run が 0 本のうちは通ったとみなさない）。起動がマージで自動の spec は、マージの記録から 10 分・その commit の run が全部終わって 5 分たっても run が無い workflow を
      「起動しなかった」として待たず、起動したものが全部通れば（全部が起動しなかったときも）exit 0 にし、名前を出力と待ちの記録の not_started に残す。上限（--timeout-min）を過ぎたら park として exit 2。
      phase は building のまま。待ちの記録は spec の await.json と awaits.jsonl に書き、state.json には書かない。
      Stop hook は、このプロセスが host の子孫として生きていて期限の内にある間だけ放す。待った時間は予算に数えない
  overnight.py await <dir> --kind review --pr <n>   レビューの承認を待つ（gh pr merge が承認の要件で断られたときだけ。既定の上限 600 分）
  overnight.py ready <dir> --pr <n> [--rollback]    マージの前に、評価役が見た HEAD と PR の head が同じかを確かめる（stacked PR の前の PR は、head が今の HEAD の祖先で、
                                                    前の PR が変えた code のファイルが今の HEAD と同じ中身で、今の HEAD と評価役の違いがテスト・文書だけなら通す）。PR の inline のレビューのスレッドで、人の最後のコメントが名指しした
                                                    commit が足した行が head で全部消えていれば断る（スレッドに返信して回し直す）。本番が壊れたままなら、
                                                    spec のマージを戻す PR（--rollback）だけを受ける
  overnight.py merged <dir> --pr <n> [--rollback --reason <理由>]   マージを gh で確かめて記録する（冪等）。自走中（building）はマージ後の予算をここから数える。自走中は ready と同じスレッドの検査を通らなければ記録しない。done の後は範囲が「PR まで」の spec と、マージを park に積んで done にした spec（承認の待ちが上限を過ぎた spec を含む）だけ受け、GitHub のマージの時刻を残す
  overnight.py applied <dir> --at <ISO 8601>     範囲が「PR まで」の spec の done の後に apply が終わった時刻を残し、runs.jsonl に done まで・マージまで・apply までの分を書く（stacked PR は全部のマージを merged で記録してから打つ。同じ時刻なら冪等、違う時刻は止める）
  overnight.py qa <dir> --evidence <file> --smoke pass|fail|unknown   デプロイの後に実環境で QA を回した証拠と、変えない挙動の smoke を記録する
      （`- デプロイの起動: なし（マージした commit で QA）` の spec は、デプロイの代わりに最後のマージの記録の後に書いた証拠を受ける）
  overnight.py notify <dir>                         spec の `- 通知:` の先に、今の状態と本番の状態を知らせる（Slack の DM は朝の報告の行。done と block も出す）
  overnight.py park <dir> --kind merge|deploy|qa|ci|other --op <操作> --reason <理由> [--req R<n>]
                                                    範囲の外の操作・満たせない要件を、止めずに積む
  overnight.py report <dir>                         朝の報告（done も最後に出す）

範囲の行は許可リストの値だけを読む（自由文は解釈しない）。読めない値は止める側（ERROR・block）に倒す。
"""
import argparse
import json
import os
import re
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import after  # noqa: E402
import autopilot  # noqa: E402
import building  # noqa: E402
import out  # noqa: E402
import regression  # noqa: E402
import ruler  # noqa: E402
import state  # noqa: E402
import ladder  # noqa: E402
import stages  # noqa: E402
import stale_replies  # noqa: E402
from deploy import (  # noqa: E402
    AUTO_DEPLOY, AWAITS_LOG, AWAIT_FILE, DEFAULT_TIMEOUT, FLAKE, GRACE_SEC, MAX_DEPLOY_FIXES, OK, PARK_KINDS,
    PENDING, RUN_ID, SKIP, SMOKE, UNREADABLE_PROD, UnreadableAwaits, awaits, contains, deploy_exhausted,
    PR, deploy_floor, parked_merge, prefix_code_error, stacked_prefix, pr_paths, deploy_workflows, head, last_deploy_merge, last_deploy_position, no_deploy, parked_ops, records_only, scope_of, scope_rows,
    WORKFLOW_FILE, agent_cannot_rollback, production_errors, production_label, rollback_cmd, rollback_error,
)
from light_rules import EMPTY_TREE  # noqa: E402
from morning import notify, report, task_rows  # noqa: E402（朝の報告と通知は下の層。autopilot.py も morning から呼ぶ）
from review_rules import dirty_code, dirty_message, input_kinds, round_cap_errors  # noqa: E402


def got(s, key, empty):
    """記録 s の key の値。無いか空（None・空のリスト・0・空の文字列）なら empty。"""
    return s.get(key) or empty


def high_reqs(s, reqs):
    """最後のレビューで high を受けた要件のうち、reqs にあるもの。"""
    last = got(got(s, "reviews", [{}])[-1], "high", [])
    return [q for q in reqs if q in last]


def input_dispatch_errors(d, s, reqs):
    return [p for q in high_reqs(s, reqs) for p in input_kinds(d, q)[1]]


# 入力の表のテストの欄は qa.md の証拠と形が違う（cmd:・manual: は書けない）ので、EVIDENCE_FORMS は ERROR に出さない
INPUT_TEST_FORM = "形が読めない（テストの欄には `<path>::<テスト名>` だけを書く。複数は `・` で並べる。`-`・`cmd:`・`manual:`・文は書けない）"


def input_handoff_errors(d, s, reqs, root):
    """R2: 表の各行のテストの欄が <path>::<テスト名> で、repo にあるか。"""
    errors, seen = [], {"texts": {}, "found": set(), "scanned": 0}
    for q in high_reqs(s, reqs):
        rows, problems, none = input_kinds(d, q)
        errors += problems
        for r in rows:
            bad = autopilot.EVIDENCE_FORMS if not r["テスト"] or autopilot.EVIDENCE_FREE.search(r["テスト"]) else autopilot.evidence_problem(root, r["テスト"], seen)
            if bad == autopilot.EVIDENCE_FORMS:
                bad = INPUT_TEST_FORM
            if bad:
                errors.append(f"inputs/{q}.md のテストの欄が使えない（{bad}）: {r['raw']}")
    return errors





# --- CLI ---

def gh(*args, timeout=60):
    r = subprocess.run(["gh", *args], capture_output=True, text=True, timeout=timeout)
    return r.returncode, r.stdout, r.stderr


NO_CHECKS = re.compile(r"no checks reported")  # gh pr checks が、PR の checks がまだ 1 本も報告されていないときに stderr に出す


def gh_json(*args, empty_when=None):
    """gh の出力を JSON で読む。empty_when（stderr の正規表現）に当たる exit 1 は、まだ何も無いものとして [] を返す。"""
    code, out, err = gh(*args)
    if empty_when and code == 1 and not out.strip() and empty_when.search(err):
        return []
    try:
        return stages.loads(out, "gh の出力")
    except ValueError:
        raise RuntimeError(f"gh {' '.join(args)} が読めない（exit {code}）: {err.strip()[:300]}")


def stale_reply_error(root, pr, head, merged=False):
    """PR の inline のレビューのスレッドを読み、人の最後のコメントが名指しした commit の直しが head で全部消えていれば、断る文。通すなら None。
    読み取り（gh）はここ、判定は stale_replies.py（git だけ）。ready と merged で 1 つを共有し、末尾の案内だけを分ける。"""
    read = f"gh api repos/{{owner}}/{{repo}}/pulls/{pr}/comments --paginate"
    try:
        code, text, err = gh("api", f"repos/{{owner}}/{{repo}}/pulls/{pr}/comments", "--paginate", "--jq", ".[]")
        if code != 0:
            raise ValueError(f"exit {code}: {err.strip()[:200]}")
        rows = [stages.loads(x, "gh の出力") for x in text.splitlines() if x.strip()]
        if not all(isinstance(x, dict) for x in rows):
            raise ValueError("コメントがオブジェクトでない")
        found = stale_replies.stale_threads(rows, root, head)
    except (ValueError, OSError, subprocess.TimeoutExpired, stale_replies.Unreadable) as e:
        return f"PR {pr} の inline のコメントを読めなかった・判定できなかった（{e}）。`{read}` が通るのを確かめ（head が手元に無ければ git fetch し）、回し直す"
    if not found:
        return None
    lines = "\n".join(f"  - {t['path']} {t['url']}（名指しした commit {t['sha']}）" for t in found)
    if merged:
        tail = ("マージ済みなので、直し直しは後続の PR で行う。スレッドには今どこで成り立つか（ファイルと行）か後続の PR の番号を返してから、merged を打ち直す"
                "（マージは記録していない）")
    else:
        tail = "元の指摘を読み直し、直し直すか、今どこで成り立つか（ファイルと行、または新しい sha）をそのスレッドに返してから、ready を回し直す"
    return (f"PR {pr} の inline のレビューのスレッドで、人の最後のコメントが名指しした commit の直しが、PR の head（{head}）で全部消えている:\n{lines}\n{tail}")


def _state(value):
    if value in OK:
        return "ok"
    if value in SKIP:
        return "skip"
    if value in PENDING or value is None:
        return "pending"
    return "fail"


REVIEW = {"APPROVED": "ok", "CHANGES_REQUESTED": "fail", "REVIEW_REQUIRED": "pending"}


class NotRequired(Exception):
    pass


# 範囲: await --kind deploy の照合だけ。spec に .yml/.yaml で終わる名前（ファイル名かパス）があれば、その workflow の ID で run を照らす
# 想定する脅威: 事故だけ（spec は人が承認したもの）。lint（deploy.py の deploy_check_lint）は、この名前を同じ正規表現でファイル名・パスとして受け、
# 表示名が 2 つ以上のファイルに当たるものを承認の前に止める（WORKFLOW_FILE は deploy.py のものを import して使う）


NOT_STARTED = "not_started"  # poll の状態。GitHub が起動しなかった workflow（_state の skip〔起動して skipped にした run〕とは別）
GATE_START_SEC = 10 * 60  # マージの記録からこの秒数までは、run の無い workflow が起きるのを待つ
GATE_QUIET_SEC = 5 * 60  # その commit の run が全部終わってからこの秒数までは、workflow_run で起動するものを待つ


def updated_at(row):
    """run の終わりの時刻（gh の updatedAt）。読めなければ None。"""
    try:
        return datetime.fromisoformat(str(row.get("updatedAt")).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def not_started_now(rows, gate):
    """待つ commit の run の様子から、run の無い workflow を「起動しなかった」と決めてよいか。
    マージの記録から 10 分たち、run が 0 本、または全部終わって（終わりの時刻が全部読めて）5 分たったとき。"""
    if not gate or not gate["auto"] or time.time() - gate["at"] < GATE_START_SEC:
        return False
    ends = [updated_at(r) if r.get("status") == "completed" else None for r in rows]
    return all(e is not None and time.time() - e >= GATE_QUIET_SEC for e in ends)


def poll(kind, pr, sha, workflows, gate=None):
    """[(名前, 状態, run の id)]。状態は ok・pending・fail・not_started のどれか（許可リストの外は fail）。
    deploy の workflows は {spec の名前: workflow の ID か None}。ID のある名前は ID で、無い名前は gh の workflowName で照らす。
    gate は deploy の {at: 待つマージの記録の時刻, auto: 起動がマージで自動か, failing: 前のマージで落ちたままの名前}。"""
    if kind == "review":
        v = gh_json("pr", "view", str(pr), "--json", "reviewDecision,headRefOid")
        decision = v.get("reviewDecision") or ""
        if decision not in REVIEW:
            raise NotRequired(f"reviewDecision が「{decision}」。レビューの承認はこの PR の要件ではない（承認を待たずにマージを試す）")
        return [("review", REVIEW[decision], None)]
    if kind == "ci":
        rows = gh_json("pr", "checks", str(pr), "--json", "name,bucket,link", empty_when=NO_CHECKS)
        return [(r.get("name"), _state(r.get("bucket")), (RUN_ID.search(r.get("link") or "") or [None, None])[1])
                for r in rows]
    rows = gh_json("run", "list", "--commit", sha, "--limit", "1000", "--json",
                   "databaseId,workflowName,workflowDatabaseId,status,conclusion,updatedAt")
    out = [(w, _state(r.get("conclusion") if r.get("status") == "completed" else r.get("status")), str(r.get("databaseId")))
           for r in rows for w, wid in workflows.items()
           if (r.get("workflowDatabaseId") == wid if wid is not None else r.get("workflowName") == w)]
    seen = {n for n, _, _ in out}
    gone = not_started_now(rows, gate)  # まだ起きていない workflow は待つ（上の条件を満たしたら、前のマージで落ちたままのもの以外は起動しなかったとする）
    return out + [(w, NOT_STARTED if gone and w not in gate["failing"] else "pending", None) for w in workflows if w not in seen]


def workflow_ids(names):
    """{spec の名前: workflow の ID か None}。ファイル名で書いた名前は gh workflow list のパスの末尾で 1 つの workflow に決め、
    0 件か 2 件以上なら待たずに RuntimeError にする（表示名の同じ別のファイルの run を、書いたファイルの run として通さない）。
    await_result の中で呼び、失敗は error として awaits.jsonl に残す。"""
    ids = dict.fromkeys(names)
    files = [n for n in names if WORKFLOW_FILE.search(n)]
    listed = gh_json("workflow", "list", "--all", "--limit", "1000", "--json", "id,path") if files else []
    for n in files:
        hit = [f.get("id") for f in listed if (f.get("path") or "") == n or (f.get("path") or "").endswith("/" + n)]
        if len(hit) != 1:
            raise RuntimeError(f"spec の `- デプロイの確かめ:` の「{n}」に当たる workflow のファイルが {len(hit)} 件。1 つに決まらないので待たない")
        ids[n] = hit[0]
    return ids


def failing_before(d, s, names):
    """待つ commit より前のこの spec のマージで、最後の結果が failure のままの workflow の名前（待ちの記録の順に、success は起動して通った名前を、
    failure は failed の名前を足し引きする。failed の欄が無い古い記録は全部）。読めない行があれば UnreadableAwaits を上げる（呼び出し側が行を名指しして止める）。"""
    shas = {m.get("sha") for m in (s.get("merges") or [])[:last_deploy_position(s) - 1] if m.get("sha")}
    recs = sorted((r for r in awaits(d, s) if r.get("kind") == "deploy" and r.get("sha") in shas
                   and r.get("result") in ("success", "failure")), key=lambda r: r["at"])
    failing = set()
    for r in recs:
        if r["result"] == "success":
            failing -= set(names) - set(r.get("not_started") or [])
        else:
            failing |= set(r["failed"]) if isinstance(r.get("failed"), list) else set(names)
    return failing & set(names)


def deploy_target(d, s, a):
    """--kind deploy の (待つ commit, 待つ workflow, gate)。マージの記録・引数・spec が待てる形かを確かめて、足りなければ止める。
    gate は poll に渡す、マージの記録の時刻・起動がマージで自動か・前のマージで落ちたままの名前。"""
    last = last_deploy_merge(s)
    if not last or not last.get("sha"):
        sys.exit("マージの記録が無い。先に overnight.py merged <dir> --pr <n>")
    if a.workflow:
        sys.exit("--kind deploy は --workflow を受けない。spec の `- デプロイの確かめ:` に並べた workflow を全部待つ")
    if building.sha(d) != s.get("spec_sha256"):
        sys.exit("spec.md が承認の後に変わっている。デプロイは承認した `- デプロイの確かめ:` でだけ待つ")
    workflows = deploy_workflows((d / "spec.md").read_text(encoding="utf-8"))
    if not workflows:
        sys.exit("spec の `- デプロイの確かめ:` に待つ workflow の名前が無い（`、` で並べる）")
    auto = (scope_rows((d / "spec.md").read_text(encoding="utf-8")) or {}).get("デプロイの起動") == AUTO_DEPLOY
    try:
        failing = failing_before(d, s, workflows) if auto else set()  # 「起動しなかった」の判定に使うとき（マージで自動）だけ待ちの記録を読む
    except UnreadableAwaits as e:  # 読めない行を黙って「落ちたまま」に倒さず、ファイルと行番号を名指しする
        if not last.get("rollback"):
            sys.exit(str(e))
        print(f"WARN: {e}（戻しのマージの待ちなので止めず、並べた workflow を全部待つ）", file=sys.stderr)  # 壊れた本番の戻しは最後まで回す
        failing = set(workflows)
    return last["sha"], workflows, {"at": float(last.get("at", 0)), "auto": auto, "failing": failing}


def await_target(d, s, a):
    """(待つ commit, 待つ workflow, PR の head のブランチ, deploy の gate)。--kind ci は PR の head の commit とブランチ、deploy は記録だけでない最後のマージの commit、review は commit を使わない。"""
    if a.kind in ("ci", "review") and a.pr is None:
        sys.exit(f"--kind {a.kind} には --pr が要る")
    if a.kind == "ci":
        v = gh_json("pr", "view", str(a.pr), "--json", "headRefOid,headRefName")
        return v.get("headRefOid"), a.workflow, v.get("headRefName"), None
    if a.kind == "deploy":
        sha, workflows, gate = deploy_target(d, s, a)
        return sha, workflows, None, gate
    return None, a.workflow, None, None


def failed_verdict(failed):
    """1 本でも落ちたときの (result, detail, 待ちの記録に足す欄)。落ちたもの全部が flake の型（run の 1 回目で、ログが flake）なら flake。"""
    flaky = [r for r in failed if r[2] and first_attempt(r[2]) and FLAKE.search(gh("run", "view", r[2], "--log-failed")[1])]
    extra = {"failed": [r[0] for r in failed]}
    if len(flaky) == len(failed):
        return "flake", [f"gh run rerun {r[2]} --failed" for r in flaky], extra
    return "failure", [f"{r[0]}: 失敗（run {r[2]}）" for r in failed if r not in flaky], extra


def all_passed(runs):
    """起動したもの（起動しなかったものを除く）は、1 本は ok で残りは ok か skip。起動したものが 1 本も無く、全部が起動しなかったときも通る
    （run が 0 本、skip だけのうちは通ったとみなさない）。"""
    started = [r for r in runs if r[1] != NOT_STARTED]
    if not started:
        return bool(runs)
    return any(r[1] == "ok" for r in started) and all(r[1] in ("ok", "skip") for r in started)


def await_round(a, sha, workflows, started, timeout, gate=None):
    """gh を 1 回読んだ判定。決まれば (result, detail, 待ちの記録に足す欄)、まだなら None。"""
    runs = poll(a.kind, a.pr, sha, workflows, gate)
    failed = [r for r in runs if r[1] == "fail"]
    if failed:  # 1 本でも落ちたら、残りを待たずに main を起こす
        result, detail, extra = failed_verdict(failed)
        return result, detail, extra if a.kind == "deploy" else {}  # ci・review の待ちの記録は変えない
    if all_passed(runs):
        gone = [r[0] for r in runs if r[1] == NOT_STARTED]
        return "success", [r[0] for r in runs if r[1] != NOT_STARTED] + [f"{n}: 起動しなかった" for n in gone], ({"not_started": gone} if gone else {})
    if time.time() - started >= timeout:
        return "timeout", [f"{n}: {'起動しなかった' if st == NOT_STARTED else st}" for n, st, _ in runs] or ["run がまだ 1 本も無い"], {}
    return None


def await_result(a, sha, workflows, started, timeout, gate=None):
    """結果が決まるまで interval ごとに読んで、(result, detail, 待ちの記録に足す欄) を返す。"""
    try:
        if a.kind == "deploy":
            workflows = workflow_ids(workflows)
        while True:
            verdict = await_round(a, sha, workflows, started, timeout, gate)
            if verdict:
                return verdict
            time.sleep(a.interval)
    except NotRequired as e:
        return "not_required", [str(e)], {}
    except Exception as e:  # 読めないときは失敗として main を起こす（黙って待ち続けない）
        return "error", [f"{type(e).__name__}: {e}"], {}


def append_await_log(d, entry):
    """awaits.jsonl に 1 行足す（前の書き手が途中で切れていたら、改行を先に足す）。"""
    log = d / AWAITS_LOG
    cut = log.exists() and log.stat().st_size and not log.read_bytes().endswith(b"\n")
    with log.open("a", encoding="utf-8") as f:
        f.write(("\n" if cut else "") + json.dumps(entry, ensure_ascii=False) + "\n")


AWAIT_EXIT = {"success": 0, "timeout": 2, "flake": 3}


def cmd_await(a):
    if not Path(a.dir).is_absolute():
        sys.exit("<dir> は絶対パスで渡す（Stop hook は待ちのプロセスの引数に spec の絶対パスがあるかで確かめる）")
    d = Path(a.dir)
    s = state.load_state(d)
    if s.get("phase") != "building":
        out.refuse(s, "await は自走中（building）だけ受ける")
    sha, workflows, branch, gate = await_target(d, s, a)
    timeout = (a.timeout_min if a.timeout_min is not None else DEFAULT_TIMEOUT[a.kind]) * 60
    started = time.time()
    tmp = d / f".{AWAIT_FILE}.{os.getpid()}"  # 書き終えてから置き換え、読む側（Stop hook・見回り役・status）に書きかけを見せない
    try:
        tmp.write_text(json.dumps({"pid": os.getpid(), "started_at": started, "deadline": started + timeout + GRACE_SEC,
                                   "kind": a.kind, "pr": a.pr, "dir": str(d)}), encoding="utf-8")
        os.replace(tmp, d / AWAIT_FILE)
    except OSError:  # 書けなかった一時ファイルを spec のディレクトリに残さない（commit に入らないように）
        tmp.unlink(missing_ok=True)
        raise
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    result, detail, extra = "error", [], {}
    try:
        result, detail, extra = await_result(a, sha, workflows, started, timeout, gate)
    finally:
        append_await_log(d, {"kind": a.kind, "pr": a.pr, "sha": sha, **({"head_branch": branch} if branch else {}),
                             "result": result, "started_at": started, "at": time.time(), "detail": detail, **extra})
        (d / AWAIT_FILE).unlink(missing_ok=True)
    print(f"await {a.kind}: {result}\n- " + "\n- ".join(detail))
    if result == "flake":
        print("flake の型（1 回目の実行）。上のコマンドを main の Bash で打ち、await を起動し直す（2 回目に落ちたら失敗として扱う）")
    return AWAIT_EXIT.get(result, 1)


def first_attempt(run_id):
    """run がまだ 1 回目の実行か（gh の attempt で決める。await を起動し直しても再実行は 1 回だけになる）。読めなければ False。"""
    try:
        return gh_json("run", "view", run_id, "--json", "attempt").get("attempt") == 1
    except Exception:
        return False


def prototype_ok(d, s):
    """承認の前の試作を許すか。(真偽, 読めなかったときの理由か None)。大きさ S か、新しく作る repo（state.json の existing が false）で依る spec の無い M だけ真。読めない・形が違う・無いなら偽。"""
    try:
        size = stages.stated_size(stages.COMMENT_BLOCK.sub("", stages.section((Path(d) / "spec.md").read_text(encoding="utf-8"), "制約") or ""))[0]
        return size == "S" or (size == "M" and autopilot.is_new_repo(s) and not after.after_name(Path(d))), None
    except Exception as e:
        return False, f"spec.md が読めない（{type(e).__name__}）"


def unrecorded_review(d, s):
    """最後の評価役の起動（hook が記録した review_launches）より後に review の記録が無ければ、その旨の文。あれば None。"""
    reviews = s.get("reviews") or []
    if (s.get("review_launches") or [0])[-1] > (reviews[-1]["at"] if reviews else 0):
        return f"{d} は評価役を起動したのに結果が記録されていない。評価役の結果を `autopilot.py review {d} --high ...` で記録してから進む"
    return None


def cmd_dispatch(a):
    """実装役に渡す時点の HEAD を記録する（handoff はここから commit が増えたかを見る）。"""
    d = Path(a.dir)
    s = state.load_state(d)
    small, why = prototype_ok(d, s) if s.get("phase") == "discovery" else (False, None)
    if not (s.get("phase") == "building" or small):
        out.refuse(s, "dispatch は自走中（building）か、承認の前の試作（大きさ S、または新しく作る repo の M）だけ受ける" + (f"。{why}" if why else ""))
    name, reqs, stop = impl_name(d, s, a.task)
    stop = stop or unrecorded_review(d, s) or "\n".join(round_cap_errors(d, s))  # 評価役の結果を記録しないまま直しへ進まない（開いた dispatch の後では review を記録できない）
    if stop:
        print(stop)
        return 1
    bad = input_dispatch_errors(d, s, reqs)
    if bad:
        print("dispatch: 最後のレビューの high の要件に、入力の種類の表が足りない。記録しない\n" + "\n".join(f"- {x}" for x in bad))
        return 1
    base = head(stages.repo_root(d))
    model, effort = defined(name)  # handoff が照らし合わせる定義の値を、行に残す（読めなければ None）
    s.setdefault("dispatches", []).append({"base": base, "tasks": a.task, "reqs": reqs, "agent": name, "at": time.time(),
                                           "model": model, "effort": effort,
                                           "session": os.environ.get("CLAUDE_CODE_SESSION_ID"),
                                           **({"prototype": True} if s.get("phase") == "discovery" else {})})
    state.save_state(d, s)
    for q in high_reqs(s, reqs):
        if input_kinds(d, q)[2]:
            continue
        print(f"{q} は high。表 {d / 'inputs' / (q + '.md')} の行ごとにテストを書かせ、テストの欄（<path>::<テスト名>）を埋めさせる")
    print(f"dispatch: {', '.join(a.task)} を {(base or 'commit の無い repo')[:8]} から実装役に渡す。起動する agent:\n{name}")
    return 0


def new_commits(root, base, now):
    """base から now までの commit の数（rebase の後も数えられる）。読めなければ 0。"""
    if now is None:
        return 0
    if base is None:
        return 1
    try:
        return int(stages.git_lines(root, "rev-list", "--count", f"{base}..{now}")[0])
    except (RuntimeError, IndexError, ValueError):
        return 0


AGENTS = Path(__file__).resolve().parent.parent / "agents"
ALIASES = ("opus", "sonnet", "fable", "haiku")


def defined(name):
    """agent 定義の (model, effort)。読めなければ (None, None)。"""
    try:
        head = re.match(r"---\n(.*?\n)---\n", (AGENTS / f"{name}.md").read_text(encoding="utf-8"), re.S)
        fm = dict(re.findall(r"^(model|effort): *(\S+)", head.group(1) if head else "", re.M))  # 本文の行頭の model: などは読まない
    except (OSError, ValueError):  # UnicodeDecodeError は ValueError の子
        return None, None
    return fm.get("model"), fm.get("effort")


def same_model(want, got):
    """定義の model（別名か ID）と、動いた model の ID が合うか。"""
    return isinstance(got, str) and (got == want or want in ALIASES and got.startswith(f"claude-{want}-"))


def launches(session, since):
    """session で since の後に起動した subagent の [(agent の名前, {model}, {effort}, 読めない記録の名前 or None)]。
    host は subagent ごとに <config>/projects/<project>/<session>/subagents/agent-<id>.meta.json と .jsonl を書く。
    meta.json が読めない記録は数えない。実装役と読めて transcript が読めない記録は、読めない記録として返す（照合できないまま通さない）。"""
    home = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    out = []
    for meta in home.glob(f"projects/*/{session}/subagents/*.meta.json"):
        try:
            name = stages.loads(meta.read_text(encoding="utf-8"), "meta.json")["agentType"].split(":")[-1]
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
        log = meta.with_name(meta.name[: -len(".meta.json")] + ".jsonl")
        try:
            launch = read_launch(name, log, since)
        except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError):
            try:  # transcript が無ければ meta.json の時刻で決める
                late = (log if log.exists() else meta).stat().st_mtime >= since
            except OSError:
                late = True
            launch = (name, set(), set(), log.stem) if late else None
        if launch:
            out.append(launch)
    return out


def read_launch(name, log, since):
    """1 つの subagent の (名前, {model}, {effort}, None)。since より前に起動したものは None。形が違えば例外を投げる。
    model は transcript から読む（meta.json に無いことがある。<synthetic> は host が足す行）。"""
    lines = [line for line in log.read_bytes().decode("utf-8").split("\n") if line.strip()]  # "\n" だけで割る（本文の U+2028 で割らない）
    if datetime.fromisoformat(stages.loads(lines[0], "transcript の行")["timestamp"].replace("Z", "+00:00")).timestamp() < since:
        return None
    models, efforts = set(), set()
    for row in map(stages.loads, lines):
        if row.get("type") != "assistant" or row["message"].get("model") == "<synthetic>":
            continue
        model, effort = row["message"].get("model"), row.get("effort")
        if not isinstance(model, str) or not isinstance(effort, (str, type(None))):
            raise TypeError("model・effort の形が違う")
        models.add(model)
        efforts.add(effort)
    return name, models, efforts, None


def launch_errors(dispatch):
    """dispatch が指した実装役が、定義の model と effort で起動されたか。実装役を起動しなかった（main が書いた・
    実装役でない agent だけに書かせた）・別の段の実装役を起動した・model を渡した・main の effort を継承した、を拒む。
    範囲: 起動した実装役の agent・model・effort が定義と合うかだけを見る。想定するのは事故（model の渡し間違い、
    effort の継承、段の取り違え）で、わざと避ける形は想定しない。やらないこと: main が自分で書いた commit・amend・merge
    の見分けのうち統合先も変えたファイルへの書き込み（rebase の衝突の解消と区別できない）、定義と違う model が書いた commit の除去（戻すのは手順書の main の手順）。"""
    name, session = dispatch.get("agent"), dispatch.get("session") or os.environ.get("CLAUDE_CODE_SESSION_ID")
    early = launch_unknown(name, session)
    if early:
        return early
    runs = [r for r in launches(session, float(dispatch.get("at") or 0)) if r[0].startswith("autopilot-implementer")]
    errors = [f"{name} の起動の記録 {bad} が読めない（照合できない）" for t, _, _, bad in runs if bad and t == name]
    errors += [f"dispatch は {name} を指したが、{t} を起動した" for t, _, _, _ in runs if t != name]
    mine = [r for r in runs if r[0] == name and not r[3]]
    if not mine and not errors:
        return [f"dispatch の後に {name} を起動した記録が無い（main が書いた、または別の agent に書かせた）"]
    return errors + model_effort_errors(name, mine)


def launch_unknown(name, session):
    """記録に実装役の名前が無い・セッションが分からない、のどちらかなら、その文の 1 つ組。両方読めれば None。"""
    if not name:
        return ["dispatch の記録に実装役の名前が無い（前の版の記録か、手で直した記録）。dispatch から打ち直す"]
    if not isinstance(session, str) or not stages.SESSION_ID.fullmatch(session):
        return ["dispatch したセッションが分からない（CLAUDE_CODE_SESSION_ID が無い）ので、実装役の起動の記録を確かめられない"]
    return None


def model_effort_errors(name, mine):
    """起動した実装役（mine）の model と effort が、定義と合うか。"""
    model, effort = defined(name)
    errors = []
    for _, models, efforts, _ in mine:
        if not models or not all(same_model(model, m) for m in models):
            errors.append(f"{name} が model {'・'.join(sorted(map(str, models))) or 'なし'} で動いた（定義は {model}）。"
                          "起動のときに model を渡さない")
        if efforts != {effort}:
            errors.append(f"{name} が effort {'・'.join(sorted(map(str, efforts))) or 'なし'} で動いた（定義は {effort}）")
    return errors


def after_close_errors(root, tip, now):
    """閉じた tip の後に main が書いたコードの検査。spec のファイルの外で、tip と今の HEAD で中身が違うファイルから、統合先が
    変えたファイル（rebase・merge で入る分）を除いて、残りを拒む。tip が読めなければ拒む。"""
    def git(*args):
        out = subprocess.run(["git", "-c", "core.quotePath=false", *args], cwd=root, capture_output=True, text=True)
        return out.stdout.strip() if out.returncode == 0 else None
    def names(a, b):
        out = subprocess.run(["git", "-c", "core.quotePath=false", "diff", "-z", "--name-only", *stages.GATE_DIFF, a, b], cwd=root, capture_output=True, text=True)
        if out.returncode != 0:
            raise RuntimeError(out.stderr.strip())
        return {f for f in out.stdout.split("\0") if f}
    if git("rev-parse", "--verify", "--quiet", f"{tip}^{{commit}}") is None:
        return [f"閉じたときの tip（{str(tip)[:8]}）が repo に無い（読めない）ので、閉じた後の変更を確かめられない"]
    try:
        cur, up = git("symbolic-ref", "-q", "HEAD"), git("rev-parse", "--symbolic-full-name", "@{u}")
        short = cur.removeprefix("refs/heads/") if cur else None
        merged = set()
        for ref in (git("for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes") or "").splitlines():
            if ref in (cur, up) or ref.endswith("/HEAD") or (short and ref.startswith("refs/remotes/") and ref.endswith("/" + short)):
                continue
            if contains(root, tip, ref) or contains(root, now, ref):
                continue
            mb0, mb1 = git("merge-base", tip, ref), git("merge-base", now, ref)  # 統合先を merge した後は tip が今の HEAD の祖先で、tip と HEAD の merge-base は tip 自身になる。統合先から見た分岐点を使う
            if mb0 and mb1 and contains(root, mb0, mb1):
                merged |= names(mb0, mb1)
        mine = sorted(f for f in names(tip, now) - merged if not stages.SPEC_FILES.search(f))
    except (RuntimeError, OSError) as e:
        return [f"閉じた後の変更を確かめられない: {e}"]
    if mine:
        return [f"閉じた後に、統合先が変えていないコードが変わっている: {', '.join(mine)}。閉じた tip（{tip[:8]}）に戻して commit するか、"
                "dispatch から実装役に直させる"]
    return []


def checked_tasks(d):
    """tasks.md で [x] のタスクの番号と、[ ] のタスクの数。改行を含むコメント（stages.strip_multiline_comments）の中の行は数えない。"""
    text = stages.strip_multiline_comments((d / "tasks.md").read_text(encoding="utf-8"))
    rows = [m for m in map(stages.TASK.match, text.splitlines()) if m]
    return {m.group(2) for m in rows if m.group(1) in "xX"}, sum(m.group(1) == " " for m in rows)


def ok_message(d, lead="handoff: OK。"):
    """handoff の OK の行。タスクが全部 [x] なら、触れるものは評価役に進む前に「遊べます」の行を出すよう促す行を足す。"""
    msg = f"{lead}評価役に進む"
    if checked_tasks(d)[1] == 0:
        msg += "\n最後のタスクを閉じた。触れるもの（ブラウザや CLI）なら、評価役を起動する前に「遊べます: <開き方>。評価を続けます」と 1 行だけ出す（問いではない）"
    return msg


def cmd_handoff(a):
    """閉じた後の 2 つの形（dispatch を打たずに起動した実装役は hooks/agent_gate.py が起動で止める。閉じた後に main が書いた
    コードは、閉じた tip と中身が違うファイルから統合先が変えたものを除いて見分ける）を拒む。見分けない残りは、統合先も変えた
    ファイルへの main の書き込み。受ける形は 3 つだけ。最後の dispatch が開いている: 全部を確かめる。閉じていて HEAD が閉じたときの tip: 記録済み。
    閉じていて HEAD が違う（マージの前の rebase を通すため。rebase に限らず受ける）: 増分も起動も見ず、commit していない
    コードと [x] だけを確かめる。"""
    d = Path(a.dir)
    s = state.load_state(d)
    if s.get("phase") != "building":
        out.refuse(s, "handoff は自走中（building）だけ受ける")
    root = stages.repo_root(d)
    now, errors = head(root), []
    dispatches = got(s, "dispatches", [])
    if not dispatches:
        return out.report(["dispatch の記録が無い。実装役に渡す前に overnight.py dispatch <dir> --task T<n>"], [], "")
    n = len(dispatches) - 1
    closed = [h for h in got(s, "handoffs", []) if h.get("dispatch") == n]
    missing = [t for t in a.task if t not in got(dispatches[-1], "tasks", [])]
    if missing:
        errors.append(f"{', '.join(missing)} は最後の dispatch で渡していない（渡すたびに dispatch する）")
    if closed and closed[-1].get("tip") == now and not missing:
        print(ok_message(d, "handoff: 最後の dispatch は今の HEAD で記録済み。"))
        return 0
    if not closed:  # 開いている dispatch: 実装役の commit が増えたかを数える
        errors += open_dispatch_errors(root, dispatches[-1], now)
    elif closed[-1].get("tip") != now:  # 閉じた後に HEAD が動いた: main が書いたコードを見分ける
        errors += after_close_errors(root, closed[-1].get("tip"), now)
    errors += every_handoff_errors(d, s, a.task, got(dispatches[-1], "reqs", []), root) + ruler.guard_errors(d, s)  # 守るファイルが lock の後に変わっていないか
    try:
        files, main_head = changed_files(root, s.get("start"), now, s)
    except RuntimeError as e:
        errors.append(f"この spec が変えたファイルを git で引けない（{e}）")
    if not errors:
        row = {"tip": now, "tasks": a.task, "dispatch": n, "at": time.time(), "files": files, "main_head": main_head}
        s.setdefault("handoffs", []).append(row)
        state.save_state(d, s)
        regression.attach(d, root, now, row["at"])  # 判定は変えない。回帰テストの結果だけを、回した後に読み直した state.json の行へ足す
    return out.report(errors, [], ok_message(d))


def changed_files(root, start, tip, s):
    """この spec が tip までに変えたファイルと、除きに使った origin/HEAD の sha（remote の無い repo は None）。
    起点（新しく作る repo は空の木）から tip までの差分から、取り込んだ・載せ替えた既定のブランチだけが変えたファイル（autopilot.main_only）を除く。
    main_only は spec が統合先に入った後は spec 自身も外し、マージの後は履歴の形から spec の commit と取り込んだ commit を見分けられないので、
    統合先に入る前の handoff で引いて残す。sha は、取り込んだファイルを見分けた記録かを merged が読むために残す。

    範囲: 起点の無い新しい repo でも、取り込んだ既定のブランチだけが変えたファイルを除く（main_only が空の木を起点にする）。
    origin の無い repo・origin/HEAD を引けない repo・マージを記録していない実装役の commit が origin/HEAD に入った repo は、見分けられないので止める
    想定する脅威: 事故（取り込んだファイルを spec のファイルに数え、または spec 自身のファイルを取り込んだものとして除き、別の spec の PR を
    この spec のマージとして記録する・この spec の PR を断る）だけ
    やらないこと: 起点のある repo の除き方と、lint の大きさの数え方（start が要る）を変えること。origin 以外の remote から既定のブランチを読むこと。
    remote の無い repo は今のまま通す
    """
    remotes = autopilot.git_out(root, "remote").split()
    ref = autopilot.git_out(root, "rev-parse", "--verify", "--quiet", "refs/remotes/origin/HEAD^{commit}")
    if remotes and "origin" not in remotes:
        raise RuntimeError(f"origin が無いので見分けられない（remote: {', '.join(remotes)}。取り込んだファイルを除けない）。PR を出す remote を origin の名前にする"
                           f"（git remote rename {remotes[0]} origin）。その後 git remote set-head origin --auto を打ってから handoff し直す")
    if remotes and not ref:
        raise RuntimeError("origin の既定のブランチ（refs/remotes/origin/HEAD）を引けず、取り込んだファイルを見分けられない。"
                           "git remote set-head origin --auto を打ってから handoff し直す")
    if ref and implementer_commits_in(root, s, tip, ref):
        raise RuntimeError("origin/HEAD がこの spec のブランチを指していて見分けられない（取り込んだファイルと spec のファイルが同じ線に並ぶ）。"
                           "origin の既定のブランチを spec のブランチでないものに直してから git remote set-head origin --auto を打ち、handoff し直す"
                           "（spec の PR をマージした後なら、overnight.py merged <dir> --pr <n> で記録してから handoff し直す）")
    changed = set(stages.git_lines(root, "diff", "--name-only", *stages.GATE_DIFF, start or EMPTY_TREE, tip))
    return sorted(changed - autopilot.main_only(root, start, tip)), ref or None


def implementer_commits_in(root, s, now, ref):
    """マージを記録していないこの spec の実装役の commit が ref（origin/HEAD）に入っている。dispatch ごとに、その dispatch を閉じた handoff の
    tip（閉じていなければ now）を実装役の最後の commit として見て（first-parent の線は、その祖先なので tip が入っていなければ入っていない）、
    merges に記録したマージの head の祖先（マージ済みで、既定に入るのが正しい）を除く。

    範囲: tip が base と同じ dispatch は commit が無いので見ない。base が None の dispatch は commit があるものとして見る（止める側）。
    マージを記録した後の後続の PR（references/after-pr.md の 6）は、前の dispatch の tip が merge commit で origin/HEAD に入っても止めない
    想定する脅威: 事故（spec の commit が既定に入った repo で main_only が spec 自身のファイルを除き、記録が空になる）だけ。
    merges の head は 40 桁か 64 桁の sha だけを読み、ほかの値の行は除かない（止める側）
    やらないこと: ブランチの名前・upstream で比べること。線の途中の commit を見ること（早送り・rebase で取り込んだ既定のブランチの commit が
    線に乗り、履歴の形で見分けられない）。merge commit・早送りでマージしたのに merged を記録していない間の handoff を通すこと（merged を打ってから打ち直す。
    squash・Rebase and merge でマージしたときは、dispatch の tip の sha が origin/HEAD に入らないので、記録していなくても止まらない）。
    push の後に実装役が commit を積み、その tip がまだ origin/HEAD に無い dispatch を止めること
    """
    merged = [m["head"] for m in got(s, "merges", []) if isinstance(m, dict) and isinstance(m.get("head"), str) and stages.FULL_SHA.match(m["head"])]
    tips = {h.get("dispatch"): h.get("tip") for h in got(s, "handoffs", [])}
    for i, dispatch in enumerate(got(s, "dispatches", [])):
        tip = tips.get(i, now)
        if tip != dispatch.get("base") and contains(root, tip, ref) and not any(contains(root, tip, m) for m in merged):
            return True
    return False


def open_dispatch_errors(root, dispatch, now):
    """開いている dispatch の確かめ: 時点が今の HEAD の祖先で、commit が増え、実装役が定義どおりに起動された。"""
    base, errors = dispatch.get("base"), []
    if base is not None and not contains(root, base, now):
        errors.append(f"dispatch の時点（{base[:8]}）が今の HEAD の祖先でない。実装役に渡している間に履歴が書き換わった")
    elif new_commits(root, base, now) == 0:
        errors.append(f"{(base or '着手の時点')[:8]} の後に commit が無い。実装役の「commit した」は事実と違う")
    return errors + launch_errors(dispatch)


def every_handoff_errors(d, s, tasks, reqs, root):
    """どの形でも見る確かめ: 入力の表・commit していないコード・タスクの [x]。"""
    errors = input_handoff_errors(d, s, reqs, root)
    dirty = dirty_code(root)
    if dirty:
        errors.append(dirty_message(root, dirty))
    done = checked_tasks(d)[0]
    return errors + [f"{t} が tasks.md で [x] になっていない{example_hint(d, t)}" for t in tasks if t not in done]


def example_hint(d, task):
    """コメントの中の書き方の例の行が、タスクの行の代わりに [x] になっていれば、そう名指しする句。

    範囲: handoff の「[x] になっていない」の文に句を足すだけ。通す・止めるの判定は変えない
    想定する脅威: 事故（実装役が最初に当たった行を置換して例の行に印を付ける）だけ
    やらないこと: 例の行を自動で直すこと、tasks.md の書式の検査を変えること
    """
    text = (d / "tasks.md").read_text(encoding="utf-8")
    ticked = any(re.search(rf"\[[xX]\] {re.escape(task)}:", m.group(0)) for m in stages.COMMENT_BLOCK.finditer(text))
    return f"（コメントの中の書き方の例が [x] になっている。例は [ ] に戻し、`- [ ] {task}:` で始まるタスクの行を [x] にする）" if ticked else ""


def cmd_ready(a):
    d = Path(a.dir)
    s = state.load_state(d)
    if a.rollback:
        return ready_rollback(d, s, a.pr)
    broken = production_errors(d, s, done=False)
    if broken:
        print("ERROR: " + broken[0] + "。戻す PR でなければマージしない")
        return 1
    if deploy_exhausted(d, s):
        print(f"ERROR: デプロイの失敗を直す PR が {MAX_DEPLOY_FIXES} 回とも通らなかった（上限）。この PR はマージせず、"
              "overnight.py park --kind deploy で積む")
        return 1
    reviews = got(s, "reviews", [])
    reviewed = reviews[-1].get("sha") if reviews else None
    v = gh_json("pr", "view", str(a.pr), "--json", "state,headRefOid,files,changedFiles")
    pr_head = v.get("headRefOid")
    root, now = stages.repo_root(d), head(stages.repo_root(d))
    if reviewed and pr_head != reviewed and not stages.only_tests_and_docs(root, reviewed, pr_head) \
            and stacked_prefix(root, reviewed, pr_head, now):  # stacked PR の前の PR: 履歴の中の commit で、前の PR の code が今の HEAD と同じ
        why = prefix_code_error(root, pr_head, now, v)
        if why:
            print(f"ERROR: PR {a.pr} は stacked PR の前の PR だが、{why}。評価役が見た HEAD と PR の head が違い、テスト・文書の外も変わっている")
            return 1
        reviewed = pr_head
    if not reviewed or (pr_head != reviewed and not stages.only_tests_and_docs(root, reviewed, pr_head)):
        print(f"ERROR: 評価役が見た HEAD（{reviewed}）と PR の head（{pr_head}）が違い、テスト・文書の外も変わっている。"
              "評価役を 1 本だけ回し直して review を記録してからマージする")
        return 1
    if not any(x.get("kind") == "ci" and x.get("result") == "success" and x.get("sha") == pr_head for x in awaits(d, s)):
        print(f"ERROR: PR の head（{pr_head}）で CI が通った記録が無い。overnight.py await <dir> --kind ci --pr {a.pr}")
        return 1
    stale = stale_reply_error(root, a.pr, pr_head)
    if stale:
        print("ERROR: " + stale)
        return 1
    errors, _ = autopilot.check(d, stage="pr")
    if errors:
        print("ERROR: " + "\nERROR: ".join(errors))
        return 1
    print("ready: 評価役が見た head と同じ（またはテスト・文書だけの違い）で、CI が通り、PR の前の検査も通る。gh pr merge を打つ")
    return 0


REFUSE_ROLLBACK = "ロールバックは人が打つ手順なので、agent は戻さない。block --no-rollback で人に渡す"


def refuses_rollback(d, s):
    """戻しを断る spec（ロールバックが人の手順、または playbook が iac）か。断るなら理由を出す。
    spec.md が承認の後に変わっていたら、書き換えで断りを外せるので、承認した中身を確かめられず断る。"""
    if building.sha(d) != s.get("spec_sha256"):
        print("ERROR: spec.md が承認の後に変わっていて、戻すかを承認した spec で決められないので、agent は戻さない。block --no-rollback で人に渡す")
        return True
    if agent_cannot_rollback((d / "spec.md").read_text(encoding="utf-8")):
        print("ERROR: " + REFUSE_ROLLBACK)
        return True
    return False


def ready_rollback(d, s, pr):
    """戻す PR: 評価役の巡は要らない。PR の head が spec のマージを戻していて、その head で CI が通っている。"""
    if refuses_rollback(d, s):
        return 1
    v = gh_json("pr", "view", str(pr), "--json", "state,headRefOid,baseRefOid")
    pr_head = v.get("headRefOid")
    err = rollback_error(stages.repo_root(d), s, pr_head, v.get("baseRefOid"))
    if err:
        print(f"ERROR: PR {pr} は spec のマージを戻していない: {err}")
        return 1
    # 読めない待ちの記録があっても戻せるよう、読める行だけで見る（記録が欠けても、通った記録が無いと断る側にしか倒れない）
    if not any(x.get("kind") == "ci" and x.get("result") == "success" and x.get("sha") == pr_head for x in awaits(d, s, strict=False)):
        print(f"ERROR: PR の head（{pr_head}）で CI が通った記録が無い。overnight.py await <dir> --kind ci --pr {pr}")
        return 1
    print("ready: spec のマージを戻す PR で、CI が通っている。gh pr merge を打つ")
    return 0


def pr_file_verdict(d, s, pr, v, reviewed):
    """done の後の merged: PR が変えたファイルで、この spec の PR かを見分ける。(断る文か None, 評価の後に code が変わったか)。
    この spec が変えたファイルは、評価役の commit と同じ tip の handoffs の行に handoff が残した記録を読む（changed_files）。
    git に渡すのは sha と `--` の後のパスだけで、PR のファイル名は PR の作者が決められるので pathspec の魔法を読ませない（--literal-pathspecs）。"""
    root, head = stages.repo_root(d), v.get("headRefOid")
    if not reviewed:
        return f"PR {pr} を見分けられない: 評価役の commit が state.json に無い", False
    rows = [h for h in got(s, "handoffs", []) if isinstance(h, dict) and h.get("tip") == reviewed
            and isinstance(h.get("files"), list) and all(isinstance(f, str) for f in h["files"])]
    if not rows:
        return (f"PR {pr} を見分けられない: 評価役の commit（{str(reviewed)[:12]}）で handoff が残した、この spec が変えたファイルの記録が無い"
                "（この記録を残す版より前に handoff した spec）。記録しない"), False
    if "main_head" not in rows[-1]:
        return (f"PR {pr} を見分けられない: 評価役の commit（{str(reviewed)[:12]}）の handoff の記録は、取り込んだファイルを見分けたかを残す版より前の古い版の記録なので、"
                "取り込んだファイルが入っていないと言えない。記録しない（人が記録を見て判断する）"), False
    mine = set(rows[-1]["files"])
    cat = stages.try_git(root, ["cat-file", "-e", f"{head}^{{commit}}"]) if isinstance(head, str) and stages.FULL_SHA.match(head) else None
    if cat is None or cat.returncode != 0:
        return f"PR {pr} の head の commit（{str(head)[:12]}）が手元で読めない。head を fetch してから打ち直す（git fetch origin pull/{pr}/head）", False
    paths = pr_paths(v)
    if paths is None:
        return f"PR {pr} が変えたファイルの全部を読めない（gh は 100 件で切る）ので、この spec の PR かを見分けられない。記録しない", False
    extra = sorted(p for p in paths if stages.is_code(p) and p not in mine)
    if extra:
        shown = ", ".join(extra[:5]) + (f" ほか {len(extra) - 5} 件" if len(extra) > 5 else "")
        return f"PR {pr} が、この spec が評価役の commit までに変えていない code のファイルを変えている: {shown}（後に積んだ別の spec の PR でないかを確かめる）", False
    if not mine.intersection(paths):
        return f"PR {pr} が変えたファイルに、この spec が変えたファイルが 1 つも無い（別の spec の PR でないかを確かめる）", False
    code = [p for p in paths if stages.is_code(p)]
    if not code:
        return None, False
    cmp = stages.try_git(root, ["--literal-pathspecs", "diff", "--quiet", *stages.GATE_DIFF, reviewed, head, "--", *code])
    if cmp is None or cmp.returncode not in (0, 1):
        return f"PR {pr} の code のファイルを評価役の commit と比べられない", False
    return None, cmp.returncode == 1


def cmd_merged(a):
    d = Path(a.dir)
    s = state.load_state(d)
    if s.get("phase") not in ("building", "done"):
        out.refuse(s, "merged は自走中（building）か done の後だけ受ける（範囲が「PR まで」の spec は done の後にマージする）")
    if a.rollback and refuses_rollback(d, s):
        return 1
    if s.get("phase") == "done" and scope_of(d) != PR and not parked_merge(d, s):
        print(f"ERROR: done の後のマージの記録は、範囲が「{PR}」の spec と、マージを park に積むか承認の待ちが上限を過ぎて done にした spec だけ（それ以外の範囲がマージ以上の spec は自走の中でマージを記録する）")
        return 1
    if s.get("phase") == "done" and not all(isinstance(s.get(k), (int, float)) for k in ("done_at", "created_at")):
        print("ERROR: done_at か created_at が読めないので、done の後のマージを記録できない")
        return 1
    merges = s.setdefault("merges", [])
    if any(m.get("pr") == a.pr for m in merges):
        print(f"merged: PR {a.pr} は記録済み")
        return 0
    v = gh_json("pr", "view", str(a.pr), "--json", "state,mergedAt,mergeCommit,headRefOid,headRefName,files,changedFiles")
    if v.get("state") != "MERGED" or not v.get("mergedAt"):
        print(f"ERROR: PR {a.pr} はマージされていない（state={v.get('state')}）。branch protection に断られたら回避せず park する")
        return 1
    if s.get("phase") == "building" and not a.rollback:
        stale = stale_reply_error(stages.repo_root(d), a.pr, v.get("headRefOid"), merged=True)
        if stale:
            print("ERROR: " + stale)
            return 1
    sha = got(v, "mergeCommit", {}).get("oid")
    at = iso_time(v["mergedAt"]) if s.get("phase") == "done" else time.time()  # done の後は人が先にマージしているので GitHub の時刻。自走中は予算の時計なので打った時刻
    entry = {"pr": a.pr, "at": at, "sha": sha, "head": v.get("headRefOid"), "head_branch": v.get("headRefName")}
    if records_only(v):
        entry["records_only"] = True  # デプロイの確かめは、このマージを最後のマージに数えない
    if s.get("phase") == "done":
        reviewed = (got(s, "reviews", [{}])[-1] or {}).get("sha")
        if at < s.get("done_at", 0):
            print(f"ERROR: PR {a.pr} は done より前にマージされている（PR の番号を確かめる）")
            return 1
        if s.get("applied_at") is not None:
            print(f"ERROR: apply を記録した後のマージは受けない（apply までの分と順が食い違う。PR {a.pr} が別の spec の PR でないかを確かめる。同じ spec の残りの PR なら、記録済みの apply は変えられないので、このマージは記録に残らない）")
            return 1
        err, unreviewed = pr_file_verdict(d, s, a.pr, v, reviewed)
        if err:
            print(f"ERROR: {err}")
            return 1
        if unreviewed:
            entry["unreviewed"] = True  # Update branch・done の後の直しなど。記録はするが、評価の後に変わったことを残す
    if a.rollback:
        if not (a.reason or "").strip():
            sys.exit("--rollback には --reason が要る")
        err = rollback_error(stages.repo_root(d), s, v.get("headRefOid"), f"{sha}^1" if sha else None)
        if err:
            print(f"ERROR: PR {a.pr} のマージは spec のマージを戻していない: {err}")
            return 1
        entry.update(rollback=True, reason=stages.masked(d, a.reason))
    merges.append(entry)
    if s.get("merged_at") is None:  # マージ後の予算は承認のときに固めた値（spec を読み直さない）
        s.update(merged_at=at, paused_at_merge=float(s.get("paused_sec", 0)))
    if s.get("phase") == "done" and not __import__("runlog").record_after_done(d, s, "merged"):
        return 1  # runs.jsonl に書けなければ state も書かない（打ち直せば記録できる）
    state.save_state(d, s)
    if s.get("phase") == "done":
        note = "。評価の後に code が変わった head（unreviewed）" if entry.get("unreviewed") else ""
        print(f"merged: PR {a.pr}（{v['mergedAt']} にマージ）{note}")
    else:
        print(f"merged: PR {a.pr}。マージ後の予算 {s.get('post_budget_min') or s['budget_min']} 分")
    return 0


def iso_time(text):
    """ISO 8601 の時刻（GitHub の `Z` 付きを含む）を epoch 秒にする。読めなければ止める。"""
    try:
        return datetime.fromisoformat(str(text).replace("Z", "+00:00")).timestamp()
    except ValueError:
        sys.exit(f"時刻が読めない（ISO 8601 で渡す。例 2026-12-03T10:00:00+09:00）: {text}")


def cmd_applied(a):
    """done の後に apply（デプロイの完了）の時刻を記録し、done まで・apply までの分を出す。"""
    d = Path(a.dir)
    s = state.load_state(d)
    if s.get("phase") != "done":
        out.refuse(s, "applied は done の後だけ受ける")
    if not all(isinstance(s.get(k), (int, float)) for k in ("done_at", "created_at")):
        print("ERROR: done_at か created_at が読めないので、apply までの分を出せない")
        return 1
    if scope_of(d) != PR:
        print(f"ERROR: applied は範囲が「{PR}」の spec だけ受ける（ほかの範囲は自走がデプロイまで記録する）")
        return 1
    at = iso_time(a.at)
    if not s["done_at"] <= at <= time.time() + 60:
        print("ERROR: --at が done より前か未来（apply が終わった時刻を渡す）")
        return 1
    if s.get("applied_at") is not None:
        if abs(s["applied_at"] - at) >= 1:
            print("ERROR: apply の時刻は記録済みで、--at と違う（記録済みの時刻は変えない）")
            return 1
        return _print_applied(s)  # 同じ時刻の打ち直しは記録済みとして通す（前の版で記録した、または state.json を手で直した、apply の後のマージがあっても）
    if not got(s, "merges", []):
        print(f"ERROR: マージの記録が無い。先に overnight.py merged {d} --pr <n> を打つ（apply はマージの後）")
        return 1
    if at < max(float(m.get("at", 0)) for m in got(s, "merges", [])):
        print("ERROR: --at が最後のマージより前（apply が終わった時刻を渡す）")
        return 1
    s["applied_at"] = at
    if not __import__("runlog").record_after_done(d, s, "applied"):
        return 1  # runs.jsonl に書けなければ state も書かない（打ち直せば記録できる）
    state.save_state(d, s)
    return _print_applied(s)


def _print_applied(s):
    done_min, applied_min = (round((s[k] - s["created_at"]) / 60, 1) for k in ("done_at", "applied_at"))
    print(f"applied: done まで {done_min} 分、apply まで {applied_min} 分（spec を作ってから）")
    return 0


def cmd_qa(a):
    d = Path(a.dir)
    s = state.load_state(d)
    if s.get("phase") != "building":
        out.refuse(s, "qa は自走中（building）だけ受ける")
    f = Path(a.evidence)
    if not f.is_file() or f.stat().st_size == 0:
        sys.exit(f"証拠のファイルが無いか空: {f}")
    deployed = deploy_floor(d, s)
    deployed += [float(r["at"]) for r in got(s, "rolled_back", [])]
    if no_deploy(d):
        deployed += [float(m.get("at", 0)) for m in got(s, "merges", [])]
    if not deployed or f.stat().st_mtime <= max(deployed):
        sys.exit("証拠のファイルが、最後に終わったデプロイの待ち（デプロイの起動が「なし」なら最後のマージ）より後に"
                 "書かれていない。デプロイ（なしならマージ）の後に QA を回す")
    mtime = f.stat().st_mtime
    shown = stages.masked(d, str(f))
    if any(q.get("evidence") == shown and q.get("mtime") == mtime for q in got(s, "qa_runs", [])):
        print("qa: 記録済み")
        return 0
    s.setdefault("qa_runs", []).append({"evidence": shown, "mtime": mtime, "smoke": a.smoke, "at": time.time()})
    state.save_state(d, s)
    try:
        label = production_label(d, s) or "確かめていない"
    except UnreadableAwaits:  # 記録は済んだ。本番の状態だけが読めない
        label = UNREADABLE_PROD
    print(f"qa: 記録した。本番: {label}")
    return 0


def cmd_rolled_back(a):
    """spec の `- ロールバック:` がコマンドの宣言のとき、そのコマンドを打った出力つきで戻したことを記録する。
    宣言と違うコマンド・壊れる前の出力・承認の後に変えた spec は受けない。"""
    d = Path(a.dir)
    s = state.load_state(d)
    if s.get("phase") != "building":
        out.refuse(s, "rolled-back は自走中（building）だけ受ける")
    cmd = declared_rollback(d, s, a.reason)
    f = Path(a.evidence)
    require_command_output(f, cmd)
    mtime = fresh_evidence_mtime(d, s, f)
    s.setdefault("rolled_back", []).append({"reason": stages.masked(d, a.reason), "evidence": stages.masked(d, str(f)), "mtime": mtime, "at": time.time()})
    state.save_state(d, s)
    print("rolled-back: 記録した。smoke を確かめ直して overnight.py qa --smoke で記録する")
    return 0


def declared_rollback(d, s, reason):
    """承認した spec の `- ロールバック:` のコマンド。理由が空・spec が承認の後に変わった・revert の PR の宣言なら止める。"""
    if agent_cannot_rollback((d / "spec.md").read_text(encoding="utf-8")):
        sys.exit(REFUSE_ROLLBACK)
    if not reason.strip():
        sys.exit("--reason は空にできない")
    if building.sha(d) != s.get("spec_sha256"):
        sys.exit("spec.md が承認の後に変わっている。rolled-back は承認した宣言でだけ受ける")
    cmd = rollback_cmd((d / "spec.md").read_text(encoding="utf-8"))
    if cmd is None:
        sys.exit("spec の `- ロールバック:` が revert の PR なので、rolled-back は受けない。"
                 "overnight.py ready --rollback と merged --rollback で戻す")
    return cmd


def require_command_output(f, cmd):
    """証拠のファイル f に、宣言したコマンドの `$ <cmd>` の行と、その後の出力があるか。無ければ止める。"""
    lines = stages.read_head(f).splitlines() if f.is_file() else []
    at = [i for i, x in enumerate(lines) if x.startswith("$ ") and x[2:].strip() == cmd]
    if not any(any(y.strip() for y in lines[i + 1:]) for i in at):
        sys.exit(f"証拠のファイルに、宣言したコマンドの `$ {cmd}` の行とその出力が無い: {f}")


def rolled_back_already(d, s, f, mtime):
    """同じ証拠のファイルを同じ更新の時刻で、もう記録したか（state.json には伏せたパスを書くので、伏せた値で比べる）。"""
    return any(r.get("evidence") == stages.masked(d, str(f)) and r.get("mtime") == mtime for r in got(s, "rolled_back", []))


def fresh_evidence_mtime(d, s, f):
    """証拠のファイルの更新の時刻。最後のマージ・デプロイ・smoke の fail より後で、記録済みでないときだけ返し、でなければ止める。"""
    since = [float(m.get("at", 0)) for m in got(s, "merges", [])]
    since += deploy_floor(d, s)
    since += [float(q["at"]) for q in got(s, "qa_runs", []) if q.get("smoke") in ("fail", "unknown")]
    mtime = f.stat().st_mtime
    if mtime <= max(since, default=0) or rolled_back_already(d, s, f, mtime):
        sys.exit("証拠のファイルが、最後のマージ・デプロイ・smoke の fail より後に書かれていないか、記録済み。戻した後の出力で記録する")
    return mtime


def cmd_park(a):
    d = Path(a.dir)
    s = state.load_state(d)
    if s.get("phase") != "building":
        out.refuse(s, "park は自走中（building）だけ受ける")
    if not a.op.strip() or not a.reason.strip():
        sys.exit("--op と --reason は空にできない")
    if a.req and a.req not in stages.requirements((d / "spec.md").read_text(encoding="utf-8")):
        sys.exit(f"{a.req} は spec.md の要件に無い")
    n = len(got(s, "merges", []))
    op, reason = stages.masked(d, a.op), stages.masked(d, a.reason)  # state.json には伏せた値を書くので、記録済みの判定も伏せた op で比べる
    if any((p.get("kind"), p.get("op"), p.get("req"), p.get("merges", 0)) == (a.kind, op, a.req, n)
           for p in got(s, "parked", [])):
        print(f"parked: {op} は記録済み")
        return 0
    s.setdefault("parked", []).append({"kind": a.kind, "op": op, "reason": reason, "req": a.req, "merges": n,
                                       "at": time.time()})
    state.save_state(d, s)
    print(f"parked: {op}。止めずに残りを進める（この操作に頼る要件は qa.md で unverified（park: ...）にする）")
    return 0


def model_section(d):
    return stages.section((d / "spec.md").read_text(encoding="utf-8"), "モデル")


def fable_tried(s):
    """Fable で渡した後に、その要件の失敗が記録された要件（一番上を超えたとみなす）。"""
    fable = ladder.RUNGS["impl"]["fable"][0]
    fails = got(s, "fails", {})
    return {q for x in got(s, "dispatches", []) if x.get("agent") == fable for q in got(x, "reqs", [])
            if any(float(f["at"]) > float(x["at"]) for f in fails.get(q, []))}


def impl_name(d, s, tasks):
    """(実装役の名前, 渡す要件, 止める文)。止める文があれば渡さない。
    段は、タスクの全要件の梯子で決める（park の記録で要件を引かない）。一番上を超えた要件は、park に積むまで止め、積んだら渡さない。
    Fable は、Fable で渡した後にその要件の失敗が記録されたら一番上を超えたとみなす（通った要件の次の直しは止めない）。"""
    rows = task_rows(d)
    missing = [t for t in tasks if t not in rows]
    if missing:
        return None, [], f"{', '.join(missing)} は tasks.md に無い（読めない行も無いものとして扱う）"
    reqs = sorted({q for t in tasks for q in rows[t]})
    parked = {p.get("req") for p in parked_ops(d, s) if p.get("req")}
    tried = fable_tried(s)
    name, past = ladder.impl_agent(model_section(d), got(s, "raises", []), reqs, tried)
    waiting = [q for q in past if q and q not in parked]
    if waiting:
        return None, [], park_line(waiting)
    if name is None:
        return None, [], "このタスクの要件は全部、一番上を超えて park に積んである。渡すものが無い"
    return name, [q for q in reqs if q not in past], None


def park_line(reqs):
    return f"一番上の段でも通らない。{', '.join(reqs)} を park に積む（overnight.py park <dir> --kind other --req R<n> ...）"


def cmd_agent(a):
    """その役（とタスク）に今起動する agent の名前を出す。一番上を超えた要件なら park を言って 1 で終える。"""
    d = Path(a.dir)
    s = state.load_state(d)
    if a.role == "review":
        print(ladder.review_agent(model_section(d), got(s, "raises", []), got(s, "reviews", [])))
        return 0
    if not a.task:
        sys.exit("--role impl には --task T<n> が要る")
    name, _, stop = impl_name(d, s, a.task)
    if stop:
        print(stop)
        return 1
    print(name)
    return 0


def cmd_raise(a):
    """評価役の判定が決まらないときに、評価役の段を 1 つ上げる（実装役の段は review の巡で CLI が上げる）。"""
    d = Path(a.dir)
    if a.reason != ladder.REVIEW_REASON:
        sys.exit(f"--reason は「{ladder.REVIEW_REASON}」だけ（実装役の段は review の巡で自動で上がる）")
    s = state.load_state(d)
    raises = got(s, "raises", [])
    sec = model_section(d)
    before = ladder.review_agent(sec, raises, got(s, "reviews", []))
    raises = raises + [{"role": "review", "reason": a.reason, "at": time.time()}]
    after = ladder.review_agent(sec, raises, got(s, "reviews", []))
    raises[-1].update({"from": before, "to": after})
    s["raises"] = raises
    state.save_state(d, s)
    print(f"raise: {before}→{after}\n{after}")
    return 0


def cmd_lens(a):
    """評価役に差し込んだ観点ごとに、拾った指摘・実行で再現した数・直した数を残す（効かない観点を外すため）。"""
    d = Path(a.dir)
    s = state.load_state(d)
    if s.get("phase") != "building":
        out.refuse(s, "lens は自走中（building）だけ受ける")
    if not a.name.strip() or not 0 <= a.fixed <= a.reproduced <= a.found:
        sys.exit("--name は空にできず、0 ≤ fixed ≤ reproduced ≤ found にする")
    s.setdefault("lenses", []).append({"name": a.name, "found": a.found, "reproduced": a.reproduced, "fixed": a.fixed,
                                       "at": time.time()})
    state.save_state(d, s)
    print(f"lens: {a.name} を記録した")
    return 0


def cmd_notify(a):
    print(notify(Path(a.dir)))
    return 0


def cmd_report(a):
    print("\n".join(report(Path(a.dir))))
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="overnight.py")
    sub = p.add_subparsers(dest="cmd", required=True)
    w = sub.add_parser("await")
    w.add_argument("dir")
    w.add_argument("--kind", choices=("ci", "deploy", "review"), required=True)
    w.add_argument("--pr", type=int)
    w.add_argument("--workflow", action="append", default=[])
    w.add_argument("--interval", type=float, default=30)
    w.add_argument("--timeout-min", type=float)
    for name in ("ready", "merged"):
        x = sub.add_parser(name)
        x.add_argument("dir")
        x.add_argument("--pr", type=int, required=True)
        x.add_argument("--rollback", action="store_true")
        if name == "merged":
            x.add_argument("--reason")
    applied = sub.add_parser("applied")
    applied.add_argument("dir")
    applied.add_argument("--at", required=True)  # apply が終わった時刻（ISO 8601）
    q = sub.add_parser("qa")
    q.add_argument("dir")
    q.add_argument("--evidence", required=True)
    q.add_argument("--smoke", choices=SMOKE, required=True)
    k = sub.add_parser("park")
    k.add_argument("dir")
    k.add_argument("--kind", choices=PARK_KINDS, required=True)
    k.add_argument("--op", required=True)
    k.add_argument("--reason", required=True)
    k.add_argument("--req")
    for name in ("handoff", "dispatch"):
        h = sub.add_parser(name)
        h.add_argument("dir")
        h.add_argument("--task", action="append", required=True)
    sub.add_parser("report").add_argument("dir")
    sub.add_parser("notify").add_argument("dir")
    rb = sub.add_parser("rolled-back")
    rb.add_argument("dir")
    rb.add_argument("--evidence", required=True)
    rb.add_argument("--reason", required=True)
    g = sub.add_parser("agent")
    g.add_argument("dir")
    g.add_argument("--role", choices=tuple(ladder.RUNGS), required=True)
    g.add_argument("--task", action="append")
    g = sub.add_parser("raise")
    g.add_argument("dir")
    g.add_argument("--role", choices=("review",), required=True)
    g.add_argument("--reason", required=True)
    n = sub.add_parser("lens")
    n.add_argument("dir")
    n.add_argument("--name", required=True)
    for k in ("found", "reproduced", "fixed"):
        n.add_argument(f"--{k}", type=int, required=True)
    a = p.parse_args(argv)
    cmds = {"await": cmd_await, "ready": cmd_ready, "merged": cmd_merged, "applied": cmd_applied, "qa": cmd_qa, "park": cmd_park,
            "handoff": cmd_handoff, "dispatch": cmd_dispatch, "report": cmd_report, "lens": cmd_lens, "notify": cmd_notify, "rolled-back": cmd_rolled_back,
            "agent": cmd_agent, "raise": cmd_raise}
    return state.enter(cmds[a.cmd], a)  # spec.md の無い spec は全サブコマンドを既定で断る（autopilot.py の main と同じ入口）

if __name__ == "__main__":
    sys.exit(main())
