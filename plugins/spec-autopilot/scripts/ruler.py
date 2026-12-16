#!/usr/bin/env python3
"""物差し（受入テストと守るファイル）の読み書きと検査と、承認に結ぶ合意の節の sha。docs/adr/2026-12-11-deterministic-ruler.md を最小版に移したもの。

spec.md の `## 物差し` の節に、要件ごとの受入テストのコマンドと、実装役に書き換えさせない守るファイルの glob を書く。
- lock: 受入テストが HEAD で落ちることと、glob に当たるファイルが commit 済みであることを確かめ、守るファイルの sha256 とコマンドを state.json の `ruler` に書く
- guard_errors: lock の後に、この spec の commit か commit していない変更が、守るファイルを変えた・増やした・消したことを見つける（既定のブランチの取り込みだけで変わったものは数えない）
- agreement_sha: 承認は合意の節（AGREEMENT）の sha だけに結ぶ。要件・物差し・影響範囲などは承認の後に変えてよい
- escape_errors: lock の後に、テストを弱める文字列（skip や lint の抑止）が増えたことを見つける
想定する脅威: 事故と手抜き（実装役が期待値を書き換える・skip や lint の抑止を足す・テストを先に落とさずに実装する）。state.json・spec.md を agent が意図して書き換える攻撃は考えない
"""
import hashlib
import re
import subprocess
import time

import core

AGREEMENT = ("要点", "目的", "課題", "期待する動作", "QA 方法", "先に決めること", "自走の範囲")
CMD_LINE = re.compile(r"^- (R\d+):[ \t]*`([^`]+)`(?:[ \t]*（(前から通る)）)?")
ROW_LINE = re.compile(r"^- (R\d+):", re.M)
REQ_LINE = re.compile(r"^- (R\d+):[ \t]*(.*?)[ \t]*$", re.M)
GUARD_LINE = re.compile(r"^- 守る:[ \t]*(\S.*?)[ \t]*$", re.M)
ESCAPE_LINE = re.compile(r"^- 逃げ道の許可:[ \t]*(\S.*?)[ \t]*$", re.M)
ESCAPE_GLOB = re.compile(r"([^\s、（）]+)（")
TAIL_LINES = 20
WORDS = ("pytest.mark.skip", "pytest.mark.xfail", "pytest.skip(", "unittest.skip", ".skip(", ".only(", "xit(", "xdescribe(",
         "@ts-ignore", "@ts-expect-error", "@ts-nocheck", "eslint-disable", "# type: ignore", "# noqa", "#[allow(", "//nolint")
# 語の前に英数字・_ が続くものは別の名前の一部（sys.exit( の xit( など）なので数えない
ESCAPES = {w: re.compile((r"(?<![A-Za-z0-9_])" if w[0].isalnum() else "") + re.escape(w)) for w in WORDS}


def parse(text):
    """物差しの節。節が無ければ None。{"commands": {R: (コマンド, 前から通るか)}, "rows": [R], "guard": [glob], "escape": [glob], "sha256": 節のハッシュ}"""
    body = core.section(text, "物差し")
    if body is None:
        return None
    p = {"commands": {}, "rows": ROW_LINE.findall(body), "guard": [], "escape": [], "sha256": hashlib.sha256(body.strip().encode("utf-8")).hexdigest()}
    for line in body.splitlines():
        m = CMD_LINE.match(line)
        if m:
            p["commands"][m.group(1)] = (m.group(2).strip(), bool(m.group(3)))
    for m in GUARD_LINE.finditer(body):
        p["guard"] += [g.strip() for g in m.group(1).split("、") if g.strip()]
    for m in ESCAPE_LINE.finditer(body):
        p["escape"] += ESCAPE_GLOB.findall(m.group(1))
    return p


def glob_re(glob):
    """`**` は `/` を越えて、`*` は 1 つの部分の中だけで、`?` は 1 字に当たる。"""
    out, i = "", 0
    while i < len(glob):
        if glob.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif glob.startswith("**", i):
            out, i = out + ".*", i + 2
        else:
            out += {"*": "[^/]*", "?": "[^/]"}.get(glob[i], re.escape(glob[i]))
            i += 1
    return re.compile(out)


def hits(globs, path):
    return any(glob_re(g).fullmatch(path) for g in globs)


def read_blobs(root, names):
    """{`<rev>:<path>`: 中身（無ければ None）}。git cat-file を 1 本だけ起こす。"""
    if not names:
        return {}
    r = subprocess.run(["git", "cat-file", "--batch"], cwd=root, input="".join(f"{n}\n" for n in names).encode("utf-8"), capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode("utf-8", errors="replace").strip() or "git cat-file が失敗した")
    out, buf, i = {}, r.stdout, 0
    for name in names:
        j = buf.index(b"\n", i)
        header = buf[i:j].decode("utf-8", errors="replace").split()
        i = j + 1
        if header[-1] in ("missing", "ambiguous"):
            out[name] = None
            continue
        size = int(header[2])
        out[name] = buf[i:i + size]
        i += size + 1
    return out


def guard_files(root, globs):
    """HEAD の中の、globs に当たるファイル → sha256。"""
    paths = []
    for entry in core.git_lines(root, "ls-tree", "-r", "HEAD"):
        meta, path = entry.split("\t", 1)
        if meta.split()[1] == "blob" and hits(globs, path):
            paths.append(path)
    blobs = read_blobs(root, [f"HEAD:{p}" for p in paths])
    return {p: hashlib.sha256(blobs[f"HEAD:{p}"] or b"").hexdigest() for p in paths}


def dirty_guard(root, globs):
    """globs に当たるファイルのうち、commit していない変更（未追跡を含む）があるもの。"""
    return sorted({e[3:].strip('"') for e in core.git_lines(root, "status", "--porcelain", "--untracked-files=all") if hits(globs, e[3:].strip('"'))})


def guard_errors(root, rec):
    """lock の後に守るファイルが変わった・増えた・消えたとき、パスと戻し方を返す。
    この spec の commit（取り込みの衝突の解決を含む）か commit していない変更が変えたものだけを数える。既定のブランチの取り込みだけで変わったものは数えない。"""
    sha = rec["sha"]
    try:
        now, dirty = guard_files(root, rec["globs"]), dirty_guard(root, rec["globs"])
        changed = [p for p in set(rec["files"]) | set(now) if now.get(p) != rec["files"].get(p)]
        own = set(own_files(root, sha, "HEAD")) if changed else set()
    except (RuntimeError, OSError) as e:
        return [f"守るファイルを git で読めない（{e}）"]
    out = []
    for path in sorted({p for p in changed if p in own} | set(dirty)):
        if path not in rec["files"]:
            out.append(f"守るファイル {path} が lock（{sha[:8]}）の後に増えた。戻す: git rm {path}")
        elif path not in now:
            out.append(f"守るファイル {path} が lock（{sha[:8]}）の後に消えた。戻す: git checkout {sha} -- {path}")
        else:
            out.append(f"守るファイル {path} が lock（{sha[:8]}）の後に変わった。戻す: git checkout {sha} -- {path}")
    return out


def lock(d, s, p):
    """(ERROR の一覧, 記録する ruler の dict か None)。state.json は書かない（呼び出し側が update の中で書く）。
    building の最初の lock と、merged の spec への lock（次の PR の始まり）は、advisor の可が要らない。building で lock の記録がある spec の打ち直しは、前の lock と spec.md の最後の変更より新しい advisor の可が要る。"""
    if s.get("phase") not in ("building", "merged"):
        return [f"lock は承認した spec（building か merged）だけに打つ（phase={s.get('phase')}）"], None
    prev = s.get("ruler")
    if err := agreement_error(d, s):
        return [err], None
    if prev and s["phase"] == "building":
        since = (max(prev["at"], (d / "spec.md").stat().st_mtime), "前の lock と spec.md の最後の変更")
        if err := core.advisor_error(d, since):
            return [f"lock の打ち直しは fable-advisor の可が要る（{err}）。fable-advisor に受入テストの直しの差分を見せ、advisor.md に `承認: 可` を書かせてから打つ"], None
    root = core.repo_root(d)
    try:
        tracked, dirty = guard_files(root, p["guard"]), dirty_guard(root, p["guard"])
    except (RuntimeError, OSError) as e:
        return [f"守るファイルを git で読めない（{e}）"], None
    errors = [f"守る: {g} に当たるファイルが HEAD に 1 つも無い（受入テストを commit するか、glob を直す）" for g in p["guard"] if not any(hits([g], f) for f in tracked)]
    errors += [f"守るファイル {f} に commit していない変更がある。commit してから lock する" for f in dirty]
    known = set(((prev or {}).get("commands") or {}).values())
    rows = dict(REQ_LINE.findall(core.section((d / "spec.md").read_text(encoding="utf-8"), "要件") or ""))
    rewritten = s["phase"] == "merged" and prev and any(tracked.get(f) != h for f, h in prev["files"].items())
    before = core.snapshot(root)
    for rid, (cmd, prior) in p["commands"].items():
        # 次の PR では、前の lock の守るファイルの中身か要件の文を変えたら、同じコマンドでも落ちることを確かめ直す
        again = rewritten or (s["phase"] == "merged" and prev and (prev.get("requirements") or {}).get(rid) != rows.get(rid))
        if prior or (cmd in known and not again):
            continue
        code, _ = core.execute(cmd, root)
        if code is None:
            errors.append(f"{rid}: `{cmd}` が起動できないか {int(core.limit())} 秒で終わらない（lock は受入テストが HEAD で落ちることを確かめる）")
        elif code == 0:
            errors.append(f"{rid}: `{cmd}` が HEAD で通った（終了コード 0）。受入テストは実装の前に落ちる形で commit する（前から通る挙動なら、物差しの行に `（前から通る）` を足す）")
    if core.snapshot(root) != before:
        errors.append("コマンドを回す間に HEAD か commit していない tracked の変更が変わった。もう一度 lock する")
    if errors:
        return errors, None
    return [], {"at": time.time(), "sha": before[0], "section_sha256": p["sha256"], "commands": {r: c for r, (c, _) in p["commands"].items()},
                "globs": p["guard"], "escape": p["escape"], "files": tracked, "requirements": rows}


def agreement_sha(text):
    """合意の節だけの sha256（コメントを除き、節の名前も混ぜるので、節どうしの入れ替わりも区別する）。"""
    body = "".join(f"## {n}\n{(core.section(text, n) or '').strip()}\n" for n in AGREEMENT)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def agreement_error(d, s):
    """承認の後に合意の節が変わっていれば、承認し直す案内。check・lock・merge・qa が同じ検査を当てる。"""
    if s.get("agreement_sha256") != agreement_sha((d / "spec.md").read_text(encoding="utf-8")):
        return f"合意の節が承認の後に変わった。承認し直す（`autopilot.py approve {d}`。人が承認した spec は `--by human` だけ）"
    return None


def tail(output):
    return "\n".join("    " + line for line in output.rstrip("\n").splitlines()[-TAIL_LINES:])


def acceptance_errors(root, commands):
    """受入テストを全部 HEAD で回し、0 以外のものを (要件, コマンド, 終了コード, 出力の最後の 20 行) つきで返す。回す前後で HEAD か変更が違えば、通ったことにしない。"""
    before = core.snapshot(root)
    if before[1]:
        return [f"spec の置き場の外に commit していない tracked の変更がある（{', '.join(x[3:] for x in before[1])}）。受入テストを回さない。commit してから打つ"]
    loose = core.untracked(root)
    if loose:  # 未追跡の実装は HEAD に無いのに、作業ツリーでは受入テストが通ってしまう
        return [f"spec の置き場の外に commit していない未追跡のファイルがある（{', '.join(loose)}）。受入テストを回さない。commit してから打つ"]
    errors = []
    for rid, cmd in commands.items():
        code, output = core.execute(cmd, root)
        if code is None:
            errors.append(f"{rid}: 受入テスト `{cmd}` が起動できないか {int(core.limit())} 秒で終わらない")
        elif code != 0:
            errors.append(f"{rid}: 受入テスト `{cmd}` が終了コード {code} で終わった。出力の最後の {TAIL_LINES} 行:\n{tail(output)}")
    if core.snapshot(root) != before:
        errors.append("受入テストを回す間に HEAD か commit していない tracked の変更が変わったので、通ったことを記録しない。もう一度 check を打つ")
    return errors


def default_branch(root):
    """既定のブランチの ref（origin/HEAD、無ければ origin/main、無ければ手元の main）。読めなければ None。"""
    r = core.git(root, "symbolic-ref", "-q", "refs/remotes/origin/HEAD")
    if r.returncode == 0 and r.stdout.strip():
        return r.stdout.strip()
    for ref in ("refs/remotes/origin/main", "refs/heads/main"):
        if core.git(root, "rev-parse", "--verify", "-q", ref).returncode == 0:
            return ref
    return None


def taken_in(root, rev):
    """rev が取り込んでいる、既定のブランチの最後の commit。rev が既定のブランチの上にあれば rev 自身。既定のブランチか共通の祖先が無ければ None。"""
    base = default_branch(root)
    return (core.git(root, "merge-base", rev, base).stdout.strip() or None) if base else None


def own_files(root, start, tip):
    """この spec の commit が変えたファイル。起点から tip までの commit のうち、既定のブランチから届く commit（取り込んだ分、rebase で先に入った分）を除く。
    横のブランチを切って merge --no-ff で取り込んだ commit は既定のブランチから届かないので数える。tip が既定のブランチの上にあるときは除かない。
    merge commit は、git が自動でまとめた結果との差（--remerge-diff。解決で書き換えたもの。片方の親を採った解決も含み、衝突の無い自動マージは含まない）だけを数える。改名は元と先の両方を数える。git 2.36 以上が要り、古い git は RuntimeError になる。"""
    base = taken_in(root, tip)
    exclude = ["--not", base] if base and base != core.git(root, "rev-parse", tip).stdout.strip() else []
    return sorted(set(core.git_lines(root, "log", "--remerge-diff", "--no-renames", "--name-only", "--format=", f"{start}..{tip}", *exclude)))


def escape_errors(root, start, tip, allowed):
    """この spec の commit が起点（start）から tip までに変えたファイルごとに、逃げ道の文字列の件数を比べ、増えていれば ERROR。"""
    try:
        files = [f for f in own_files(root, start, tip) if not core.SPEC_DOCS.search(f) and not hits(allowed, f)]
        was, now = taken_in(root, start), taken_in(root, tip)  # 起点の後に取り込んだ既定のブランチの分（was から now まで）が足した逃げ道は、この spec が足したものと数えない
        if now == tip:  # 既定のブランチの上で作業している。取り込みと自分の commit を分けられないので、全部自分の分として数える
            was = now = None
        blobs = read_blobs(root, [f"{rev}:{f}" for rev in dict.fromkeys((tip, start, was, now)) if rev for f in files])
    except (RuntimeError, ValueError, IndexError) as e:
        return [f"逃げ道の形を数えるために git でファイルを読めない（{e}）"]
    text = lambda b: (b or b"").decode("utf-8", errors="replace")  # noqa: E731
    out = []
    for f in files:
        if blobs[f"{tip}:{f}"] is None:
            continue
        new, old = text(blobs[f"{tip}:{f}"]), text(blobs[f"{start}:{f}"])
        before, theirs = (text(blobs.get(f"{rev}:{f}")) for rev in (was, now))
        old_lines = set(old.splitlines()) | set(theirs.splitlines())
        for word, pattern in ESCAPES.items():
            n0 = len(pattern.findall(old)) + max(0, len(pattern.findall(theirs)) - len(pattern.findall(before)))
            n1 = len(pattern.findall(new))
            if n1 <= n0:
                continue
            rows = [(i, line) for i, line in enumerate(new.splitlines(), 1) if pattern.search(line)]
            line = next((i for i, row in rows if row not in old_lines), rows[0][0])
            out.append(f"{f}:{line} に `{word}` が増えた（起点 {n0} 件 → {n1} 件）。外すか、spec の `- 逃げ道の許可:` に `{f}（<理由>）` を書いて fable-advisor の可を得て lock を打ち直す")
    return out
