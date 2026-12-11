#!/usr/bin/env python3
"""物差し（受入テストと守るファイル）の読み書きと検査。docs/adr/2026-12-11-deterministic-ruler.md。

spec.md の `## 物差し` の節に、要件ごとの受入テストのコマンドと、実装役に書き換えさせない守るファイルの glob を書く。
- lock（autopilot.py lock）: 受入テストの後に main が打つ。spec.md が承認の時点のままで、コマンドが HEAD で落ちることと、glob に当たるファイルが commit 済みであることを確かめ、
  守るファイルの sha256 とコマンドを state.json の `ruler` に書く
- guard_errors: lock の後に守るファイルが変わった・増えた・消えたことを見つける（handoff と check が呼ぶ。check はここで返す）
- errors: lock の有無・受入テストの結果・逃げ道の形（skip や lint の抑止の追加）を見る。CLI の check・done だけが受入テストを回し（run）、
  結果を `ruler.green` に HEAD の sha と一緒に残す。Stop hook と ready の check は green の sha だけを読む
- 節の無い spec（この版より前に承認した spec）は、parse が None を返し、どの検査も呼ばない
想定する脅威: 事故と手抜き（実装役が期待値を書き換える・skip や lint の抑止を足す・テストを先に落とさずに実装する）。state.json・spec.md・lock を agent が意図して書き換える攻撃は考えない
"""
import hashlib
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import building  # noqa: E402（承認の対象のハッシュ）
import regression  # noqa: E402（受入テストも回帰テストと同じ回し方〔shlex・shell なし・上限の時間〕で回す）
import stages  # noqa: E402
import state  # noqa: E402

CMD_LINE = re.compile(r"^- (R\d+):[ \t]*`([^`]+)`(?:[ \t]*（(前から通る)）)?[ \t]*$")
NONE_LINE = re.compile(r"^- (R\d+):[ \t]*なし（[^）\s][^）]*）[ \t]*$")
GUARD_LINE = re.compile(r"^- 守る:[ \t]*(\S.*?)[ \t]*$")
ESCAPE_LINE = re.compile(r"^- 逃げ道の許可:[ \t]*(\S.*?)[ \t]*$")
ESCAPE_ITEM = r"[^\s、（）]+（[^）\s][^）]*）"
ESCAPE_ITEMS = re.compile(rf"^なし$|^{ESCAPE_ITEM}(?:、{ESCAPE_ITEM})*$")
ESCAPE_GLOB = re.compile(r"([^\s、（）]+)（")
TAIL_LINES = 20
SPEC_DOCS = re.compile(r"^docs/(?:specs|adr)/|^\.autopilot-qa/")
WORDS = ("pytest.mark.skip", "pytest.mark.xfail", "pytest.skip(", "unittest.skip", ".skip(", ".only(", "xit(", "xdescribe(",
         "@ts-ignore", "@ts-expect-error", "@ts-nocheck", "eslint-disable", "# type: ignore", "# noqa", "#[allow(", "//nolint")
# 語の前に英数字・_ が続くものは別の名前の一部（sys.exit( の xit( など）なので数えない
ESCAPES = {w: re.compile((r"(?<![A-Za-z0-9_])" if w[0].isalnum() else "") + re.escape(w)) for w in WORDS}


def load(d):
    """spec.md の物差しの節（parse の結果）。節が無ければ None。"""
    return parse((d / "spec.md").read_text(encoding="utf-8"))


def body_of(text):
    body = stages.section(text, "物差し")
    return None if body is None else stages.COMMENT_BLOCK.sub("", body)


def parse(text):
    """物差しの節を読む。節が無ければ None。
    {"commands": {R: (コマンド, 前から通るか)}, "none": {R: …}, "rows": [R の行の並び], "guard": [glob], "escape": [glob], "escape_bad": 形の誤り, "bad": 読めない行, "sha256": 節のハッシュ}"""
    body = body_of(text)
    if body is None:
        return None
    kept, bad = stages.classify(body, [("cmd", CMD_LINE), ("none", NONE_LINE), ("guard", GUARD_LINE), ("escape", ESCAPE_LINE)])
    p = {"commands": {}, "none": {}, "rows": [], "guard": [], "escape": [], "escape_bad": [], "bad": bad, "sha256": hashlib.sha256(body.strip().encode("utf-8")).hexdigest()}
    for name, m in kept:
        if name in ("cmd", "none"):
            p["rows"].append(m.group(1))
            if name == "cmd":
                p["commands"][m.group(1)] = (m.group(2).strip(), bool(m.group(3)))
            else:
                p["none"][m.group(1)] = m.group(0)
        elif name == "guard":
            p["guard"] += [g.strip() for g in m.group(1).split("、") if g.strip()]
        elif ESCAPE_ITEMS.match(m.group(1)):
            p["escape"] += ESCAPE_GLOB.findall(m.group(1))
        else:
            p["escape_bad"].append(m.group(0))
    return p


def lint(text, reqs):
    """R1。節が無い・要件の行が欠けている・コマンドがあるのに守る glob が無い・読めない行は ERROR。"""
    p = parse(text)
    if p is None:
        return ["spec.md に「## 物差し」の節が無い（`- R<n>: \\`<受入テストのコマンド>\\`` か `- R<n>: なし（<理由>）` を要件ごとに、`- 守る: <glob>`、`- 逃げ道の許可: なし` を書く）"]
    errors = [f"「## 物差し」の行の形が読めない: {line}" for line in p["bad"] + p["escape_bad"]]
    errors += [f"「## 物差し」に {rid} の行が 2 本ある" for rid in sorted({r for r in p["rows"] if p["rows"].count(r) > 1})]
    errors += [f"「## 物差し」に {rid} の行が無い（`- {rid}: \\`<コマンド>\\`` か `- {rid}: なし（<理由>）`）" for rid in reqs if rid not in p["rows"]]
    errors += [f"「## 物差し」に要件に無い {rid} の行がある" for rid in sorted(set(p["rows"]) - set(reqs))]
    if p["commands"] and not p["guard"]:
        errors.append("「## 物差し」に受入テストのコマンドがあるのに `- 守る: <glob>` が 1 つも無い（受入テストのファイルを覆う glob を書く）")
    return errors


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


def head_of(root):
    return stages.run_git(root, ["rev-parse", "HEAD"]).stdout.strip()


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
    for entry in stages.git_lines(root, "ls-tree", "-r", "HEAD"):
        meta, path = entry.split("\t", 1)
        if meta.split()[1] == "blob" and hits(globs, path):
            paths.append(path)
    blobs = read_blobs(root, [f"HEAD:{p}" for p in paths])
    return {p: hashlib.sha256(blobs[f"HEAD:{p}"] or b"").hexdigest() for p in paths}


def dirty_guard(root, globs):
    """globs に当たるファイルのうち、commit していない変更（未追跡を含む）があるもの。"""
    return sorted({e[3:] for e in stages.git_lines(root, "status", "--porcelain", "--untracked-files=all", *stages.GATE_DIFF) if hits(globs, e[3:])})


def guard_errors(d, s):
    """R5。lock の後に物差しの節が変わった、または守るファイルが変わった・増えた・消えたとき、パスと戻し方を返す（lock が無い・building でない spec は空）。
    節の比べは、コマンドだけでなく守る glob と逃げ道の許可も lock の時のものと比べる（check は guard_errors が返したら受入テストを回さない）。"""
    rec = s.get("ruler")
    if not rec or s.get("phase") != "building":
        return []
    root, sha = stages.repo_root(d), rec["sha"]
    try:
        now, dirty = guard_files(root, rec["globs"]), dirty_guard(root, rec["globs"])
    except (RuntimeError, OSError) as e:
        return [f"守るファイルを git で読めない（{e}）"]
    out = []
    try:
        now_section = (load(d) or {}).get("sha256")
    except OSError as e:
        return [f"spec.md を読めない（{e}）"]
    if now_section != rec.get("section_sha256"):  # 節が変わると、守る glob も lock の時と違う。lock の glob だけを見て通さない
        if relockable(d, s):
            out.append(f"物差しが lock の後に変わった。`autopilot.py lock {d}` を打ち直す")
        else:  # lock は断るので、打ち直しを案内しない
            out.append("物差しが承認していない形に変わった。spec.md の物差しの節を承認の時点に戻す"
                       "（物差しを変えるなら、spec を直して承認し直してから lock する）")
    for path in sorted(set(rec["files"]) | set(now) | set(dirty)):
        if path not in rec["files"]:
            out.append(f"守るファイル {path} が lock（{sha[:8]}）の後に増えた。戻す: git rm {path}")
        elif path not in now:
            out.append(f"守るファイル {path} が lock（{sha[:8]}）の後に消えた。戻す: git checkout {sha} -- {path}")
        elif now[path] != rec["files"][path] or path in dirty:
            out.append(f"守るファイル {path} が lock（{sha[:8]}）の後に変わった。戻す: git checkout {sha} -- {path}")
    return out


def relockable(d, s):
    """lock を打ち直せる（最後の lock の後に承認し直し、spec.md が承認の時点のまま）か。"""
    return (s.get("approved_at") or 0) > s["ruler"]["at"] and building.sha(d) == s.get("spec_sha256")


def lock(d):
    """R2〜R4。(ERROR の一覧, NOTE の一覧)。ERROR のときは state.json を変えない。"""
    s = state.load_state(d)
    if s.get("phase") != "building":
        return [f"lock は自走中（building）の spec だけに打つ（phase={s.get('phase')}）"], []
    p = load(d)
    if p is None:
        return ["spec.md に「## 物差し」の節が無い spec は lock しない"], []
    prev = s.get("ruler")
    if prev and (s.get("approved_at") or 0) <= prev["at"]:
        return ["物差しを変えるには spec を直して承認し直す（最後の lock の後に承認し直していないので、もう一度 lock しない）"], []
    if building.sha(d) != s.get("spec_sha256"):  # 最初の lock も打ち直しも、承認した spec.md の節だけを記録する（docs/adr/2026-12-12-ruler-lock-approved-only.md）
        return ["spec.md が承認の後に変わった。承認していない物差しは lock しない（spec.md を承認の時点に戻すか、承認し直す）"], []
    root, errors = stages.repo_root(d), []
    try:
        tracked = guard_files(root, p["guard"])
        dirty = dirty_guard(root, p["guard"])
    except (RuntimeError, OSError) as e:
        return [f"守るファイルを git で読めない（{e}）"], []
    errors += [f"守る: {g} に当たるファイルが HEAD に 1 つも無い（受入テストを commit するか、glob を直して承認し直す）" for g in p["guard"] if not any(hits([g], f) for f in tracked)]
    errors += [f"守るファイル {f} に commit していない変更がある。commit してから lock する" for f in dirty]
    known = set(((prev or {}).get("commands") or {}).values())
    before = regression.snapshot(root)
    for rid, (cmd, prior) in p["commands"].items():
        if prior or cmd in known:
            continue
        code, _ = regression.execute(cmd, root)
        if code is None:
            errors.append(f"{rid}: `{cmd}` が起動できないか {int(regression.limit())} 秒で終わらない（lock は受入テストが HEAD で落ちることを確かめる）")
        elif code == 0:
            errors.append(f"{rid}: `{cmd}` が HEAD で通った（終了コード 0）。受入テストは実装の前に落ちる形で commit する"
                          "（前から通る挙動なら、物差しの行に `（前から通る）` を足して承認し直す）")
    if regression.snapshot(root) != before:
        errors.append("コマンドを回す間に HEAD か commit していない tracked の変更が変わった。もう一度 lock する")
    if errors:
        return errors, []
    s = state.load_state(d)  # コマンドを回す間に、ほかの書き手が足した変更を上書きしない
    changed = sorted(f for f in set(tracked) | set(((prev or {}).get("files") or {})) if tracked.get(f) != ((prev or {}).get("files") or {}).get(f))
    history = list((prev or {}).get("history") or []) + ([{k: v for k, v in prev.items() if k not in ("history", "green")}] if prev else [])
    s["ruler"] = {"at": time.time(), "sha": before[0], "section_sha256": p["sha256"], "commands": {r: c for r, (c, _) in p["commands"].items()},
                  "globs": p["guard"], "files": tracked, "history": history}
    state.save_state(d, s)
    notes = [f"前の lock から中身が変わった守るファイル: {', '.join(changed)}"] if prev and changed else []
    return [], notes + [f"lock した（HEAD {before[0][:8]}、守るファイル {len(tracked)} 本、コマンド {len(p['commands'])} 本）"]


def tail(output):
    lines = output.rstrip("\n").splitlines()[-TAIL_LINES:]
    return "\n".join("    " + line for line in lines)


def untracked_files(root):
    """spec の置き場の外の、未追跡のファイル（ignore 済みは git status に出ない）。"""
    lines = stages.git_lines(root, "status", "--porcelain", "--untracked-files=all", *stages.GATE_DIFF)
    return sorted(p for p in (e[3:].strip('"') for e in lines if e.startswith("?? ")) if not stages.SPEC_FILES.search(p))


def acceptance(d, root, rec, commands, run):
    """R6・R7。run が偽なら green の sha だけを読み、真なら全コマンドを HEAD で回して、全部 0 なら green を残す。"""
    head = head_of(root)
    if not run:
        green = rec.get("green") or {}
        return [] if green.get("sha") == head else [f"今の HEAD（{head[:8]}）で受入テストが全部通った記録が無い。`autopilot.py check {d}` を打つ（Stop hook と ready は受入テストを回さない）"]
    before = regression.snapshot(root)
    if before[1]:
        return [f"spec の置き場の外に commit していない tracked の変更がある（{', '.join(x[3:] for x in before[1])}）。受入テストを回さない。commit してから打つ"]
    untracked = untracked_files(root)
    if untracked:  # 未追跡の実装は HEAD に無いのに、作業ツリーでは受入テストが通ってしまう
        return [f"spec の置き場の外に commit していない未追跡のファイルがある（{', '.join(untracked)}）。受入テストを回さない。commit してから打つ"]
    errors = []
    for rid, cmd in commands.items():
        code, output = regression.execute(cmd, root)
        if code is None:
            errors.append(f"{rid}: 受入テスト `{cmd}` が起動できないか {int(regression.limit())} 秒で終わらない")
        elif code != 0:
            errors.append(f"{rid}: 受入テスト `{cmd}` が終了コード {code} で終わった。出力の最後の {TAIL_LINES} 行:\n{tail(output)}")
    if regression.snapshot(root) != before:
        errors.append("受入テストを回す間に HEAD か commit していない tracked の変更が変わったので、通ったことを記録しない。もう一度 check を打つ")
    s = state.load_state(d)  # 回す間に、ほかの書き手が足した変更を上書きしない
    if s.get("ruler"):
        if errors:
            s["ruler"].pop("green", None)
        else:
            s["ruler"]["green"] = {"sha": before[0], "at": time.time()}
        state.save_state(d, s)
    return errors


def escape_errors(root, start, tip, files, allowed):
    """R9。変えたファイル（files）ごとに、起点と tip の中身で逃げ道の文字列の件数を比べ、増えていれば ERROR。"""
    files = [f for f in files if not SPEC_DOCS.search(f) and not hits(allowed, f)]
    try:
        blobs = read_blobs(root, [f"{tip}:{f}" for f in files] + ([f"{start}:{f}" for f in files] if start else []))
    except (RuntimeError, ValueError, IndexError) as e:
        return [f"逃げ道の形を数えるために git でファイルを読めない（{e}）"]
    text = lambda b: (b or b"").decode("utf-8", errors="replace")  # noqa: E731
    out = []
    for f in files:
        if blobs[f"{tip}:{f}"] is None:
            continue
        new, old = text(blobs[f"{tip}:{f}"]), text(blobs.get(f"{start}:{f}") if start else None)
        old_lines = set(old.splitlines())
        for word, pattern in ESCAPES.items():
            n0, n1 = len(pattern.findall(old)), len(pattern.findall(new))
            if n1 <= n0:
                continue
            rows = [(i, line) for i, line in enumerate(new.splitlines(), 1) if pattern.search(line)]
            line = next((i for i, row in rows if row not in old_lines), rows[0][0])
            out.append(f"{f}:{line} に `{word}` が増えた（起点 {n0} 件 → {n1} 件）。外すか、spec の `- 逃げ道の許可:` に `{f}（<理由>）` を書いて承認を受ける")
    return out


def errors(d, s, run, changed_files):
    """R6〜R9。(lock の有無 → 受入テストの結果 → 逃げ道の形) の順。節が無い・building でない spec は空（R10）。
    changed_files(root, start, tip) は、この spec が変えたファイル（取り込んだ既定のブランチだけが変えたファイルを除く）を返す。"""
    p = load(d) if s.get("phase") == "building" else None
    if p is None:
        return []
    root, rec, out = stages.repo_root(d), s.get("ruler"), []
    commands = {rid: cmd for rid, (cmd, _) in p["commands"].items()}
    if commands and not rec:
        out.append(f"受入テストを commit してから `autopilot.py lock {d}` を打つ（物差しの lock が無い）")
    elif commands:
        out += acceptance(d, root, rec, commands, run)
    try:
        tip = head_of(root)
        out += escape_errors(root, s.get("start"), tip, changed_files(root, s.get("start"), tip), p["escape"])
    except RuntimeError as e:
        out.append(f"この spec が変えたファイルを git で引けない（{e}）")
    return out
