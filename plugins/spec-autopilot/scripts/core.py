"""最小版の下の層。git・spec.md の節・state.json・runs.jsonl・コマンドの実行。ほかの scripts を import しない。

state.json の書き方: spec のディレクトリの隣のロックファイルを排他で取り、その中で読み直し、変えた分だけを当てて、一時ファイルに書いてから置き換える（update）。
"""
import fcntl
import json
import os
import re
import shlex
import signal
import subprocess
import tempfile
import time
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
RUN_SEC = 540
RUN_ENV = "SPEC_AUTOPILOT_RUN_SEC"  # テストが上限を小さくする
COMMENT = re.compile(r"<!--.*?-->", re.S)
SPEC_DOCS = re.compile(r"^docs/(?:specs|adr)/|^\.autopilot-qa/")
SESSION_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}")


def home():
    return Path(os.environ.get("SPEC_AUTOPILOT_HOME") or Path.home() / ".claude" / "spec-autopilot")


def version():
    return json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]


def git(root, *args):
    return subprocess.run(["git", "-c", "core.quotePath=false", *args], cwd=root, capture_output=True, text=True)


def git_lines(root, *args):
    """git の出力の行（NUL 区切り）。失敗したら例外（数えられないまま通さない）。"""
    r = git(root, args[0], "-z", *args[1:])
    if r.returncode not in (0, 1):
        raise RuntimeError(r.stderr.strip() or f"git {args[0]} が {r.returncode} で終わった")
    return [x for x in r.stdout.split("\0") if x]


def repo_root(d):
    r = git(d, "rev-parse", "--show-toplevel")
    return Path(r.stdout.strip()) if r.returncode == 0 else Path(d)


def head_of(root):
    r = git(root, "rev-parse", "HEAD")
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip() or "HEAD が引けない")
    return r.stdout.strip()


def section(text, name):
    """`## <name>` の節の本文（コメントを除く）。節が無ければ None。"""
    text = COMMENT.sub("", text)
    m = re.search(rf"^## {re.escape(name)}[ \t]*$", text, re.M)
    if not m:
        return None
    rest = text[m.end():]
    nxt = re.search(r"^## ", rest, re.M)
    return rest[:nxt.start()] if nxt else rest


def limit():
    try:
        return float(os.environ.get(RUN_ENV) or RUN_SEC)
    except ValueError:
        return RUN_SEC


def execute(cmd, root):
    """(終了コード, 出力)。時間切れ・起動できない・分けられないときは終了コードが None。shell は通さない。
    出力は一時ファイルに書かせ、コマンド自身の終わりだけを待つ（孫が pipe を握っても上限が効く）。"""
    try:
        argv = shlex.split(cmd)
        with tempfile.TemporaryFile() as out:
            p = subprocess.Popen(argv, cwd=root, stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
            try:
                p.wait(timeout=limit())
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except OSError:
                    p.kill()
                p.wait()
                return None, ""
            out.seek(0)
            return p.returncode, out.read().decode("utf-8", errors="replace")
    except (ValueError, OSError, IndexError):
        return None, ""


def snapshot(root):
    """(HEAD, spec の置き場の外の commit していない tracked の変更)。回す前後で同じなら、HEAD の中身を回した。"""
    dirty = git_lines(root, "status", "--porcelain", "--untracked-files=no", "--ignore-submodules=untracked")
    return head_of(root), sorted(f for f in dirty if not SPEC_DOCS.search(f[3:].strip('"')))


def untracked(root):
    """spec の置き場の外の未追跡のファイル（ignore 済みは出ない）。"""
    lines = git_lines(root, "status", "--porcelain", "--untracked-files=all")
    return sorted(p for p in (e[3:].strip('"') for e in lines if e.startswith("?? ")) if not SPEC_DOCS.search(p))


def load_state(d):
    """state.json（無ければ {}）。object でない・読めない形は ValueError。"""
    try:
        s = json.loads((Path(d) / "state.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    if not isinstance(s, dict):
        raise ValueError("state.json が object でない")
    return s


def update(d, change):
    """ロックの中で state.json を読み直し、change(s) が変えた分だけを残して書く。change が返した値を返す。"""
    d = Path(d)
    with open(d / ".state.json.lock", "a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        s = load_state(d)
        result = change(s)
        s["last_active_at"] = time.time()
        tmp = d / f".state.json.{os.getpid()}"
        try:
            tmp.write_text(json.dumps(s, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            os.replace(tmp, d / "state.json")
        except OSError:
            tmp.unlink(missing_ok=True)
            raise
        return result


def minutes_since_approval(s, now=None):
    return round(((now or time.time()) - (s.get("approved_at") or time.time())) / 60, 1)


def log(kind, d, s, **extra):
    """runs.jsonl に 1 行を追記する（版数と承認からの分数つき）。書けなければ NOTE を出し、本体は止めない。"""
    try:
        row = {"kind": kind, "at": time.time(), "spec": Path(d).resolve().name, "repo": str(repo_root(d).resolve()),
               "version": version(), "active_min": minutes_since_approval(s), **extra}
        f = home() / "runs.jsonl"
        f.parent.mkdir(parents=True, exist_ok=True)
        with f.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    except Exception as e:  # noqa: BLE001（記録が書けなくても本体は通す）
        print(f"NOTE: runs.jsonl に書けなかった（{type(e).__name__}: {e}）")


def prompt_file(session):
    """セッションごとの、人の最後の発言の記録（UserPromptSubmit hook が書く）。"""
    if not isinstance(session, str) or not SESSION_ID.fullmatch(session):
        return None
    return home() / "sessions" / f"{session}.prompt.json"


def scan_specs(root):
    """root の docs/specs の下の ((承認済みで done でない spec〔phase=building、または merge の後 qa が通るまでの merged〕の (ディレクトリ, state)), (読めない state.json の (ディレクトリ, 理由)))。"""
    found, unreadable = [], []
    for f in sorted(Path(root).glob("docs/specs/*/state.json")):
        try:
            s = load_state(f.parent)
        except (OSError, ValueError) as e:
            unreadable.append((f.parent, f"{type(e).__name__}: {e}"))
            continue
        if s.get("phase") in ("building", "merged"):
            found.append((f.parent, s))
    return found, unreadable


def active_specs(root):
    """承認済みで done でない spec の (ディレクトリ, state)。読めない state.json は含めない（Stop hook は scan_specs で別に止める）。"""
    return scan_specs(root)[0]
