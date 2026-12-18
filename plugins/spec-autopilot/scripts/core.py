"""最小版の下の層。git・spec.md の節・state.json・runs.jsonl・コマンドの実行。ほかの scripts を import しない。

state.json の書き方: spec のディレクトリの隣のロックファイルを排他で取り、その中で読み直し、変えた分だけを当てて、一時ファイルに書いてから置き換える（update）。
"""
import fcntl
import glob
import json
import os
import re
import shlex
import signal
import subprocess
import tempfile
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
RUN_SEC = 540
RUN_ENV = "SPEC_AUTOPILOT_RUN_SEC"  # テストが上限を小さくする
COMMENT = re.compile(r"<!--.*?-->", re.S)
ADVISOR_OK = re.compile(r"[ \t*`-]*承認[:：][ \t]*可[ \t*`]*")
ADVISOR_ASK = re.compile(r"[ \t*`-]*承認[:：][ \t]*不可[（(]人に聞く[）)][ \t*`]*")
SPEC_DOCS = re.compile(r"^docs/(?:specs|adr)/|^\.autopilot-qa/")
SESSION_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}")
SHORT = 7
HEX_WORD = re.compile(r"(?<![0-9A-Za-z_])[0-9a-fA-F]{7,40}(?![0-9A-Za-z_])")
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"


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


def review_passed(s, head):
    """head への最後の評価の記録が high 0 か。"""
    highs = [r.get("high") for r in s.get("reviews") or [] if r.get("head") == head]
    return highs[-1:] == [0]


def advisor_verdict(d):
    """advisor.md の最後の行（空行を除く）。前の判定を写した行を読まないように、最後の行だけを見る。無い・空なら ""。読めなければ ValueError か OSError。"""
    f = Path(d) / "advisor.md"
    lines = f.read_text(encoding="utf-8").strip().splitlines() if f.is_file() else []
    return lines[-1] if lines else ""


def advisor_error(d, since=None):
    """advisor.md の最後の行（空行を除く）が `承認: 可` で、since（時刻, 名前）より新しいかの検査。since の既定は spec.md の最後の変更。問題があれば理由、無ければ None。"""
    d = Path(d)
    when, what = since or ((d / "spec.md").stat().st_mtime, "spec.md の最後の変更")
    f = d / "advisor.md"
    try:
        verdict = advisor_verdict(d)
    except (OSError, ValueError) as e:
        return f"{f} を読めない（{type(e).__name__}）。fable-advisor に書き直させる"
    if not ADVISOR_OK.fullmatch(verdict):
        return "advisor.md が無いか、最後の行が fable-advisor の `承認: 可` ではない"
    if f.stat().st_mtime < when:
        return f"advisor.md が{what}より古い。fable-advisor に見せ直す"
    return None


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
    """runs.jsonl に 1 行を追記する（版数・承認の時刻 approved_at・承認からの分数つき）。書けなければ NOTE を出し、本体は止めない。"""
    try:
        row = {"kind": kind, "at": time.time(), "spec": Path(d).resolve().name, "repo": str(repo_root(d).resolve()),
               "version": version(), "active_min": minutes_since_approval(s), "approved_at": s.get("approved_at"), **extra}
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


TIMESTAMP = re.compile(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(\.\d+)?Z")


TAGGED = re.compile(r"<([a-z][\w-]*)>.*?</\1>", re.S)


def has_words(content):
    """発言の本文（文字列か、部品の list）に、コマンドやアプリが付けた `<タグ>…</タグ>` を除いても何か残るか（絵文字だけの返事も残る）。スラッシュコマンドと `!` のコマンドの行にも人の印が付くので、印だけでは決めない。コマンドに添えた文は残す。"""
    parts = [content] if isinstance(content, str) else [p.get("text") for p in content if isinstance(p, dict)] if isinstance(content, list) else []
    text = "\n".join(p for p in parts if isinstance(p, str))
    return bool(TAGGED.sub("", re.sub(r"</?command-args>", "", text)).strip())


def human_time(line):
    """会話の記録の 1 行が人の書いた文（origin.kind が human の user 行か、作業中に送った queued_command）なら、その時刻（UNIX 秒）。違う行・読めない行は None。timestamp は UTC の文字列として読む。"""
    if not isinstance(line, dict) or line.get("isMeta") or line.get("isSidechain") or line.get("isCompactSummary"):
        return None
    if line.get("type") == "attachment":
        body = line.get("attachment")
        if not isinstance(body, dict) or body.get("type") != "queued_command":
            return None
        content = body.get("prompt")
    elif line.get("type") == "user" and isinstance(line.get("message"), dict):
        body, content = line, line["message"].get("content")
    else:
        return None
    origin, stamp = body.get("origin"), body.get("timestamp")
    if not (isinstance(origin, dict) and origin.get("kind") == "human" and isinstance(stamp, str) and has_words(content)):
        return None
    m = TIMESTAMP.fullmatch(stamp)
    try:
        return datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp() + float(m.group(2) or 0) if m else None
    except ValueError:
        return None


def transcripts(recorded):
    """hook が記録した場所の会話の記録と、その隣のフォルダにある同じ名前（会話の ID）の記録。会話が作業フォルダを移ると、Claude Code が記録を別のフォルダへ移し、古い記録が残ることもあるので、全部返す。"""
    p = Path(recorded)
    return [p, *(c for c in sorted(p.parent.parent.glob(f"*/{glob.escape(p.name)}")) if c != p)]


def human_spoke_after(transcript, after):
    """会話の記録（JSONL。数十 MB になりうるので 1 行ずつ読む）に、after より後の人の発言があるか。壊れた行は飛ばす。読めなければ OSError。"""
    with open(transcript, encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            try:
                at = human_time(json.loads(raw))
            except (ValueError, RecursionError):
                continue
            if at is not None and at > after:
                return True
    return False


ONGOING = ("building", "merged", "blocked")


def specs_file(session):
    """会話ごとの、命令を打った spec のディレクトリの記録（1 行に JSON の文字列 1 つ。autopilot.py が書き、UserPromptSubmit hook が、会話の作業場所によらずに spec を見つけるために読む）。"""
    f = prompt_file(session)
    return f and f.with_name(f"{session}.specs")


def driven_by_other(s, session):
    """その spec を、別の会話が進めているか。どちらかの会話が分からなければ False（今までどおり止める側に倒す）。"""
    return bool(prompt_file(s.get("session")) and prompt_file(session)) and s["session"] != session


def done_as_approved(d, s):
    """check が done_at を記録し、その後に合意の節（範囲を含む）が変わっていない spec か。変わっていれば、check が承認し直しを案内するので対象に残す。spec.md を読めなければ対象に残す。"""
    if not s.get("done_at"):
        return False
    import ruler  # ruler が core を import するので、ここで読む

    try:
        return ruler.agreement_error(Path(d), s) is None
    except (OSError, ValueError):
        return False


def scan_specs(root):
    """root の docs/specs の下の ((承認済みで done でない spec〔phase=building、または merge の後 qa が通るまでの merged。「PR まで」で check が done_at を記録し、その後に合意の節が変わっていない spec は、phase が building のままでも除く〕の (ディレクトリ, state)), (読めない state.json の (ディレクトリ, 理由)))。git が追跡している state.json（0.2.0 は git に入れない約束で、今進めていない spec の記録）は読まずに飛ばす。git ls-files が失敗したら追跡なしとして読む。"""
    try:
        tracked = set(git_lines(root, "ls-files", "--", "docs/specs/*/state.json"))
    except (OSError, RuntimeError):
        tracked = set()
    found, unreadable = [], []
    for f in sorted(Path(root).glob("docs/specs/*/state.json")):
        if f.relative_to(Path(root)).as_posix() in tracked:
            continue
        try:
            s = load_state(f.parent)
        except (OSError, ValueError) as e:
            unreadable.append((f.parent, f"{type(e).__name__}: {e}"))
            continue
        if s.get("phase") in ("building", "merged") and not done_as_approved(f.parent, s):
            found.append((f.parent, s))
    return found, unreadable


class Unreadable(Exception):
    """git で判定に要るものを読めない（PR の head が手元に無いなど）。止める判定にはせず、読めなかったことを断る。"""


def _git_bytes(root, *args):
    try:
        return subprocess.run(["git", "-c", "core.quotePath=false", "--literal-pathspecs", *args], cwd=root, capture_output=True)
    except OSError as e:
        raise Unreadable(f"git を呼べない（{type(e).__name__}）") from e


def _commit(root, word):
    """手元にある commit なら、その完全な sha。無ければ None。"""
    r = _git_bytes(root, "rev-parse", "--verify", "--quiet", f"{word}^{{commit}}")
    return r.stdout.decode().strip() if r.returncode == 0 else None


def _lines(root, rev, path):
    """rev のファイルの、前後の空白を除いて空でない行の数え。ファイルが無い（rev の tree が読め、path が無い）ときだけ空。ほかの失敗は Unreadable。"""
    r = _git_bytes(root, "show", f"{rev}:{path}")
    if r.returncode != 0:
        t = _git_bytes(root, "ls-tree", "-z", rev, "--", path)
        if t.returncode == 0 and not t.stdout:
            return Counter()
        raise Unreadable(f"{rev[:SHORT]} の {path} を読めない。`git show {rev[:SHORT]}:{path}` で確かめる")
    return Counter(x.strip() for x in r.stdout.decode("utf-8", "replace").splitlines() if x.strip())


def _added(root, sha, path):
    """sha（第 1 親との diff。root commit は空の tree との diff）が path に足した行（前後の空白を除いて空でないもの）。"""
    parent = _commit(root, f"{sha}^1") or EMPTY_TREE
    r = _git_bytes(root, "diff", "--no-color", "--no-ext-diff", "--no-textconv", "--no-renames", "-U0", parent, sha, "--", path)
    if r.returncode != 0:
        raise Unreadable(f"{sha[:SHORT]} の差分を読めない。`git diff {parent[:SHORT]} {sha[:SHORT]} -- {path}` で確かめる")
    added, in_hunk = set(), False
    for line in r.stdout.decode("utf-8", "replace").splitlines():
        if line.startswith("@@"):
            in_hunk = True
        elif in_hunk and line.startswith("+") and line[1:].strip():
            added.add(line[1:].strip())
    return added


def _touches(root, sha, path):
    r = _git_bytes(root, "diff-tree", "--root", "--no-commit-id", "-r", "-z", "--name-only", sha)
    if r.returncode != 0:
        raise Unreadable(f"{sha[:SHORT]} が変えたファイルを読めない。`git diff-tree --root --no-commit-id -r --name-only {sha[:SHORT]}` で確かめる")
    return path in r.stdout.decode("utf-8", "replace").split("\0")


def _named(root, body, path):
    """本文に出た順で最初の、手元にあり、path を変えた commit の完全な sha。無ければ None。"""
    for word in HEX_WORD.findall(body or ""):
        sha = _commit(root, word)
        if sha and _touches(root, sha, path):
            return sha
    return None


def _threads(comments):
    """スレッド（in_reply_to_id の根のコメントの id）ごとの、根の path と、人のコメントの列。"""
    paths, humans = {}, {}
    for c in comments:
        key = c.get("in_reply_to_id") or c.get("id")
        if not c.get("in_reply_to_id") or key not in paths:
            paths.setdefault(key, c.get("path"))
        if ((c.get("user") or {}).get("type")) != "Bot":
            humans.setdefault(key, []).append(c)
    return paths, humans


def stale_threads(comments, root, head):
    """止めるスレッドの一覧（[{path, url, sha}]）。人の最後のコメントが名指しした commit が足した行が、head で全部減っているスレッド。
    コメントが 0 件なら git を読まない。判定に要るものを git で読めないときは Unreadable。"""
    paths, humans = _threads(comments)
    found, head_ok = [], None
    for key, rows in humans.items():
        last = max(rows, key=lambda c: (str(c.get("created_at") or ""), c.get("id") or 0))
        path = paths.get(key) or last.get("path")
        if not isinstance(path, str) or not path or "\n" in path or "\0" in path:
            continue
        sha = _named(root, last.get("body"), path)
        added = _added(root, sha, path) if sha else set()
        if not added:
            continue
        if head_ok is None:
            head_ok = _commit(root, head) is not None
        if not head_ok:
            raise Unreadable(f"PR の head（{head[:SHORT]}）が手元の git に無い。`git cat-file -t {head[:SHORT]}` で確かめる")
        then, now = _lines(root, sha, path), _lines(root, head, path)
        if all(now[x] < then[x] for x in added):
            found.append({"path": path, "url": last.get("html_url") or "", "sha": sha[:SHORT]})
    return found
