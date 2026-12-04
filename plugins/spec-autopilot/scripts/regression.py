#!/usr/bin/env python3
"""handoff が通った後に、spec の `- 回帰テスト:` のコマンドを HEAD で回し、結果を state.json の handoffs の行の `regression` に残す。

評価役が実装役の言葉ではなく script の記録を読めるようにする（読んで省くのは別の子）。記録するだけで、handoff の判定と終了コードは変えない。
- コマンドは影響範囲の節だけを、コメントを除いて読む（autopilot.py の _existing_sections と同じ読み方）。shlex で分け、shell を通さずに repo の root で回す
- 上限は 540 秒（handoff 全体を Bash の上限 600 秒に収める）。時間切れと起動できないときは exit を null、件数を 0 にする
- 件数は出力の最後の pytest の要約の行から読む。読めなければ 0（pytest 以外のコマンドは passed が 0 になり、省く側に使えない）
- 回した後に HEAD か commit していない tracked の変更が回す前と違えば、記録しない
"""
import os
import re
import shlex
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stages  # noqa: E402
import state  # noqa: E402

LIMIT_SEC = 540
LIMIT_ENV = "SPEC_AUTOPILOT_REGRESSION_SEC"  # テストと QA が上限を小さくする
LINE = re.compile(r"^- 回帰テスト:[ \t]*(\S.*?)[ \t]*$", re.M)
SUMMARY = re.compile(r"^[= ]*((?:\d+ (?:subtests )?(?:passed|failed|errors?|skipped|warnings?|deselected|xfailed|xpassed|rerun)(?:, )?)+)(?: in |[ =]*$)", re.M)
COUNT = re.compile(r"(\d+) (passed|failed|errors?)")


def command(d):
    """spec.md の影響範囲の `- 回帰テスト:` のコマンド。無ければ None（コメントの中の行は読まない）。"""
    text = stages.COMMENT_BLOCK.sub("", stages.section((d / "spec.md").read_text(encoding="utf-8"), "影響範囲") or "")
    m = LINE.search(text)
    return m.group(1) if m else None


def counts(output):
    """出力の最後の pytest の要約の行から (passed, failed, error)。読めなければ 0。"""
    found = {"passed": 0, "failed": 0, "error": 0}
    rows = SUMMARY.findall(output)
    for n, kind in COUNT.findall(rows[-1] if rows else ""):
        found[kind.rstrip("s") if kind.startswith("error") else kind] = int(n)
    return found["passed"], found["failed"], found["error"]


def limit():
    try:
        return float(os.environ.get(LIMIT_ENV) or LIMIT_SEC)
    except ValueError:
        return LIMIT_SEC


def execute(cmd, root):
    """(終了コード, 出力)。時間切れ・起動できない・分けられないときは終了コードが None。
    出力は一時ファイルに書かせ、コマンド自身の終わりだけを待つ（pipe だと、別の session に出た孫が握ったままのとき、上限が効かない）。"""
    try:
        argv = shlex.split(cmd)
        with tempfile.TemporaryFile() as out:
            p = subprocess.Popen(argv, cwd=root, stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
            try:
                p.wait(timeout=limit())
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(p.pid, signal.SIGKILL)  # xdist の worker など、同じ group の孫を残さない
                except OSError:
                    p.kill()
                p.wait()
                return None, ""
            out.seek(0)
            return p.returncode, out.read().decode("utf-8", errors="replace")
    except (ValueError, OSError, IndexError):
        return None, ""


def snapshot(root):
    """(HEAD, commit していない tracked の変更)。回す前後で同じなら、HEAD の中身を回した。"""
    head = stages.run_git(root, ["rev-parse", "HEAD"]).stdout.strip()
    dirty = stages.git_lines(root, "status", "--porcelain", "--untracked-files=no", *stages.GATE_DIFF, "--ignore-submodules=untracked")  # submodule の中の未追跡のファイルは数えない（指す commit と中の追跡済みの変更は数える）
    return head, sorted(f for f in dirty if not stages.SPEC_FILES.search(f[3:].strip('"')))


def attach(d, root, sha, at):
    """at の handoffs の行に `regression` を足す。回帰テストの行が無い・回す間に HEAD か作業ツリーが変わったときは足さない。
    回した後に state.json を読み直して足す（間にほかの書き手が足した変更を上書きしない）。"""
    cmd = command(d)
    if cmd is None:
        return
    before = snapshot(root)
    code, output = execute(cmd, root)
    if snapshot(root) != before or before[0] != sha:
        return
    passed, failed, error = counts(output) if code is not None else (0, 0, 0)
    s = state.load_state(d)
    row = next((h for h in reversed(s.get("handoffs") or []) if h.get("at") == at and h.get("tip") == sha), None)
    if row is None:
        return
    row["regression"] = {"sha": sha, "command": cmd, "exit": code, "passed": passed, "failed": failed, "error": error}
    state.save_state(d, s)
