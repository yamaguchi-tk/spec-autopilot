"""範囲・デプロイ・本番・ロールバックの判定と、待ちの記録と予算（overnight.py から移した。Stop hook・status・lint・check・watch も読む）。"""
import os
import re
import subprocess
import time
from pathlib import Path

import carry
import playbooks
import stages
from stages import COMMENT_BLOCK, MAX_REWORKS, QA_ROW, repo_root, section

SCOPE_SECTION = "自走の範囲"
FULL, MERGE, PR = "マージ・デプロイ・QA まで", "マージまで", "PR まで"
SCOPES = (FULL, MERGE, PR)
SCOPE_KEYS = ("範囲", "QA の環境", "QA の書き込み先", "デプロイの起動", "デプロイの確かめ", "ロールバック", "AWS の profile")
REQUIRED_FOR_FULL = ("QA の環境", "QA の書き込み先", "デプロイの起動", "デプロイの確かめ", "ロールバック")  # 空なら ERROR
AUTO_DEPLOY = "マージで自動"
NO_DEPLOY = "なし（マージした commit で QA）"  # デプロイの workflow が無い repo: 最後のマージの記録を QA の起点にする
ROUND_KEYS = ("merges", "merged_at", "paused_at_merge", "parked", "qa_runs", "handoffs", "dispatches", "lenses",
              "rolled_back", "review_launches", "recheck")
OPTIONAL_KEYS = ("通知",)  # 無くてよい行（無ければ なし）
NOTIFY = ("デスクトップ", "Slack の DM", "なし")
PROFILE = re.compile(r"^[A-Za-z0-9_.-]+$")
SCOPE_ROW = re.compile(r"^- (" + "|".join(map(re.escape, SCOPE_KEYS + OPTIONAL_KEYS)) + r"):[ \t]*(.*?)[ \t]*$", re.M)
SMOKE = ("pass", "fail", "unknown")  # unknown は fail と同じに扱う
BROKEN, UNKNOWN, CONFIRMED, RESTORED = "壊れたまま", "分からない", "確かめた", "戻して確かめた"
PARK_KINDS = ("merge", "deploy", "qa", "ci", "other")
OK = ("pass", "success")  # 通ったものとして数える値（許可リスト。ほかは失敗）
SKIP = ("skipping", "skipped", "neutral")  # 走らなかったもの。これだけでは通ったとみなさない
PENDING = ("pending", "queued", "in_progress", "waiting", "requested", "expected")
FLAKE = re.compile(r"Error acquiring the state lock|PreconditionFailed|The runner has received a shutdown signal"
                   r"|lost communication with the server|The hosted runner encountered an error")
RUN_ID = re.compile(r"/actions/runs/(\d+)")
MAX_DEPLOY_FIXES = MAX_REWORKS  # デプロイの失敗を直す PR は作り直しと同じ回数まで。3 回目の失敗で積む（references/after-pr.md の 3）
DEFAULT_TIMEOUT = {"ci": 90, "deploy": 60, "review": 600}
GRACE_SEC = 300  # Stop hook が await を生きているとみなす、上限の後の余裕（最後の poll と後始末の分）
AWAIT_FILE, AWAITS_LOG = "await.json", "awaits.jsonl"


# --- 範囲（lint と check が読む） ---

def scope_rows(text):
    """自走の範囲の節の行を {キー: 値} で返す。節が無ければ None。"""
    body = section(text, SCOPE_SECTION)
    if body is None:
        return None
    return dict(SCOPE_ROW.findall(COMMENT_BLOCK.sub("", body)))


REVERT = "revert の PR をマージし、デプロイの完了を確かめる"
ROLLBACK_CMD = re.compile(r"^コマンド:[ \t]*(\S.*?)[ \t]*$")


HUMAN_ROLLBACK = re.compile(r"^手順:[ \t]*(\S.*?)[ \t]*$")
IAC = "iac"


def rollback_cmd(text):
    """spec の `- ロールバック:` がコマンドの宣言なら、そのコマンド。revert の PR（既定の文）か読めなければ None。"""
    m = ROLLBACK_CMD.match((scope_rows(text) or {}).get("ロールバック") or "")
    return m.group(1) if m else None


def human_rollback(text):
    """spec の `- ロールバック:` が `手順: <人が打つ戻し方>` なら、その手順の文。それ以外は None。"""
    m = HUMAN_ROLLBACK.match((scope_rows(text) or {}).get("ロールバック") or "")
    return m.group(1) if m else None


def iac_playbook(text):
    """「## 制約」の `- playbook:` の名前（`、` で分ける）に iac がある。コメントの中の行は数えない。"""
    body = COMMENT_BLOCK.sub("", section(text, "制約") or "")
    return any(n.strip() == IAC for row in playbooks.LINE.findall(body) for n in row.split("、"))


def agent_cannot_rollback(text):
    """agent が本番を戻したと記録してはいけない spec か（ロールバックが人の手順、または playbook に iac）。
    ready --rollback・merged --rollback・rolled-back・production_errors の戻しの文は、これだけで決める。"""
    return human_rollback(text) is not None or iac_playbook(text)


WORKFLOW_NAME = re.compile(r"^name:[ \t]*(.+?)[ \t]*(?:#.*)?$", re.M)  # 字下げの無い最上位の `name:` だけ


WORKFLOW_FILE = re.compile(r"\.ya?ml$")  # この名前を await はファイルとして照らす（overnight.py も、これを import して照らす）


def workflow_names(root):
    """repo の workflow の ({表示名: [ファイル名…]}, {ファイル名とパス})。表示名は gh の workflowName
    （`name:` の値。無ければ GitHub が付ける workflow のパス）。.github/workflows が無ければ None（GitHub の外の repo では照らさない）。"""
    w = Path(root) / ".github" / "workflows"
    if not w.is_dir():
        return None
    by_name, files = {}, set()
    for f in sorted([*w.glob("*.yml"), *w.glob("*.yaml")]):
        m = WORKFLOW_NAME.search(f.read_text(encoding="utf-8", errors="replace"))
        by_name.setdefault(m.group(1).strip("'\"") if m else f".github/workflows/{f.name}", []).append(f.name)
        files |= {f.name, f".github/workflows/{f.name}"}
    return by_name, files


def _deploy_name_error(n, by_name, files):
    """`- デプロイの確かめ:` の 1 つの名前の誤り（無ければ None）。await は .yml/.yaml で終わる名前をファイルの ID で、
    ほかの名前を gh の workflowName で照らす。前者はファイル名・パスだけで、後者は当たるファイルが 1 つのときだけ通す。"""
    head = f"自走の範囲の `- デプロイの確かめ:` の「{n}」は .github/workflows の"
    if WORKFLOW_FILE.search(n):
        return None if n in files else (head + "ファイル名にもパスにも当たらない"
                                         "（.yml/.yaml で終わる名前は await がファイルとして照らし、`name:` の値は照らさない）")
    hit = by_name.get(n, [])
    if len(hit) == 1:
        return None
    if hit:
        return (head + f" {len(hit)} つのファイル（{'・'.join(hit)}）の workflow の名前（`name:` の値）に当たる。"
                "await は表示名の同じ run を全部数えるので、ファイル名で書く")
    same_stem = sorted(f for fs in by_name.values() for f in fs if Path(f).stem == n)
    return (head + "どのファイル名にも workflow の名前（`name:` の値）にも当たらない"
            + (f"。ファイル名で書くなら {'・'.join(same_stem)}" if same_stem else ""))


def deploy_check_lint(text, root):
    """`- デプロイの確かめ:` の名前が、await で 1 つの workflow に決まるか。承認の後は spec を直せないので、
    決まらない名前は承認の前に止める（2026-11-26、ファイル名を書いて記録できなかった事例。#373・#374）。"""
    known = workflow_names(root) if root else None
    if not known:
        return []
    errors = (_deploy_name_error(n, *known) for n in deploy_workflows(text))
    return [e for e in errors if e]


# 値の形の検査: 行の名前 -> (誤りか, 誤りの文)。行があるときだけ、この順に見る
SHAPE_CHECKS = {
    "範囲": (lambda v: v not in SCOPES,
             lambda v: f"自走の範囲の `- 範囲:` は「{'」「'.join(SCOPES)}」のどれか（今は「{v}」）"),
    "通知": (lambda v: v not in NOTIFY,
             lambda v: f"自走の範囲の `- 通知:` は「{'」「'.join(NOTIFY)}」のどれか（今は「{v}」）"),
    "AWS の profile": (lambda v: v != "なし" and not PROFILE.match(v),
                       lambda v: f"自走の範囲の `- AWS の profile:` は profile の名前か「なし」（今は「{v}」）"),
    "ロールバック": (lambda v: bool(v) and v != REVERT and not ROLLBACK_CMD.match(v) and not HUMAN_ROLLBACK.match(v),
                     lambda v: f"自走の範囲の `- ロールバック:` は「{REVERT}」か「コマンド: <1 行のコマンド>」か「手順: <人が打つ戻し方>」のどれか（今は「{v}」）"),
    "デプロイの起動": (lambda v: bool(v) and v not in (AUTO_DEPLOY, NO_DEPLOY) and not ROLLBACK_CMD.match(v),
                 lambda v: f"自走の範囲の `- デプロイの起動:` は「{AUTO_DEPLOY}」か「コマンド: <1 行のコマンド>」か「{NO_DEPLOY}」のどれか（今は「{v}」）"),
}


def _shape_errors(rows):
    """範囲・通知・AWS の profile・ロールバック・デプロイの起動の値の形（SHAPE_CHECKS）と、起動が「なし」のときの確かめの空。"""
    errors = [SHAPE_CHECKS[k][1](rows[k]) for k in SHAPE_CHECKS if rows.get(k) is not None and SHAPE_CHECKS[k][0](rows[k])]
    if rows.get("デプロイの起動") == NO_DEPLOY and rows.get("デプロイの確かめ"):
        errors.append(f"デプロイの起動が「{NO_DEPLOY}」なので `- デプロイの確かめ:` は空にする（待つデプロイが無い）")
    return errors


def _row_errors(text, rows):
    """要る行が無い・同じ行が 2 本以上ある。"""
    errors = [f"自走の範囲に `- {k}:` の行が無い" for k in SCOPE_KEYS if k not in rows]
    keys = [k for k, _ in SCOPE_ROW.findall(COMMENT_BLOCK.sub("", section(text, SCOPE_SECTION)))]
    return errors + [f"自走の範囲に `- {k}:` が 2 本以上ある（1 本にする）" for k in dict.fromkeys(keys) if keys.count(k) > 1]


def _full_errors(text, rows, deployed, root):
    """範囲が「マージ・デプロイ・QA まで」のときの、要る行の空と、デプロイの確かめの名前。
    デプロイ後の要件が無ければ、マージ後の QA のループを通らない。マージで起きるデプロイの失敗は拾うので、起動と確かめは要る。"""
    start = rows.get("デプロイの起動")
    need = REQUIRED_FOR_FULL if deployed else ("QA の書き込み先", "デプロイの起動") + (
        () if start and ROLLBACK_CMD.match(start) else ("デプロイの確かめ",))
    if start == NO_DEPLOY:
        need = tuple(k for k in need if k != "デプロイの確かめ")
    errors = [f"範囲が「{FULL}」なので `- {k}:` を書く" for k in need if k in rows and not rows[k]]
    return errors + deploy_check_lint(text, root)


def _scope_needs(text, rows, root):
    """範囲ごとに要るもの。(errors, warnings)。"""
    scope, start = rows.get("範囲"), rows.get("デプロイの起動")
    deployed = stages.deployed_reqs(text)
    if scope in (PR, MERGE):  # 夜の間に届かないデプロイ後の要件は、承認のときに人が見る
        return [f"範囲が「{scope}」なので、デプロイ後の {r} は夜の間に確かめられない。"
                f"`- unverified の承認: {r}（<理由>）` を書くか、範囲を「{FULL}」にする"
                for r in deployed if not stages.approved(text, r)], []
    if scope != FULL:
        return [], []
    warnings = []
    if deployed and start and ROLLBACK_CMD.match(start):
        warnings.append(f"デプロイの起動が「{AUTO_DEPLOY}」でない（{start}）。夜の間に agent がこのコマンドを打つ。"
                        "global の規則が 1 操作ごとの確認を求める形なら、その起動は park になる。承認の前に人に示す")
    return _full_errors(text, rows, deployed, root), warnings


def scope_lint(text, root=None):
    """(errors, warnings)。root は spec の repo の root（workflow の名前を照らす。None なら照らさない）。"""
    rows = scope_rows(text)
    if rows is None:
        return [f"spec.md に「## {SCOPE_SECTION}」の節が無い（{'・'.join(SCOPE_KEYS)} の 6 行）"], []
    errors, warnings = _scope_needs(text, rows, root)
    return _row_errors(text, rows) + _shape_errors(rows) + _iac_errors(text, rows) + errors, warnings


def _iac_errors(text, rows):
    """playbook が iac で範囲がマージ以上なら、ロールバックは人が打つ手順にする（agent は IaC の本番を戻さない。Issue #291）。"""
    value = rows.get("ロールバック")
    if rows.get("範囲") not in (FULL, MERGE) or value is None or HUMAN_ROLLBACK.match(value) or not iac_playbook(text):
        return []
    return [f"playbook が {IAC} で範囲が「{rows['範囲']}」なので、`- ロールバック:` は「手順: <人が打つ戻し方>」にする"
            f"（agent は IaC の本番を戻さず、人が spec の手順で戻す。今は「{value}」）"]


def scope_of(d):
    """範囲の値。節の無い旧い spec は PR まで（今までの完了条件）として扱う。"""
    rows = scope_rows((d / "spec.md").read_text(encoding="utf-8"))
    return PR if rows is None else rows.get("範囲")


def head(root):
    out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True)
    return out.stdout.strip() if out.returncode == 0 else None


def contains(root, ancestor, tip):
    """ancestor が tip に含まれる。読めなければ False。"""
    if not ancestor or not tip:
        return False
    return subprocess.run(["git", "merge-base", "--is-ancestor", ancestor, tip], cwd=root,
                          capture_output=True).returncode == 0


def current_branch(root):
    """worktree の今のブランチの名前。detached HEAD・読めないときは None。"""
    out = subprocess.run(["git", "symbolic-ref", "--short", "-q", "HEAD"], cwd=root, capture_output=True, text=True)
    return out.stdout.strip() or None if out.returncode == 0 else None


def stacked_head(d, s):
    """同じ worktree で別のブランチに進んだ後の、spec の PR の head の commit。そうでなければ None（今の HEAD で判定する）。
    PR の記録は、最後のマージの記録、無ければ最後の CI の待ちの記録。その記録の後に dispatch か、記録した PR の head に含まれない tip の handoff が
    あるとき（マージの後の直し）も None。記録に PR の head のブランチが無い（この判定の前に書いた記録）、
    今のブランチが同じ、detached HEAD のときも None。gh は呼ばず、state・待ちの記録・git だけを読む（Stop hook の予算の中で判定が出る）。"""
    merges = s.get("merges") or []
    if merges:
        record = merges[-1]
        sha = record.get("head")
    else:
        ci = [r for r in awaits(d, s, strict=False) if r.get("kind") == "ci"]  # 読めない行は飛ばす（今の HEAD での判定は、断る側にしか倒れない）
        record = ci[-1] if ci else {}
        sha = record.get("sha")
    root = repo_root(d)
    branch, now = record.get("head_branch"), current_branch(root)
    if not (sha and branch and now and now != branch):
        return None
    since = float(record.get("at") or 0)
    if [x for x in s.get("dispatches") or [] if float(x.get("at") or 0) > since] or \
            [h for h in s.get("handoffs") or [] if float(h.get("at") or 0) > since and not contains(root, h.get("tip"), sha)]:
        return None  # PR の記録の後に、この spec の直しを渡した（マージの後の直しを新しいブランチで作った形）。PR の head ではなく今の HEAD の直しを判定する
    return sha


def stacked_prefix(root, reviewed, pr_head, now):
    """stacked PR の前の PR の判定: PR の head が今の HEAD（now）の祖先で、今の HEAD と最後のレビューの違いがテスト・文書だけ（同じも含む）。
    gh は呼ばず、評価役の sha が今の HEAD の祖先かは問わない（塊ごとの commit に組み直した列は、tree の比べで通る）。"""
    return bool(reviewed and pr_head and now and contains(root, pr_head, now)
                and (reviewed == now or stages.only_tests_and_docs(root, reviewed, now)))


def pr_paths(v):
    """gh pr view の files・changedFiles の全部を読めたときの、PR が変えたパスの列。読めなければ None（gh は 100 件で切る）。"""
    files, total = v.get("files"), v.get("changedFiles")
    if not isinstance(files, list) or not all(isinstance(f, dict) and isinstance(f.get("path"), str) for f in files) \
            or not isinstance(total, int) or len(files) < total:
        return None
    return [f["path"] for f in files]


def prefix_code_error(root, pr_head, now, v):
    """前の PR が変えた code のファイルの中身が、PR の head と今の HEAD で同じか。違う・比べられない・全部を読めないなら断る文、同じなら None。
    git に渡すのは sha と `--` の後のパスだけで、PR のファイル名は pathspec の魔法を読ませない（--literal-pathspecs）。"""
    paths = pr_paths(v)
    if paths is None:
        return "前の PR が変えたファイルの全部を読めない（gh は 100 件で切る）ので、後の commit が前の PR のコードを変えていないと言えない"
    code = [p for p in paths if stages.is_code(p)]
    if not code:
        return None
    cmp = stages.try_git(root, ["--literal-pathspecs", "diff", "--quiet", *stages.GATE_DIFF, pr_head, now, "--", *code])
    if cmp is None or cmp.returncode not in (0, 1):
        return "前の PR の code のファイルを今の HEAD と比べられない"
    if cmp.returncode == 1:
        return "前の PR が変えた code のファイルが、後の commit で変わっている: " + ", ".join(code[:5]) + (f" ほか {len(code) - 5} 件" if len(code) > 5 else "")
    return None


def parked_merge(d, s):
    """マージの段を積んだ記録があるか: done より前のマージの数で積んだ park の merge（要件を名指ししない）か、done より前に記録した最後のマージより後の、上限を過ぎた承認の待ち（exempt_kinds が merge を免除する経路）。
    done の後のマージは時刻の基準にしない（2 本目の merged を通す）。"""
    done_at = s.get("done_at")
    done_at = float(done_at) if isinstance(done_at, (int, float)) and not isinstance(done_at, bool) else float("inf")
    before = [m for m in s.get("merges") or [] if isinstance(m, dict) and float(m.get("at", 0)) < done_at]
    since = max((float(m.get("at", 0)) for m in before), default=0)
    return any(isinstance(p, dict) and p.get("kind") == "merge" and not p.get("req") and p.get("merges", 0) == len(before) for p in s.get("parked") or []) \
        or any(a.get("kind") == "review" and a["at"] > since for a in carry.this_round_timeouts(awaits(d, s, strict=False), s))


def _merge_confirmed(root, s, merges, stacked=False):
    """最後のマージが今の HEAD を含む（持ち越した spec は、置き場の中だけの差も含む）。
    stacked（今のブランチが記録した PR の head のブランチと違う）なら、最後のマージの head が最後のレビューと同じか、違いがテスト・文書だけ。"""
    if not merges:
        return False
    if stacked:
        reviewed = ((s.get("reviews") or [{}])[-1] or {}).get("sha")
        last = merges[-1].get("head")
        return bool(reviewed and last and (reviewed == last or stages.only_tests_and_docs(root, reviewed, last)))
    return bool(contains(root, head(root), merges[-1].get("head")) or carry.holds_head(root, s, merges[-1].get("head")))


def _smoke_missing(d, s, late):
    """この夜にデプロイが落ちたのに、最後に落ちた後の smoke を記録していない（デプロイ後の要件が無い spec だけ）。"""
    if not deploy_stage(d) or late or deploy_smoke(d, s) != (True, None):
        return []
    return ["この夜にデプロイが落ちたのに、最後に落ちた後の smoke を記録していない（spec の変えない挙動を本番で確かめて "
            "overnight.py qa <dir> --evidence <file> --smoke <pass|fail|unknown>。fail でも戻さずに積む）"]


def _deploy_errors(d, s, errors, parked, late):
    """scope_errors の後半: デプロイの待ちと、デプロイの後の QA の記録。errors は前半までの誤り。
    smoke の記録は、元の評価の順（どの枝より先）に 1 度だけ読む（壊れた記録は、どの枝でも例外になる）。"""
    if not deploy_stage(d):
        return errors
    smoke = _smoke_missing(d, s, late)
    if len(errors) > len(production_errors(d, s)):  # マージの確かめの誤りを足した
        return errors
    if "deploy" in parked:
        return errors + smoke
    return _after_deploy_errors(d, s, errors, parked, None if late else smoke)


def _after_deploy_errors(d, s, errors, parked, smoke):
    """デプロイの失敗の上限・最後のマージのデプロイの成功・デプロイの後の QA の記録。
    smoke はデプロイ後の要件が無い spec の smoke の誤り（要件が有れば None）。"""
    deployed = deploys_of_last_merge(d, s)
    if not deployed and deploy_exhausted(d, s):
        return errors + [f"デプロイの失敗を直す PR が {MAX_DEPLOY_FIXES} 回とも通らなかった（上限）。直しを続けずに "
                         "overnight.py park --kind deploy（--reason に、main にデプロイされていない変更が残ることを書く）"]
    if not deployed:  # デプロイ後の要件が無い spec も、デプロイの失敗を拾うために待つ
        return errors + ["範囲がデプロイを含むのに、最後のマージの commit のデプロイの成功を確かめていない"
                         "（overnight.py await <dir> --kind deploy。落ちたら references/after-pr.md の 3。"
                         "できないなら overnight.py park --kind deploy）"]
    if smoke is not None:
        return errors + smoke
    if "qa" not in parked and not [q for q in s.get("qa_runs") or [] if float(q["at"]) > max(deployed)]:
        errors.append("デプロイの後の実環境の QA を記録していない（QA を回して qa.md を書き直し、"
                      "overnight.py qa <dir> --evidence <file>。できないなら overnight.py park --kind qa）")
    return errors


def scope_errors(d, s):
    """範囲がマージ以上の spec の完了条件（check が読む。gh は呼ばず、state と git と待ちの記録だけを読む）。"""
    scope = scope_of(d)
    if scope not in (FULL, MERGE):
        return []
    root, parked = repo_root(d), exempt_kinds(d, s)
    errors = production_errors(d, s)
    if "merge" not in parked and not _merge_confirmed(root, s, s.get("merges") or [], stacked_head(d, s) is not None):
        errors.append("範囲がマージを含むのに、今の HEAD を含むマージを確かめていない（references/after-pr.md。"
                      "マージしたら overnight.py merged <dir> --pr <n>、できないなら overnight.py park --kind merge）")
    if no_deploy(d):  # 待つデプロイが無い。マージの後の QA の記録は production_errors（smoke）と stage_errors（証拠の commit）が見る
        return errors
    late = stages.deployed_reqs((d / "spec.md").read_text(encoding="utf-8"))
    return _deploy_errors(d, s, errors, parked, late)


def no_deploy(d):
    """範囲が「マージ・デプロイ・QA まで」で、デプロイの起動が「なし（マージした commit で QA）」か。

    範囲: デプロイの workflow が無い repo で、最後のマージの記録（merged の時刻と commit）をデプロイの成功の代わりに QA の起点にする
    想定する脅威: 事故（agent がデプロイを待たずに QA を記録する・マージの前の証拠で通す）。敵対的な agent が state.json を書き換えることは防がない
    やらないこと: マージした commit を実際に checkout して QA したかの機械の確かめ（証拠の頭の `- commit:` を stages.check が見るだけ）"""
    text = (d / "spec.md").read_text(encoding="utf-8")
    return scope_of(d) == FULL and (scope_rows(text) or {}).get("デプロイの起動") == NO_DEPLOY


def qa_origins(d, s):
    """最後のマージの QA の起点の時刻。デプロイの起動が「なし」なら最後のマージの記録、ほかはそのマージの commit のデプロイの成功。"""
    merges = s.get("merges") or []
    if no_deploy(d):
        return [float(merges[-1].get("at", 0))] if merges else []
    return deploys_of_last_merge(d, s)


def deploy_stage(d):
    """デプロイの段を通るか: 範囲が「マージ・デプロイ・QA まで」で、デプロイ後の要件があるか、起動がコマンドの宣言でない
    （マージで本番が変わる。読めない値もこちら）。コマンドで起動しデプロイ後の要件が無い spec は、夜の間にデプロイを起こさない。"""
    text = (d / "spec.md").read_text(encoding="utf-8")
    if scope_of(d) != FULL or no_deploy(d):
        return False
    return bool(stages.deployed_reqs(text)) or not ROLLBACK_CMD.match((scope_rows(text) or {}).get("デプロイの起動") or "")


RECORDS_PATHS = ("docs/specs/", "docs/adr/")  # 記録だけのマージと読む置き場（広げない）


def records_only(v):
    """gh pr view --json files,changedFiles の答えが、変えたファイル全部が RECORDS_PATHS の下で、移動（RENAMED）を含まず、
    files が欠けていない（changedFiles と同じ数）か。確かめられなければ False（普通のマージ）。"""
    files, n = v.get("files"), v.get("changedFiles")
    if not isinstance(files, list) or not files or isinstance(n, bool) or n != len(files):
        return False
    return all(isinstance(f, dict) and isinstance(f.get("path"), str) and f["path"].startswith(RECORDS_PATHS)
               and ".." not in f["path"].split("/") and f.get("changeType") not in (None, "RENAMED") for f in files)


def deploy_position(s, upto):
    """先頭から upto 個のマージの中で、デプロイの確かめが数える最後のマージの位置（1 から）。記録だけでない最後のマージ。
    全部記録だけなら upto 個目。マージが無ければ 0。"""
    merges = (s.get("merges") or [])[:upto]
    return next((n for n in range(len(merges), 0, -1) if not merges[n - 1].get("records_only")), len(merges))


def last_deploy_position(s):
    """デプロイの確かめが数える最後のマージの位置（1 から）。記録だけでない最後のマージ。全部記録だけなら最後のマージ。マージが無ければ 0。"""
    return deploy_position(s, len(s.get("merges") or []))


def last_deploy_merge(s):
    """デプロイの確かめが数える最後のマージの記録（無ければ None）。"""
    n = last_deploy_position(s)
    return s["merges"][n - 1] if n else None


def deploy_parked(s):
    """デプロイの確かめが数える最後のマージの後に、要件を名指ししない deploy の park を積んだか。"""
    n = last_deploy_position(s)
    return any(p.get("kind") == "deploy" and not p.get("req") and p.get("merges", 0) >= n for p in s.get("parked") or [])


def failed_deploys(d, s):
    """最後のデプロイの success の後に、デプロイが failure になったマージの数（マージの順。sha ごとに最後の結果を採る）。
    success だけが 0 に戻す。flake・error・timeout・記録の無いマージは数えず、0 にも戻さない。"""
    last = {}
    for a in awaits(d, s):
        if a.get("kind") == "deploy" and a.get("result") in ("success", "failure"):
            last[a.get("sha")] = a["result"]
    n = 0
    for m in s.get("merges") or []:
        result = last.get(m.get("sha"))
        n = 0 if result == "success" else n + 1 if result == "failure" else n
    return n


def deploy_exhausted(d, s):
    """デプロイの失敗の直しが上限に当たった（ready が次の直しを拒み、check が積むよう言う。止める側が読む唯一の述語）。"""
    return failed_deploys(d, s) > MAX_DEPLOY_FIXES


def deploy_smoke(d, s):
    """この夜のマージのデプロイが 1 度でも落ちたか（failure の記録。後で直して成功しても数える）と、
    最後に落ちた後の smoke の値（無ければ None）。"""
    shas = {m.get("sha") for m in s.get("merges") or [] if m.get("sha")}
    failed = [a["at"] for a in awaits(d, s) if a.get("kind") == "deploy" and a.get("sha") in shas and a.get("result") == "failure"]
    if not failed:
        return False, None
    smokes = [(float(q["at"]), q["smoke"]) for q in s.get("qa_runs") or [] if "smoke" in q and float(q["at"]) > max(failed)]
    return True, max(smokes)[1] if smokes else None


def deploy_view(d, s):
    """デプロイ後の要件が無い spec の朝の報告の「本番:」の値（production() が None のとき）。
    積んだことを「デプロイが起きなかった」と読むのは、起動がコマンドのときだけ（マージで自動なら、落ちて積んだ）。
    最後の success の記録が、spec に並べた workflow を全部「起動しなかった」としていれば、その旨を返す。"""
    last = last_deploy_merge(s)
    by_command = bool(ROLLBACK_CMD.match((scope_rows((d / "spec.md").read_text(encoding="utf-8")) or {}).get("デプロイの起動") or ""))
    if not deploy_stage(d) or not last or (by_command and deploy_parked(s)):
        return None
    sha = last.get("sha")
    records = [a for a in awaits(d, s) if a.get("kind") == "deploy" and a.get("sha") == sha]
    results = [a.get("result") for a in records]
    failed, smoke = deploy_smoke(d, s)
    successes = [a for a in records if a.get("result") == "success"]
    gone = set(successes[-1].get("not_started") or []) if successes else set()
    if gone and gone >= set(deploy_workflows((d / "spec.md").read_text(encoding="utf-8"))):
        return "デプロイは起動しなかった（この commit の run が無い）"  # 待ちの記録の not_started の欄で読む（detail の文は読まない）
    if "success" in results:
        return "デプロイした（" + (f"落ちた後の smoke: {smoke or '記録なし'}）" if failed else "本番の中身は確かめていない）")
    if "failure" in results:
        return f"デプロイが失敗したまま（{(sha or '')[:8]}。" + (f"smoke: {smoke}）" if smoke else "本番の中身は確かめていない）")
    return "デプロイを確かめていない"


def deploy_workflows(text):
    """spec の `- デプロイの確かめ:` に `、` で並べた、デプロイの成功・失敗を決める workflow の名前。"""
    return [w.strip() for w in ((scope_rows(text) or {}).get("デプロイの確かめ") or "").split("、") if w.strip()]


def deploys_of_last_merge(d, s):
    """記録だけでない最後のマージ（last_deploy_merge）の commit のデプロイの成功の時刻。"""
    last = last_deploy_merge(s)
    if not last:
        return []
    return [a["at"] for a in awaits(d, s) if a.get("kind") == "deploy" and a.get("result") == "success"
            and a.get("sha") == last.get("sha")]


def stage_errors(d, s, rows, stage="all"):
    """段ごとの証拠の要求（stages.check）を、検査の時点・積んだ要件・最後のマージとそのデプロイの時刻で当てる。"""
    parked = {p.get("req") for p in parked_ops(d, s) if p.get("req")}
    deployed = qa_origins(d, s)
    merges = s.get("merges") or []
    last = last_deploy_merge(s) if deploy_stage(d) else merges[-1] if merges else None  # デプロイの段が無い spec（no_deploy を含む）は最後のマージのまま
    errors = stages.check(d, rows, parked, max(deployed) if deployed else None, stage,
                          last.get("sha") if last else None, s.get("reviews") or [], s.get("approved_at"), no_deploy(d))
    if going_back(s):
        late = stages.deployed_reqs((d / "spec.md").read_text(encoding="utf-8"))
        errors += [f"{rid} は段がデプロイ後で、本番は spec のマージを戻した後なので pass にしない（unverified にして park で積む）"
                   for rid, (result, _) in rows.items() if result == "pass" and rid in late]
    return errors


def going_back(s):
    """最後に本番の中身を変えた記録（マージ・コマンドでの戻し）が戻しか。戻す PR のマージは、デプロイの前でも戻しの側に数える。記録だけのマージは数えない。"""
    changes = [(float(m.get("at", 0)), bool(m.get("rollback"))) for m in s.get("merges") or [] if not _records_only(m)]
    changes += [(float(r.get("at", 0)), True) for r in s.get("rolled_back") or []]
    return bool(changes) and max(changes)[1]


def _deploy_parks(s):
    """要件を名指ししない deploy の park（最後のマージの後の、デプロイを待たずに積んだもの）。"""
    return [p for p in s.get("parked") or [] if p.get("kind") == "deploy" and not p.get("req")]


def _records_only(m):
    """本番の中身を変えていない記録だけのマージ（戻すマージは、記録だけに見えても数える）。"""
    return bool(m.get("records_only")) and not m.get("rollback")


def _merge_events(s, text):
    """マージの記録。デプロイの起動がコマンドの spec は、デプロイを待たずに積んだ後のマージ（戻すマージを除く）を、本番を変えていないので数えない。
    記録だけのマージも数えない。"""
    by_command = bool(ROLLBACK_CMD.match((scope_rows(text) or {}).get("デプロイの起動") or ""))
    parked = {deploy_position(s, p.get("merges", 0)) for p in _deploy_parks(s)}  # park が指すのは、積んだ時点の記録だけでない最後のマージ
    return [(float(m.get("at", 0)), "merge", m) for n, m in enumerate(s.get("merges") or [], 1)
            if (not (by_command and n in parked) or m.get("rollback")) and not _records_only(m)]


def _change_events(d, s, text, at_of):
    """本番の中身を変える記録: マージ・デプロイの終わり・コマンドでの戻し。"""
    events = _merge_events(s, text)
    events += [(a["at"], "deploy", a) for a in awaits(d, s) if a.get("kind") == "deploy" and a.get("sha") in at_of]
    return events + [(float(r["at"]), "rolled", r) for r in s.get("rolled_back") or []]


def _check_events(s):
    """本番を確かめる記録: 戻さずに積んだ deploy の park と smoke。"""
    merges = s.get("merges") or []
    events = [(float(p["at"]), "parked", merges[deploy_position(s, p["merges"]) - 1]) for p in _deploy_parks(s)
              if 0 < p.get("merges", 0) <= len(merges) and "at" in p]
    return events + [(float(q["at"]), "smoke", q.get("smoke")) for q in s.get("qa_runs") or [] if "smoke" in q]


def _production_events(d, s, text, at_of):
    """本番の状態を動かす記録を、時刻の順に並べる（時刻は安定な sort の鍵で、同じ時刻は merge・deploy・rolled・parked・smoke の順）。
    マージ・デプロイの終わり・コマンドでの戻しが 1 つも無ければ空（parked・smoke だけでは状態を持たない）。"""
    events = _change_events(d, s, text, at_of)
    return sorted(events + _check_events(s), key=lambda e: e[0]) if events else []


# 種類ごとの状態の移り方。st は {state, broken_at, deployed, ended（shaごとの、その時点までの最後のデプロイの結果）, at_of, live}
def _on_merge(st, at, v):
    st["deployed"] = st["live"]
    if st["state"] != BROKEN or st["live"]:  # デプロイが無ければ、壊れた後のマージがデプロイの成功の代わり
        st["state"] = UNKNOWN


def _on_deploy(st, at, v):
    st["ended"][v.get("sha")] = v.get("result")
    if st["state"] == BROKEN and (st["at_of"][v.get("sha")] <= st["broken_at"] or v.get("result") != "success"):
        return  # 壊れる前のマージのデプロイ（やり直しを含む）と、成功しなかったデプロイでは抜けない
    st["state"], st["deployed"] = UNKNOWN, v.get("result") == "success"


def _on_parked(st, at, v):
    if st["state"] == UNKNOWN and st["ended"].get(v.get("sha")) == "failure" and not v.get("rollback"):
        st["deployed"] = True  # 戻さずに積んだ: 届いた分の本番を smoke で確かめる


def _on_rolled(st, at, v):
    st["state"], st["deployed"] = UNKNOWN, True


def _on_smoke(st, at, v):
    if st["state"] is None:
        return
    if v != "pass":
        st["state"], st["broken_at"] = BROKEN, at
    elif st["state"] != BROKEN and st["deployed"]:
        st["state"] = CONFIRMED


PRODUCTION_STEPS = {"merge": _on_merge, "deploy": _on_deploy, "parked": _on_parked, "rolled": _on_rolled, "smoke": _on_smoke}


def production(d, s):
    """本番の状態。デプロイ後の要件がある「マージ・デプロイ・QA まで」の spec だけ導く（ほかは None）。
    マージ・デプロイの終わり・コマンドでの戻し・smoke を時刻の順に 1 回読む（後から消えない印は持たない）。
    - マージ: 確かめはやり直し（分からない）。壊れたままは抜けない。ただし、デプロイの起動が `コマンド: <cmd>` の spec で、
      そのマージの後（次のマージの前）に要件を名指ししない deploy の park を積んだ前へ進めるマージは、本番を変えていないので数えない。
      起動がそれ以外の値（読めない値・注釈つきの「マージで自動」を含む）なら、マージで本番が変わるものとして数える。
      戻すマージは、起動の種類によらず数える（前の smoke の pass を、戻した本番の確かめに数えないため）。
    - デプロイの終わり: 成功のときだけ、次の smoke の pass を確かめたにする。壊れたままを抜けるのは、壊れた後のマージのデプロイの成功だけ。
    - デプロイの失敗を戻さずに積んだ（最後のマージのデプロイが failure で終わった後の、要件を名指ししない deploy の park。
      戻すマージを除く）: 届いた分の本番を、次の smoke の pass で確かめたにする。壊れたままは抜けない。
    - コマンドでの戻し: 分からない（戻した本番として smoke を待つ）。
    - smoke の fail・unknown: 壊れたまま。
    - デプロイの起動が「なし（マージした commit で QA）」（no_deploy）: デプロイは無く、マージした commit がそのまま確かめる相手。
      マージは成功したデプロイと同じに扱い（次の smoke の pass で確かめたにする）、壊れたままも壊れた後のマージで抜ける。
    確かめたは、最後に中身を変えた記録が戻し（going_back）なら戻して確かめた。この夜に何も無ければ None。"""
    text = (d / "spec.md").read_text(encoding="utf-8")
    if scope_of(d) != FULL or not stages.deployed_reqs(text):
        return None
    at_of = {m.get("sha"): float(m.get("at", 0)) for m in s.get("merges") or [] if m.get("sha")}
    st = {"state": None, "broken_at": None, "deployed": False, "ended": {}, "at_of": at_of, "live": no_deploy(d)}  # live: デプロイが無ければ、マージした commit がそのまま確かめる相手
    for at, kind, v in _production_events(d, s, text, at_of):
        PRODUCTION_STEPS[kind](st, at, v)
    return RESTORED if st["state"] == CONFIRMED and going_back(s) else st["state"]


def production_label(d, s):
    """朝の報告・通知・qa の表示の「本番:」の値。デプロイが無いと宣言した spec は、確かめた相手がマージした commit だと添える
    （宣言が誤りでもマージで本番にデプロイされる repo なら、本番そのものは見ていない。人が朝に宣言を読み直せるように）。"""
    prod = production(d, s)
    return f"{prod}（マージした commit。デプロイは無いと宣言）" if prod and no_deploy(d) else prod


def production_errors(d, s, done=True):
    """本番を壊れたまま・確かめないまま朝にしない。止める側（check・Stop hook・ready・block・wait）が読む唯一の述語。
    done=False（ready・block・wait の門）は、壊れたまま・戻した後の未確認・予算を過ぎた未確認・直せないデプロイ後の要件だけを言う。
    done=True（check・Stop hook）は、確かめていない本番も言う。"""
    text = (d / "spec.md").read_text(encoding="utf-8")
    cmd = rollback_cmd(text)
    rollback = (f"spec の `- ロールバック:` の `{cmd}` を打ち、`$ {cmd}` の行と出力を overnight.py rolled-back で記録する" if cmd else
                "spec のマージを戻す revert の PR を出し、overnight.py ready --rollback と merged --rollback で記録する"
                "（戻す PR が通らなければ block --no-rollback で人に示す）")
    human = agent_cannot_rollback(text)
    if human:  # agent は戻さない。spec の手順を block --no-rollback に写して人に渡す
        steps = human_rollback(text)
        rollback = ("戻さずに、" + (f"spec の手順（{steps}）を " if steps else "") + "`block --no-rollback` の理由に写して人に渡す")

    def go(lead):  # 戻しを求める文の頭。戻しを断る spec は「戻さずに」の文に替える
        return f"{lead}、{rollback}" if human else f"{lead}ロールバック: {rollback}"
    try:
        prod = production(d, s)
    except UnreadableAwaits as e:  # 本番を確かめられない。止める側に倒し、マージの後なら先に戻させ、block で人に渡せるようにする
        if not s.get("merges") or going_back(s):
            return [f"{e}。本番を確かめられないので、block --no-rollback で理由を書いて人に示す（戻した後で smoke を回せるなら、先に qa --smoke で記録する）"]
        return [f"{e}。本番を確かめられないので、{go('直しより先に')}"]
    if prod is None:
        return []
    wait = "マージした commit で、" if no_deploy(d) else "デプロイを待ち、"
    if prod == BROKEN:
        return [f"本番が壊れたまま（smoke の fail・unknown）。{go('直しより先に')}"]
    if going_back(s):  # 戻した本番は、確かめれば開ける。確かめていなければ待つ
        return [] if prod == RESTORED else [
            f"ロールバックの後の本番を smoke で確かめていない（{wait}smoke を overnight.py qa --smoke で記録する。"
            "戻しても壊れたままなら block --no-rollback で人に示す）"]
    late = stage_failures(d, s)
    if late:
        return [f"デプロイ後の {'、'.join(late)} が作り直しを {MAX_REWORKS} 回しても通らないか、マージ後の予算を過ぎた。"
                f"{go('直しを続けずに')}"]
    if prod == UNKNOWN:
        elapsed, budget, label = budget_view(d, s)
        if label == "マージ後" and elapsed > budget:
            return [f"マージ後の予算 {budget:.0f} 分を過ぎたのに、本番を smoke で確かめていない。{go('直しを続けずに')}"]
        if done:
            return [f"本番を smoke で確かめていない（{wait}spec の変えない挙動を本番で確かめて overnight.py qa --smoke で"
                    f"記録する。確かめられなければ --smoke unknown を{go('記録して')}）"]
    return []


def stage_failures(d, s):
    """マージの後に、作り直しが尽きたか、マージ後の予算を過ぎて pass でないデプロイ後の要件。"""
    if not s.get("merges") or s.get("merged_at") is None:
        return []
    text = (d / "spec.md").read_text(encoding="utf-8")
    rows = {}
    qa = d / "qa.md"
    for line in COMMENT_BLOCK.sub("", qa.read_text(encoding="utf-8") if qa.exists() else "").splitlines():  # コメントの中の行は数えない
        m = QA_ROW.match(line)
        if m:
            rows[m.group(1)] = m.group(2)
    elapsed, budget, label = budget_view(d, s)
    over = label == "マージ後" and elapsed > budget
    return [r for r in stages.deployed_reqs(text) if rows.get(r) == "fail"
            and (over or len((s.get("reworks") or {}).get(r, [])) >= MAX_REWORKS)]


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True).stdout.strip()


def rollback_error(root, s, head, base):
    """head が、base の上で、この夜の spec のマージ（戻したものを除く）の変更をちょうど戻したものか。誤りの文か None。
    spec の変更は、各マージの PR の head とその分岐点の差分（squash・rebase・merge commit を問わない）。
    base に当て、できた tree が head の tree と同じかで決める（ほかの変更を混ぜた PR は通らない）。"""
    spec = [m for m in s.get("merges") or [] if not m.get("rollback")]
    if not spec or not head or not base or not all(m.get("sha") and m.get("head") for m in spec):
        return "戻す相手の spec のマージ、または戻す PR の head・base の記録が無い"
    import tempfile
    env = {**os.environ, "GIT_INDEX_FILE": tempfile.mktemp(prefix="autopilot-rollback-")}
    try:
        fork = git(root, "merge-base", head, base)
        subprocess.run(["git", "read-tree", fork], cwd=root, env=env, check=True, capture_output=True)
        for m in reversed(spec):
            start = git(root, "merge-base", m["head"], f"{m['sha']}^1")
            patch = subprocess.run(["git", "diff", "--binary", *carry.GATE_DIFF, start, m["head"]], cwd=root, capture_output=True, check=True).stdout
            r = subprocess.run(["git", "apply", "--cached", "-R"], cwd=root, env=env, input=patch, capture_output=True)
            if r.returncode != 0:
                return f"spec のマージ（{m['sha'][:8]}）の変更を {fork[:8]} の上で戻せない（ほかの変更と重なる）"
        tree = subprocess.run(["git", "write-tree"], cwd=root, env=env, capture_output=True, text=True, check=True).stdout.strip()
        want = git(root, "rev-parse", f"{head}^{{tree}}")
    except (OSError, subprocess.CalledProcessError) as e:
        return f"git で確かめられない（{type(e).__name__}）"
    finally:
        try:
            os.unlink(env["GIT_INDEX_FILE"])
        except OSError:
            pass
    if tree != want:
        return f"{head[:8]} は spec のマージの変更を戻したものと一致しない（ほかの変更を混ぜたか、戻し切っていない）"
    return None


# --- 待ちの記録と予算（Stop hook と status が読む） ---

def awaits(d, s, strict=True):
    """今の承認より後に終わった待ちの記録（承認し直した前の夜の記録は読まない）。読めない行があれば止める（_awaits）。
    strict=False は読める行だけを返す。記録が欠けても断る側にしか倒れない読み手（「通った記録があるか」）と、deploy_floor と、
    朝の報告（判定の門に使わない。読めないときは pass の要件も done と書かない）だけが使う。"""
    since = float(s.get("awaits_since") or s.get("approved_at") or 0)  # 持ち越した spec は、持ち越したマージの待ちの記録も読む
    return [r for r in _awaits(d, strict) if r["at"] > since]


def deploy_floor(d, s):
    """smoke・戻しの証拠が後でなければならない、デプロイの待ちの終わりの時刻。読めない行があるときは、
    消えた記録の時刻を知れないので、記録のファイルの更新の時刻も足す（書き手は追記だけなので、どの記録よりも後）。"""
    floor = [float(x["at"]) for x in awaits(d, s, strict=False) if x.get("kind") == "deploy"]
    try:
        _awaits(d)
    except UnreadableAwaits:
        floor.append((d / AWAITS_LOG).stat().st_mtime)
    return floor


UNREADABLE_PROD = "待ちの記録が読めないので分からない"  # 読めない待ちの記録のときの本番の表示（qa・report・notify）


class UnreadableAwaits(ValueError):
    """awaits.jsonl に記録として読めない行がある（production_errors が「本番が良くない」として受け、block で人に戻せるようにする）。
    文（str）には絶対パスが入るので、絶対パスを出したくない読み手（Stop hook）には name（ファイル名）と line（行番号）を使う。"""

    def __init__(self, message, name=None, line=None):
        super().__init__(message)
        self.name, self.line = name, line


def _awaits(d, strict=True):
    """待ちの記録の行。空でないのに記録として読めない行（書き込みの途中で切れたものなど）があれば、数えずに通さないよう、
    ファイルと行番号を名指しして UnreadableAwaits で止める（人がその行を直すか消すまで、その spec の判定は止まる）。
    strict=False はその行を飛ばす（awaits の strict を見る）。"""
    f = d / AWAITS_LOG
    out = []
    lines = f.read_bytes().split(b"\n") if f.exists() else []  # "\n" だけで割る（記録の文字列の U+2028 で割らない）
    for n, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            r = stages.loads(line.decode("utf-8"), "待ちの記録の行")
        except ValueError:  # UnicodeDecodeError（マルチバイトの途中で切れた行）も ValueError の子
            r = None
        if not (isinstance(r, dict) and isinstance(r.get("at"), (int, float))):
            if not strict:
                continue
            raise UnreadableAwaits(f"{f}:{n} の待ちの記録が読めないので、数えずに止める。行は人が直すか消す"
                                   "（agent が消すと数え漏れる）。autopilot.py block で人に示す"
                                   "（本番が良くないと断られたら、先に戻すか、戻せない理由を --no-rollback に書く）", f.name, n)
        out.append(r)
    return out


def parked_ops(d, s, strict=True):
    """積んだ操作（park と、上限を過ぎた待ち）。"""
    timeouts = [{"kind": a.get("kind"), "op": f"{a.get('kind')} の待ち（PR {a.get('pr')}）",
                 "reason": "待ちの上限を過ぎた", "req": None, "sha": a.get("sha"), "at": a["at"]}
                for a in carry.this_round_timeouts(awaits(d, s, strict), s)]
    return list(s.get("parked") or []) + timeouts


def exempt_kinds(d, s, strict=True):
    """段（merge・deploy・qa）を免除する積んだ操作の kind。要件を名指しした park は、その要件だけの話なので段を免除しない。
    park は最後のマージの後に積んだものだけ（deploy は、記録だけでない最後のマージの後に積んだもの）、
    deploy の待ちの上限は記録だけでない最後のマージの commit のものだけを数える。"""
    merges = s.get("merges") or []
    deploy_merge = last_deploy_merge(s) or {}
    first = last_deploy_position(s)
    kinds = {p.get("kind") for p in s.get("parked") or [] if not p.get("req")
             and (p.get("merges", 0) >= first if p.get("kind") == "deploy" else p.get("merges", 0) == len(merges))}
    kinds |= {a.get("kind") for a in carry.this_round_timeouts(awaits(d, s, strict), s)
              if a.get("kind") == "deploy" and a.get("sha") == deploy_merge.get("sha")}
    since = float(merges[-1].get("at", 0)) if merges else 0
    if any(a.get("kind") == "review" and a["at"] > since for a in carry.this_round_timeouts(awaits(d, s, strict), s)):
        kinds.add("merge")  # 承認の待ちが朝まで届かなかったマージは、人の判断を待つものとして積む
    return kinds


def budget_view(d, s):
    """(経過の分, 予算の分, 名前)。待ちの時間は数えない。マージの後は、マージ後の予算をマージの時刻から数える。"""
    paused = float(s.get("paused_sec", 0))
    waited = [(float(a["at"]), float(a["at"]) - float(a.get("started_at", a["at"]))) for a in awaits(d, s)]
    if s.get("merged_at") is not None:
        merged = float(s["merged_at"])
        since = merged + paused - float(s.get("paused_at_merge", 0)) + sum(w for at, w in waited if at > merged)
        return (time.time() - since) / 60, float(s.get("post_budget_min") or s["budget_min"]), "マージ後"
    since = float(s["approved_at"]) + paused + sum(w for _, w in waited)
    return (time.time() - since) / 60, float(s["budget_min"]), "承認から"


def await_record(d):
    """生きているかもしれない待ちの記録 {pid, started_at, deadline, dir}。無い・読めなければ None。"""
    try:
        r = stages.loads((d / AWAIT_FILE).read_text(encoding="utf-8"), AWAIT_FILE)
    except (OSError, ValueError):
        return None
    if not isinstance(r, dict):
        return None
    pid, started, deadline = r.get("pid"), r.get("started_at"), r.get("deadline")
    if isinstance(pid, bool) or not isinstance(pid, int) or pid <= 0:
        return None
    if not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in (started, deadline)):
        return None
    return r
