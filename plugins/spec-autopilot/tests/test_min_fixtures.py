"""test_min_*.py（最小版 0.2.0 の受入テスト）が共有する fixture と補助。テストは持たない。

spec は docs/specs/2026-12-12-minimal-harness/spec.md。ここは守るファイル（tests/test_min_*.py）に入る。
外の道具は代役にする: gh は PATH の先頭に置く偽の script（呼び出しを log に残し、checks と merge の結果を決める）。
"""
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1]
AUTOPILOT = PLUGIN / "scripts" / "autopilot.py"
STOP = PLUGIN / "hooks" / "stop.py"
USER_PROMPT = PLUGIN / "hooks" / "user_prompt.py"
GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
SESSION = "s1"
NAME = "2026-01-01-demo"
ACCEPT = "import pathlib, sys\nif not pathlib.Path('impl.py').exists():\n    print('missing impl.py')\n    sys.exit(1)\n"
FAKE_GH = """#!/bin/sh
echo "$*" >> "$FAKE_GH_DIR/log"
case "$1 $2" in
  "pr checks") cat "$FAKE_GH_DIR/checks.txt"; exit "$(cat "$FAKE_GH_DIR/checks.rc")" ;;
  "pr merge") exit "$(cat "$FAKE_GH_DIR/merge.rc")" ;;
esac
exit 0
"""


def spec_text(scope="マージまで", escape="なし", rows=("R1", "R2"), ruler=None):
    """新しい形の spec.md。要件は R1・R2（rows に足せば増える）。物差しは R1 がコマンド、R2 が「なし」。"""
    reqs = "".join(f"- {r}: 要件 {r}\n" for r in rows)
    body = ruler if ruler is not None else (
        "- R1: `python3 tests/accept_r1.py`\n- R2: なし（目で見る）\n" + "".join(f"- {r}: なし（目で見る）\n" for r in rows if r not in ("R1", "R2"))
        + f"- 守る: tests/accept_r*.py\n- 逃げ道の許可: {escape}\n")
    summary = "- できあがるもの: demo\n- できないこと: なし\n- 例: なし\n"
    agreement = "## 課題\n今は足せない。\n\n## 期待する動作\n- B1: 動作 B1\n\n## QA 方法\n- B1: 手順 B1\n\n## 先に決めること\n- なし（保存先も公開する名前も作らない）\n\n"
    return f"# demo\n\n## 要点\n{summary}\n## 目的\n足す。\n\n{agreement}## 要件\n{reqs}\n## 物差し\n{body}\n## 自走の範囲\n- 範囲: {scope}\n- 人の作業: なし（手元だけで確かめる）\n"


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """git の repo。SPEC_AUTOPILOT_HOME・セッションの id・偽の gh（checks は pass、merge は成功）を整える。"""
    root = tmp_path / "repo"
    root.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=root, check=True)
    (root / "README.md").write_text("demo\n", encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "init")
    bin_dir, gh_dir = tmp_path / "bin", tmp_path / "gh"
    bin_dir.mkdir()
    gh_dir.mkdir()
    (bin_dir / "gh").write_text(FAKE_GH, encoding="utf-8")
    (bin_dir / "gh").chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("FAKE_GH_DIR", str(gh_dir))
    monkeypatch.setenv("SPEC_AUTOPILOT_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", SESSION)
    set_ci(0, "build\tpass\t1m\thttps://example.test/1\n")
    (gh_dir / "merge.rc").write_text("0", encoding="utf-8")
    return root


def git(root, *args):
    return subprocess.run([*GIT, *args], cwd=root, capture_output=True, text=True, check=True).stdout.strip()


def head(root):
    return git(root, "rev-parse", "HEAD")


def commit(root, files, message="change"):
    for path, text in files.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text, encoding="utf-8")
    git(root, "add", "-A", "--", ".", ":(exclude)docs/specs/*/state.json")
    git(root, "commit", "-q", "--allow-empty", "-m", message)


def set_ci(rc, text=""):
    gh = Path(os.environ["FAKE_GH_DIR"])
    (gh / "checks.txt").write_text(text, encoding="utf-8")
    (gh / "checks.rc").write_text(str(rc), encoding="utf-8")


def gh_log():
    f = Path(os.environ["FAKE_GH_DIR"]) / "log"
    return f.read_text(encoding="utf-8").splitlines() if f.exists() else []


def run(root, *args, env=None):
    return subprocess.run([sys.executable, str(AUTOPILOT), *args], cwd=root, capture_output=True, text=True, env={**os.environ, **(env or {})})


def out(r):
    return r.stdout + r.stderr


def make_spec(root, text=None, name=NAME, accept=ACCEPT, files=None):
    """spec.md と受入テストを commit する（承認の前）。spec のディレクトリを返す。"""
    d = root / "docs" / "specs" / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "spec.md").write_text(text if text is not None else spec_text(), encoding="utf-8")
    commit(root, {"tests/accept_r1.py": accept, **(files or {})}, "spec と受入テスト")
    return d


def stamp_of(at):
    return datetime.fromtimestamp(at, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def heard(at, session=SESSION, text="進めて"):
    """人の発言を at の時刻で記録する。会話の記録（人の印の付いた 1 行だけの JSONL）を書き、それを指す UserPromptSubmit の記録を書く。"""
    home = Path(os.environ["SPEC_AUTOPILOT_HOME"])
    transcript = home / "transcripts" / f"{session}.jsonl"
    transcript.parent.mkdir(parents=True, exist_ok=True)
    transcript.write_text(json.dumps({"type": "user", "origin": {"kind": "human"}, "promptSource": "sdk", "message": {"role": "user", "content": text}, "timestamp": stamp_of(at)}) + "\n", encoding="utf-8")
    f = home / "sessions" / f"{session}.prompt.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"at": at, "session_id": session, "transcript_path": str(transcript)}) + "\n", encoding="utf-8")


def hook_said(root, text="進めて", session=SESSION, human=True):
    """会話の記録に今の時刻の行（human なら人の印あり、でなければ通知などの印なし）を足し、UserPromptSubmit hook をその記録の場所つきで動かす。"""
    transcript = Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "transcripts" / f"{session}.jsonl"
    transcript.parent.mkdir(parents=True, exist_ok=True)
    line = {"type": "user", "promptSource": "sdk", "message": {"role": "user", "content": text}, "timestamp": stamp_of(time.time())}
    with transcript.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({**line, **({"origin": {"kind": "human"}} if human else {})}) + "\n")
    payload = json.dumps({"session_id": session, **({"cwd": str(root)} if root else {}), "prompt": text, "transcript_path": str(transcript)})
    return subprocess.run([sys.executable, str(USER_PROMPT)], input=payload, cwd=root, capture_output=True, text=True, env=dict(os.environ))


def say(d, offset=2.0, session=SESSION):
    """人の発言の記録を、spec.md の最後の変更から offset 秒後の時刻で書く。"""
    heard(os.path.getmtime(d / "spec.md") + offset, session)


def approve(root, d):
    say(d)
    return run(root, "approve", str(d), "--by", "human")


def state(d):
    return json.loads((d / "state.json").read_text(encoding="utf-8"))


def edit_state(d, **changes):
    s = state(d)
    s.update(changes)
    (d / "state.json").write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")


def approved(root, **kw):
    d = make_spec(root, **kw)
    r = approve(root, d)
    assert r.returncode == 0, out(r)
    return d


def locked(root, **kw):
    d = approved(root, **kw)
    r = run(root, "lock", str(d))
    assert r.returncode == 0, out(r)
    return d


def implemented(root, d, files=None):
    commit(root, files or {"impl.py": "x = 1\n"}, "実装")


def reviewed(root, d, high=0):
    r = run(root, "review", str(d), "--high", str(high))
    assert r.returncode == 0, out(r)


def written_in_the_old_way(d, old, new):
    """承認・green の後に spec.md の old を new に書き換え、承認した合意の sha を今の spec に合わせる（新しい lint が承認を断る古い書き方で承認済みの spec を模す）。"""
    sys.path.insert(0, str(PLUGIN / "scripts"))
    import ruler
    text = (d / "spec.md").read_text(encoding="utf-8").replace(old, new)
    (d / "spec.md").write_text(text, encoding="utf-8")
    sha = ruler.agreement_sha(text)
    edit_state(d, agreement_sha256=sha, human_agreement_sha256=sha)


def green(root, **kw):
    """lock → 実装の commit → 評価 high 0 → CI pass → check が green。spec のディレクトリを返す。"""
    d = locked(root, **kw)
    implemented(root, d)
    reviewed(root, d)
    r = run(root, "check", str(d))
    assert r.returncode == 0, out(r)
    return d


def runs(rows_kind=None):
    f = Path(os.environ["SPEC_AUTOPILOT_HOME"]) / "runs.jsonl"
    rows = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []
    return [r for r in rows if rows_kind is None or r["kind"] == rows_kind]


def plugin_version():
    return json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]


def stop_hook(root, cwd=None):
    payload = json.dumps({"session_id": SESSION, "cwd": str(cwd or root), "stop_hook_active": False})
    r = subprocess.run([sys.executable, str(STOP)], input=payload, cwd=root, capture_output=True, text=True, env=dict(os.environ))
    return r, (json.loads(r.stdout) if r.stdout.strip() else None)


OLD_SPEC = "# old\n\n## 目的\nx\n\n## 要件\n- R1: x\n\n## 作り方\nx\n\n## QA の方向性\nx\n\n## 制約\n- 大きさ: M\n\n## 止まる条件\nx\n"


def numbers(text):
    return re.findall(r"R\d+", text)
