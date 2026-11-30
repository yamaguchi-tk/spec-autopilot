# LCOM4 を下げる前（着手の commit 2c4887d）の autopilot.py の main・main_only と、advisor_approval.py の since_of・scope_sha・human_errors の写し。
# test_autopilot_r3_equivalence.py が今の実装と戻り値・例外・呼び分けを突き合わせる。直さない
# main は `globals()` の代わりに今の autopilot の名前の表を引く（テストの差し替えが今の autopilot に当たるので、同じ差し替えを両方に効かせる）
import argparse
import hashlib
import re
import subprocess
import sys

import autopilot
from autopilot import git_lines, goal

COMMENT_BLOCK = re.compile(r"<!--.*?-->", re.S)  # advisor_approval.py の写し


def since_of(s, spec_mtime):  # spec_mtime は承認の起点（consent.origin）
    """承認の門が「いつより後」を見るか。(時刻, 何の後か)。承認の起点（consent.origin）を、block・done の時刻が超えればそれ。"""
    since, what = spec_mtime, "承認の起点（lint が中身を初めて見た時刻か、lint を通していなければ spec.md の最後の変更）"
    if s.get("phase") == "blocked" and float((s.get("blocked") or {}).get("at", 0)) > since:
        since, what = float(s["blocked"]["at"]), "block"
    if s.get("phase") == "done":  # done の前の発言では戻さない。done の時刻が読めなければ戻さない
        done_at = s.get("done_at")
        if isinstance(done_at, bool) or not isinstance(done_at, (int, float)):
            sys.exit("done の時刻（state.json の done_at）が読めないので approve しない")
        if done_at > since:
            since, what = float(done_at), "done"
    return since, what


def scope_sha(text):
    """`## 自走の範囲` の節の中身のハッシュ。コメントと前後の空白は外す。"""
    return hashlib.sha256(COMMENT_BLOCK.sub("", text or "").strip().encode("utf-8")).hexdigest()


def human_errors(s, scope):
    """相談役では承認し直せない形（人の返事が要る）の ERROR。phase と自走の範囲だけを見る（相談役の条件は reply_errors）。"""
    if s.get("phase") != "blocked":
        return [f"相談役で承認し直せるのは、承認を記録した spec（人の承認の無い軽量フローの spec を含む）の block の後だけ（phase={s.get('phase')}）。人の返事が要る"]
    if not s.get("scope_sha256"):
        return ["最後の承認のときの自走の範囲の節の記録が無い（この版より前に承認した spec）。人の返事が要る"]
    if s["scope_sha256"] != scope:
        return ["`## 自走の範囲` の節が最後の承認のときと違う（範囲を変える承認し直し）。人の返事が要る"]
    return []


def main_only(root, start, tip):
    def rev(*args):
        out = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
        return out.stdout.strip() if out.returncode == 0 else ""
    here = tip or "HEAD"
    ref = rev("rev-parse", "--verify", "--quiet", "refs/remotes/origin/HEAD^{commit}")
    if not ref:
        return set()
    base0 = rev("merge-base", start, ref)
    if not base0:
        return set()
    out = set()
    for merged in {rev("merge-base", here, ref), ref} - {""}:
        mine = set(git_lines(root, "diff", "--name-only", merged, *([tip] if tip else [])))
        out |= set(git_lines(root, "diff", "--name-only", base0, merged)) - mine
    return out


def main(argv=None):
    p = argparse.ArgumentParser(prog="autopilot.py")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init").add_argument("slug")
    for name in ("lint", "done", "status", "goal"):
        sub.add_parser(name).add_argument("dir")
    cp = sub.add_parser("check")
    cp.add_argument("dir")
    cp.add_argument("--stage", choices=("all", "pr"), default="all")
    ap = sub.add_parser("approve")
    ap.add_argument("dir")
    ap.add_argument("--by", required=True)
    ap.add_argument("--queue", action="store_true")
    ap.add_argument("--by-advisor", action="store_true")
    ap.add_argument("--goal", action="store_true")
    bp = sub.add_parser("block")
    bp.add_argument("dir")
    for flag in ("--req", "--reason", "--evidence"):
        bp.add_argument(flag, required=True)
    bp.add_argument("--no-rollback")
    wp = sub.add_parser("wait")
    wp.add_argument("dir")
    wp.add_argument("--reason", required=True)
    sub.add_parser("resume").add_argument("dir")
    sub.add_parser("adopt").add_argument("dir")
    fp = sub.add_parser("fail")
    fp.add_argument("dir")
    fp.add_argument("--req", required=True)
    fp.add_argument("--from", dest="source", required=True)
    fp.add_argument("--evidence", required=True)
    rp = sub.add_parser("review")
    rp.add_argument("dir")
    rp.add_argument("--high", required=True)
    kp = sub.add_parser("rework")
    kp.add_argument("dir")
    kp.add_argument("--req", required=True)
    kp.add_argument("--adr", required=True)
    zp = sub.add_parser("size")
    zp.add_argument("dir")
    zp.add_argument("--tip")
    sub.add_parser("active")
    sub.add_parser("anomalies").add_argument("paths", nargs="+")
    a = p.parse_args(argv)
    return (goal.cmd if a.cmd == "goal" else vars(autopilot)[f"cmd_{a.cmd}"])(a)
