"""PR の inline のレビューのスレッドで、人の最後のコメントが名指しした commit の直しが、PR の head で全部消えているかを判定する。
gh は呼ばない（コメントの一覧は呼び出し側が渡す）。git だけを読む。返信の文の意味は読まず、commit の名指しと行の数の増減だけで決める。

使うのは overnight.py の ready（マージの前）と merged（自走中のマージの記録の前）。止めるスレッドの path・URL・短い sha を返す。
"""
import re
from collections import Counter

import stages
from light_rules import EMPTY_TREE

SHORT = 7
HEX_WORD = re.compile(r"(?<![0-9A-Za-z_])[0-9a-fA-F]{7,40}(?![0-9A-Za-z_])")


class Unreadable(Exception):
    """git で判定に要るものを読めない（PR の head が手元に無いなど）。止める判定にはせず、読めなかったことを断る。"""


def _git(root, *args):
    r = stages.try_git(root, ["--literal-pathspecs", *args], text=False)
    if r is None:
        raise Unreadable("git を呼べない")
    return r


def _commit(root, word):
    """手元にある commit なら、その完全な sha。無ければ None。"""
    r = _git(root, "rev-parse", "--verify", "--quiet", f"{word}^{{commit}}")
    return r.stdout.decode().strip() if r.returncode == 0 else None


def _lines(root, rev, path):
    """rev のファイルの、前後の空白を除いて空でない行の数え。ファイルが無ければ空。"""
    r = _git(root, "show", f"{rev}:{path}")
    if r.returncode != 0:
        return Counter()
    return Counter(x.strip() for x in r.stdout.decode("utf-8", "replace").splitlines() if x.strip())


def _added(root, sha, path):
    """sha（第 1 親との diff。root commit は空の tree との diff）が path に足した行（前後の空白を除いて空でないもの）。"""
    parent = _commit(root, f"{sha}^1") or EMPTY_TREE
    r = _git(root, "diff", "--no-color", "--no-ext-diff", "--no-textconv", *stages.GATE_DIFF, "-U0", parent, sha, "--", path)
    if r.returncode != 0:
        raise Unreadable(f"{sha[:SHORT]} の差分を読めない")
    added, in_hunk = set(), False
    for line in r.stdout.decode("utf-8", "replace").splitlines():
        if line.startswith("@@"):
            in_hunk = True
        elif in_hunk and line.startswith("+") and line[1:].strip():
            added.add(line[1:].strip())
    return added


def _touches(root, sha, path):
    r = _git(root, "diff-tree", "--root", "--no-commit-id", "-r", "-z", "--name-only", sha)
    return r.returncode == 0 and path in r.stdout.decode("utf-8", "replace").split("\0")


def _named(root, body, path):
    """本文に出た順で最初の、手元にあり、path を変えた commit の完全な sha。無ければ None。"""
    for word in HEX_WORD.findall(body or ""):
        sha = _commit(root, word)
        if sha and _touches(root, sha, path):
            return sha
    return None


def _threads(comments):
    """スレッド（in_reply_to_id の根のコメントの id）ごとの、根の path と、人のコメントの時刻順の列。"""
    paths, humans = {}, {}
    for c in comments:
        root = c.get("in_reply_to_id") or c.get("id")
        if not c.get("in_reply_to_id") or root not in paths:
            paths.setdefault(root, c.get("path"))
        if ((c.get("user") or {}).get("type")) != "Bot":
            humans.setdefault(root, []).append(c)
    return paths, humans


def stale_threads(comments, root, head):
    """止めるスレッドの一覧（[{path, url, sha}]）。コメントが 0 件なら git を読まない。head が手元の git に無いときは Unreadable。"""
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
            raise Unreadable(f"PR の head（{head}）が手元の git に無い")
        then, now = _lines(root, sha, path), _lines(root, head, path)
        if all(now[x] < then[x] for x in added):
            found.append({"path": path, "url": last.get("html_url") or "", "sha": sha[:SHORT]})
    return found
