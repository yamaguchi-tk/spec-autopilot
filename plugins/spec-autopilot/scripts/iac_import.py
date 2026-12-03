"""playbook に iac-import が無い spec の差分の取り込み（import ブロックと、スクリプトの terraform import）の検査。
評価役の読み落としの後ろの守り。carry・stages だけを import する下の層で、deploy.stage_errors が呼ぶ。
中身は blob を直に読むので、diff の設定・属性・filter・色に依らない。限界: 変数で組み立てたコマンド（`$TF import` など）と、repo の外の CI・手作業の取り込みは拾わない。"""
import json
import re
import subprocess

import carry

IMPORT_FILE = re.compile(r"\.(tf|tofu)(\.json)?$")
SCRIPT_FILE = re.compile(r"(\.(sh|bash|zsh|mk|ya?ml)|(^|/)(Makefile|GNUmakefile|Justfile|justfile|Taskfile))$")
SCRIPT_IMPORT = re.compile(r"\b(?:terraform|tofu)\b(?:[ \t]+-\S+)*[ \t]+import\b")
HEREDOC = re.compile(r"<<-?([A-Za-z_][\w-]*)[ \t]*\r?\n")
IDENT = re.compile(r"[\w-]")
BATCH_MISSING = b" missing\n"


def _git(root, *args, stdin=None):
    out = subprocess.run(["git", *args], cwd=root, capture_output=True, input=stdin)
    if out.returncode:
        raise RuntimeError(out.stderr.decode("utf-8", "replace").strip() or f"git {args[0]} が {out.returncode} で終わった")
    return out.stdout


def _skip_string(text, i):
    j = i + 1
    while j < len(text):
        if text[j] == "\\":
            j += 2
            continue
        if text[j] in '"\n':
            return j + 1
        j += 1
    return len(text)


def _skip_space(text, i):
    """空白とコメントを飛ばした位置。"""
    while i < len(text):
        if text[i].isspace():
            i += 1
        elif text[i] == "#" or text.startswith("//", i):
            j = text.find("\n", i)
            i = len(text) if j < 0 else j
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            i = len(text) if j < 0 else j + 2
        else:
            return i
    return i


def hcl_blocks(text):
    """深さ 0 の `import {…}` の集合（空白をそろえた本文）。コメント・文字列・heredoc の中は数えない。"""
    found, depth, i, begin = set(), 0, 0, None
    while i < len(text):
        c = text[i]
        if c == "#" or text.startswith("//", i) or text.startswith("/*", i):
            i = _skip_space(text, i)
            continue
        if c == '"':
            i = _skip_string(text, i)
            continue
        m = HEREDOC.match(text, i) if c == "<" else None
        if m:
            end = re.compile(r"^[ \t]*" + re.escape(m.group(1)) + r"[ \t]*\r?$", re.M).search(text, m.end())
            i = len(text) if end is None else end.end()
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0 and begin is not None:
                found.add(" ".join(text[begin:i + 1].split()))
                begin = None
        elif (depth == 0 and begin is None and text.startswith("import", i) and not (i and IDENT.match(text[i - 1]))
              and not IDENT.match(text[i + 6:i + 7] or " ")):
            k = _skip_space(text, i + 6)
            if text[k:k + 1] == "{":
                begin = i
        i += 1
    if begin is not None:
        found.add(" ".join(text[begin:].split()))
    return found


def json_blocks(text):
    """トップレベルの "import" の要素の集合（キーが重複しても全部の値を集める）。読めなければ ValueError。"""
    if not text.strip():
        return set()
    top = json.loads(text, object_pairs_hook=lambda pairs: pairs)
    if not isinstance(top, list):
        raise ValueError("トップレベルが object でない")
    found = set()
    for k, v in top:
        if k == "import":
            found |= {json.dumps(x) for x in (v if isinstance(v, list) else [v])}
    return found


def _marks(path, data):
    """ファイルの取り込みの印（IaC は import ブロック、スクリプトは terraform import の行）の集合。"""
    text = data.decode("utf-8", "replace")
    if path.endswith(".json"):
        try:
            return json_blocks(text)
        except ValueError as e:
            raise RuntimeError(f"{path} を JSON として読めない（{e}）") from e
    if IMPORT_FILE.search(path):
        return hcl_blocks(text)
    return {" ".join(x.split()) for x in text.splitlines() if SCRIPT_IMPORT.search(x)}


def _read(root, rev, names):
    """rev の names の中身を `git cat-file --batch` で 1 本の git から読む（無いファイルは飛ばす）。symlink は RuntimeError。"""
    if not rev or not names:
        return {}
    modes = {}
    for entry in _git(root, "ls-tree", "-r", "-z", "--full-tree", rev).split(b"\0"):
        if entry:
            meta, _, path = entry.partition(b"\t")
            modes[path.decode("utf-8", "surrogateescape")] = meta.split(b" ")[0]
    names = [n for n in names if n in modes and modes[n] != b"160000"]  # submodule の指す commit は中身を読まない
    if bad := [n for n in names if modes[n] == b"120000"]:
        raise RuntimeError(f"symlink の {', '.join(bad)} は中身を読めず、取り込みを判定できない")
    if bad := [n for n in names if "\n" in n]:
        raise RuntimeError(f"改行を含む名前の {bad!r} は読めない")
    raw = _git(root, "cat-file", "--batch", stdin="".join(f"{rev}:{n}\n" for n in names).encode("utf-8", "surrogateescape"))
    out, pos = {}, 0
    for n in names:
        nl = raw.index(b"\n", pos)
        head = raw[pos:nl + 1]
        if head.endswith(BATCH_MISSING):
            pos = nl + 1
            continue
        size = int(head.split()[2])
        out[n] = raw[nl + 1:nl + 1 + size]
        pos = nl + 1 + size + 1
    return out


def integration_base(root, head):
    """統合先（origin の既定の枝）と head の merge-base。引けなければ None（統合先の分を引かず、止める側に倒す）。"""
    try:
        return _git(root, "merge-base", head, "refs/remotes/origin/HEAD").decode().strip() or None
    except RuntimeError:
        return None


def added_import_blocks(root, start, head):
    """start..head で変わった IaC・スクリプトのうち、足した・書き換えた取り込みのあるもの。
    変わったファイルの start と統合先の merge-base の時点の印（移動元を含む）にあるものは数えない。読めなければ RuntimeError。"""
    changed = [n for n in _git(root, "diff", "--name-only", "-z", "--no-color", *carry.GATE_DIFF, start, head).decode("utf-8", "surrogateescape").split("\0")
               if n and (IMPORT_FILE.search(n) or SCRIPT_FILE.search(n))]
    known = set()
    for rev in (start, integration_base(root, head)):
        for n, data in _read(root, rev, changed).items():
            known |= _marks(n, data)
    return sorted(n for n, data in _read(root, head, changed).items() if _marks(n, data) - known)


def import_errors(root, start):
    """取り込みがあれば ERROR の文（playbook に iac-import のある spec は呼ばない）。"""
    try:
        files = added_import_blocks(root, start, "HEAD")
    except (OSError, RuntimeError, ValueError) as e:
        return [f"取り込みの検査で差分を読めない（{e}）"]
    if not files:
        return []
    hint = "" if integration_base(root, "HEAD") else "。origin/HEAD を引けないので統合先の分も数えている（`git remote set-head origin --auto` で直る）"
    return [f"差分に取り込み（import ブロックか terraform import）がある（{', '.join(files)}）のに playbook に iac-import が無い。"
            f"取り込むなら、取り込みの spec を iac-import で合意し直す（範囲がマージ以上で戻し方が revert のままだと、revert をマージしたときに取り込んだ資源を消す）{hint}"]
