"""QA の方向性の段（手元で実物・デプロイ後・代役）と、段ごとの証拠の要求（lint と check が読む）。

段は QA の方向性の表の 2 列目に書く（`| R1 | 手元で実物 | 確かめ方 | 合格基準 |`）。選ぶ順は次のとおり。
- 手元で実物（既定）: 手元から本物の道具・API・runtime を動かす。マージ前に本番で一時的な資源を作って試す形も含む
- デプロイ後: 手元では確かめられない要件だけ。`- 手元でできない理由: R<n>（<理由>）` を書く
- 代役: 実物が手元にもデプロイ後にも無いときだけ。`- 代役の理由: R<n>（<理由>）` を書き、人が承認で見る
手元で実物とデプロイ後の pass は、実行の出力を spec のディレクトリの `evidence/<要件>.txt` に残す。どちらも `$ <コマンド>` の行と
その出力が要る。手元で実物の出力は、頭の `- commit:` が、その要件を最後に確かめた評価役の巡の tip のもの（spec の置き場の外が tip と同じ commit も含む）だけを数える。デプロイ後の出力は、最後のマージの commit のデプロイが通った後に書き、頭に `- commit: <その sha>` と
`- 結果: Confirmed` を 1 本ずつ書いたものだけを数える。unverified は、`- unverified の承認: R<n>（<理由>）` の行か、
その要件を積んだ park があるときだけ通す。行の形だけを読み、自由文は解釈しない。
"""
import re
import subprocess
from pathlib import Path

import carry

LOCAL, DEPLOYED, STAND_IN = "手元で実物", "デプロイ後", "代役"
STAGES = (LOCAL, DEPLOYED, STAND_IN)
STAGE_ROW = re.compile(r"^\|\s*(R\d+)\s*\|\s*([^|]*?)\s*\|", re.M)
REASON = re.compile(r"^- (手元でできない理由|代役の理由|unverified の承認):[ \t]*(R\d+)[ \t]*（[^）\s][^）]*）[ \t]*$", re.M)
QA_ROW4 = re.compile(r"^\|\s*(R\d+)\s*\|[^|]*\|[^|]*\|([^|]*)\|", re.M)  # | 要件 | 段 | 確かめ方 | 合格基準 |
COMMAND = re.compile(r"^\$ \S")
READ_CAP = 256 * 1024  # Stop hook の時間の上限に収めるため、証拠は頭だけを読む
REASON_ANY = re.compile(r"^- (手元でできない理由|代役の理由|unverified の承認):.*$", re.M)
PURPOSE_ANY = re.compile(r"^- 目的の確かめ:.*$", re.M)
PURPOSE = re.compile(r"^- 目的の確かめ:[ \t]*(?:(R\d+)|マージ後（[^）\s][^）]*）)[ \t]*$")
PIPE = re.compile(r"(?<!\\)\|")  # GFM の表のセルの区切り。すぐ前に `\` のある縦棒は区切らない（`\\|` も GFM は区切らない）
GFM_WS = " \t\r\f\v"  # GFM がセルの前後から除く空白（全角の空白などは除かれず、人に見える）
DELIM_CELL = re.compile(r":?-+:?")
REQ_ID = re.compile(r"R\d+")
COMMENT_OPEN = re.compile(r" {0,3}<!--")  # GFM の HTML のコメントのブロックの始まり（`-->` のある行まで続き、表もここで切れる）
METHOD_HEAD = ["要件", "作り方", "満たすか"]
FULFIL = re.compile(r"^\s*(?:(全部)|一部（([^）\s][^）]*)）)\s*$")
RELAX_ANY = re.compile(r"^- 緩めた案:.*$", re.M)
RELAX = re.compile(r"^- 緩めた案:[ \t]*(R\d+)（([^。）]+)。得るもの:[ \t]*([^。）\s][^。）]*)。失うもの:[ \t]*([^）\s][^）]*)）[ \t]*$")
NEEDS = {DEPLOYED: "手元でできない理由", STAND_IN: "代役の理由"}

# autopilot.py と deploy.py が借りる spec の文の読み取りと repo の場所（下の層に置き、autopilot.py に依らない）
TEST_PATH = re.compile(r"(^|/)(tests?|__tests__)/|(^|/)test_[^/]*$|_test\.[^/]+$|\.(test|spec)\.[^/]+$")
NOT_CODE = re.compile(r"(^|/)docs/|^\.autopilot-qa/")  # テストと docs/ の下は数えない。.md は docs/ の外なら数える（skill・agent など .md が本体の repo があるため）
REQ = re.compile(r"^- (R\d+):\s*(\S.*)$", re.M)
BUDGET = re.compile(r"^- 予算:\s*(\d+)\s*分\s*$", re.M)
POST_BUDGET = re.compile(r"^- マージ後の予算:\s*(\d+)\s*分\s*$", re.M)
COMMENT = re.compile(r"^\s*<!--.*-->\s*$")
COMMENT_BLOCK = re.compile(r"<!--.*?-->", re.S)
QA_ROW = re.compile(r"^\|\s*(R\d+)\s*\|\s*(pass|fail|unverified)\s*\|(.*)\|\s*$")  # 証拠の欄は 1 つの (.*) にし、前後の空白は check で除く（空白の分け方で後戻りしない）
SIZE_LINE = re.compile(r"^- 大きさ:[ \t]*([SML])[ \t]*$", re.M)
SIZE_ANY = re.compile(r"^- 大きさ:.*$", re.M)
SESSION_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}")  # 先頭は英数字（見回り役が claude の引数に置くので、option と読まれない形だけを受ける。ladder.py も autopilot に依らず使う）
SPEC_FILES = re.compile(r"^docs/(?:specs|adr)/|^\.autopilot-qa/")
TASK = re.compile(r"^- \[( |x|X)\] (T\d+):(?:.*\])?[^\[\]]*\[([^\]]*)\]\s*$")  # 最後の ] の前の [ ... ] を、行の長さに比例して読む
MAX_REWORKS = 2  # references/dead-end.md の段: 作り直しは要件ごとに 2 回


def run_git(cwd, args, text=True):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=text)


def try_git(cwd, args, text=True):
    """git を呼ぶ。git を呼べない（PATH に無いなど）なら None。"""
    try:
        return run_git(cwd, args, text)
    except OSError:
        return None


def repo_root(start):
    try:
        out = run_git(start, ["rev-parse", "--show-toplevel"])
    except OSError:
        return Path(start)
    return Path(out.stdout.strip()) if out.returncode == 0 else Path(start)


def masked(d, text):
    """手元のパス（repo の root、git の dir、ホーム）を `<repo>`・`<git-dir>`・`~` に替える。理由は state.json（利用する repo では commit されうる）と人への報告に残るため。"""
    root = repo_root(d)
    out = try_git(root, ["rev-parse", "--git-common-dir"])  # linked worktree の git の stderr は main 側の git の dir を指す
    common = (root / out.stdout.strip()).resolve() if out and out.returncode == 0 and out.stdout.strip() else None
    marks = [(root, "<repo>"), (Path.home(), "~")]
    if common:
        marks.append((common.parent, "<repo>") if common.name == ".git" else (common, "<git-dir>"))  # bare・submodule は git の dir そのもの
    pairs = {(v, mark) for p, mark in marks for v in (str(p), str(p.resolve()))}
    for v, mark in sorted(pairs, key=lambda x: len(x[0]), reverse=True):  # 長い（内側の）パスから替える
        text = re.sub(re.escape(v) + r"(?![\w.-])", lambda _, m=mark: m, text)  # 名前の続く別のディレクトリ（repo2 など）は替えない
    return text


def strip_multiline_comments(text):
    """tasks.md・qa.md を行ごとに読む前に、改行を含むコメント（`<!--` から最初の `-->` まで）を、行の中のどこで開き・閉じても外す。
    1 行で閉じるコメントは外さない（行の全体なら TASK・QA_ROW に当たらず、行の途中なら外すと check が形の誤りにする行が当たる）。
    閉じていない `<!--` から後ろは外さない（COMMENT_BLOCK と同じ）。`-->` が無ければ後ろの `<!--` も閉じないので、そこで止めて行数に比例して読む。"""
    out, pos = [], 0
    while (start := text.find("<!--", pos)) != -1 and (end := text.find("-->", start + 4)) != -1:
        end += 3
        out.append(text[pos:start] if "\n" in text[start:end] else text[pos:end])
        pos = end
    return "".join(out) + text[pos:]


def comment_spans(text):
    """HTML のコメントのブロック（行頭の COMMENT_OPEN から `-->` を含む行まで。閉じなければ文書の終わりまで）の (始まり, 終わり) の一覧。
    行は改行（LF）だけで分ける（正規表現の `^` と同じ位置で数える）。"""
    spans, pos, start = [], 0, None
    for line in text.split("\n"):
        if start is None and COMMENT_OPEN.match(line):
            start = pos
        if start is not None and "-->" in line:
            spans.append((start, pos + len(line)))
            start = None
        pos += len(line) + 1
    return spans + ([(start, len(text))] if start is not None else [])


def headings(text, pattern, pos=0):
    """text の pos 以降の pattern（`re.M` で `^## ` から始まるもの）の当たりのうち、コメントのブロックの外にある行だけを順に返す。"""
    spans = comment_spans(text)
    return [m for m in pattern.finditer(text, pos) if not any(a <= m.start() < b for a, b in spans)]


def section_span(text, name):
    """`## <name>` の節の本文の (始まり, 終わり) の位置（見出しの行の終わりから、次の見出しの始まり）。コメントのブロックの中の見出しは読まない。無ければ None。"""
    first = next(iter(headings(text, re.compile(rf"^## {re.escape(name)}\s*$", re.M))), None)
    if first is None:
        return None
    nxt = next(iter(headings(text, re.compile(r"^## ", re.M), first.end())), None)
    return first.end(), nxt.start() if nxt else len(text)


def section(text, name):
    span = section_span(text, name)
    return None if span is None else text[span[0]:span[1]]


def classify(text, kinds):
    """全行を、空行・1 行のコメント・kinds（名前→正規表現）のどれか 1 つに分ける。
    (受けた行の (名前, match) の一覧, 分けられない行の一覧) を返す。読み飛ばしは kinds の宣言だけで決まる。"""
    kept, bad = [], []
    for line in text.splitlines():
        if not line.strip() or COMMENT.match(line):
            continue
        for name, pattern in kinds:
            m = pattern.match(line)
            if m:
                kept.append((name, m))
                break
        else:
            bad.append(line.strip())
    return kept, bad


def requirement_lines(text):
    """要件の節を読み、(要件の (id, 本文) の一覧, 読めない行の一覧) を返す。"""
    kept, bad = classify(section(text, "要件") or "", [("req", REQ)])
    return [m.groups() for _, m in kept], bad


def requirements(text):
    return dict(requirement_lines(text)[0])


def stated_size(constraints):
    """「## 制約」の大きさの行を読み、(大きさ, ERROR) を返す。行が無ければ (None, None)。1 行だけで `- 大きさ: <S|M|L>` の形のものだけを受ける。"""
    lines = SIZE_ANY.findall(constraints)
    if not lines:
        return None, None
    if len(lines) > 1:
        return None, f"大きさの行が {len(lines)} 行ある（`- 大きさ: <S|M|L>` を 1 行だけ書く）"
    m = SIZE_LINE.match(lines[0])
    if not m:
        return None, f"大きさの行の形が読めない（`- 大きさ: <S|M|L>` だけを書く）: {lines[0]}"
    return m.group(1), None


def git_lines(root, *args):
    """git の出力を NUL 区切りで読む。失敗したら例外を投げる（数えられないまま通さない）。"""
    out = run_git(root, ["-c", "core.quotePath=false", args[0], "-z", *args[1:]])
    if out.returncode not in (0, 1):
        raise RuntimeError(out.stderr.strip() or f"git {args[0]} が {out.returncode} で終わった")
    return [f for f in out.stdout.split("\0") if f]


def budgets(text):
    """(予算, マージ後の予算) を、制約の節からコメントを除いて読む（lint・approve・preflight の読み手はこれだけ）。
    予算が無ければ (None, None)。マージ後の予算が無ければ予算と同じ。"""
    body = COMMENT_BLOCK.sub("", section(text, "制約") or "")
    m, post = BUDGET.search(body), POST_BUDGET.search(body)
    if not m:
        return None, None
    return int(m.group(1)), int(post.group(1)) if post else int(m.group(1))


def only_tests_and_docs(root, a, b):
    try:
        changed = git_lines(root, "diff", "--name-only", "--no-renames", "--ignore-submodules=none", f"{a}..{b}")
    except RuntimeError:
        return False
    return all(TEST_PATH.search(f) or NOT_CODE.search(f) or same_code(root, a, b, f) for f in changed)


LINE_COMMENT_FILES = (".tf", ".hcl")  # 行全体のコメント（# と //）だけを外して比べる拡張子。ほかの言語は文字列・指令のコメントと見分けられないので比べない


def code_of(root, rev, path):
    """行全体のコメント・空行・行末の空白を除いた行（字下げと行の中の空白は残す）。比べない拡張子・heredoc のあるファイル・読めないなら None。"""
    if Path(path).suffix not in LINE_COMMENT_FILES:
        return None
    out = run_git(root, ["show", f"{rev}:{path}"], text=False)
    if out.returncode != 0:
        return None
    try:
        text = out.stdout.decode("utf-8")
    except UnicodeDecodeError:
        return None
    if "<<" in text or "/*" in text:
        return None  # heredoc の中の # の行はコメントでなく、block comment の中の # は */ を隠せる
    return [line.rstrip() for line in text.split("\n") if line.strip() and not LINE_ONLY_COMMENT.match(line)]


LINE_ONLY_COMMENT = re.compile(r"^\s*(#|//)(?![^\n]*([:=]|ignore|skip|nolint))")  # tflint-ignore: や checkov:skip= のような指令はコードとして残す


def same_code(root, a, b, path):
    """a と b で、コメントと空白を除いた中身が同じか（評価の後のコメントだけの直しを、コードの変更に数えない）。"""
    before = code_of(root, a, path)
    if before is None or before != code_of(root, b, path):
        return False
    return not run_git(root, ["diff", "--summary", f"{a}..{b}", "--", path]).stdout.strip().startswith("mode change")  # 実行権の変更も数える


def plan(text):
    """({要件: 段}, {(理由の種類, 要件)}, 形の読めない理由の行)。段の列が無い旧い表は {}。"""
    body = COMMENT_BLOCK.sub("", section(text, "QA の方向性") or "")
    header = next((line for line in body.splitlines() if line.startswith("|")), "")
    stages = dict(STAGE_ROW.findall(body)) if re.match(r"^\|\s*要件\s*\|\s*段\s*\|", header) else {}
    reasons = {(m.group(1), m.group(2)) for m in REASON.finditer(body)}
    bad = [m.group(0) for m in REASON_ANY.finditer(body) if not REASON.match(m.group(0))]
    return stages, reasons, bad


def purpose_errors(text, reqs):
    """目的の確かめの行: QA の方向性にちょうど 1 本、`R<n>`（要件にある番号）か `マージ後（<確かめ方>）`。"""
    rows = PURPOSE_ANY.findall(COMMENT_BLOCK.sub("", section(text, "QA の方向性") or ""))
    if len(rows) != 1:
        return [f"QA の方向性の `- 目的の確かめ:` の行が {len(rows)} 本ある（`- 目的の確かめ: R<n>` か `- 目的の確かめ: マージ後（<確かめ方>）` をちょうど 1 本書く）"]
    m = PURPOSE.match(rows[0])
    if not m:
        return [f"目的の確かめの行の形が読めない（`- 目的の確かめ: R<n>` か `- 目的の確かめ: マージ後（<確かめ方>）`）: {rows[0]}"]
    return [f"目的の確かめの {m.group(1)} は要件に無い"] if m.group(1) and m.group(1) not in reqs else []


def gfm_cells(line):
    """GFM の表の 1 行を、前後の空白を除いたセルに分ける（先頭と末尾の縦棒は任意）。4 つ以上の字下げの行は GFM では表の行でない（コード）ので None。"""
    lead = line[:len(line) - len(line.lstrip(" \t"))]
    if len(lead.expandtabs(4)) >= 4:
        return None
    s = line.strip(GFM_WS)
    s = s[1:] if s.startswith("|") else s
    s = s[:-1] if s.endswith("|") and not s.endswith("\\|") else s
    return [c.strip(GFM_WS) for c in PIPE.split(s)]


def is_delim(line):
    cells = gfm_cells(line)
    return cells is not None and all(DELIM_CELL.fullmatch(c) for c in cells)


def method_lines(body):
    """節の行を GFM の読み方で分け、(表の本文の行, 緩めた案の行, ERROR の一覧) を返す。
    節の行は、空行・コメント・表（見出し・区切り・本文）・`- 緩めた案:` の行のどれかで、どれでもない行は ERROR にする（形で選んで残りを捨てない）。
    表の本文は、見出しと区切りの後から、空行・コメント・緩めた案の行までの行を全部とする（GFM は縦棒の無い行も本文の行として描く）。"""
    lines, rows, relax, errors = body.splitlines(), [], [], []
    i, in_table = 0, False
    while i < len(lines):
        line, i = lines[i], i + 1
        if COMMENT_OPEN.match(line):
            while "-->" not in line and i < len(lines):
                line, i = lines[i], i + 1
            if "-->" not in line:
                errors.append("「## 要件と作り方」のコメントが節の中で閉じていない（`-->` で閉じる。閉じないと、後ろの見出しと表が隠れて読めない）")
            elif line.split("-->", 1)[1].strip(GFM_WS):
                errors.append(f"「## 要件と作り方」の読めない行（`-->` の後ろに文字がある）: {line.strip()}")
            in_table = False
        elif not line.strip(GFM_WS):
            in_table = False
        elif RELAX_ANY.match(line):
            relax.append(line)
            in_table = False
        elif in_table:
            rows.append(line)
        elif i < len(lines) and is_delim(lines[i]) and (head := gfm_cells(line)) is not None:
            if head != METHOD_HEAD:
                errors.append(f"「## 要件と作り方」の表の見出しが `| 要件 | 作り方 | 満たすか |` でない: {line.strip()}")
            if len(gfm_cells(lines[i])) != len(METHOD_HEAD):
                errors.append(f"「## 要件と作り方」の表の区切りの行のセルが 3 つでない: {lines[i].strip()}")
            i, in_table = i + 1, True
        else:
            errors.append(f"「## 要件と作り方」の読めない行（表の見出し・区切り・行と `- 緩めた案:` の行だけを書く。説明は「## 作り方」に書く）: {line.strip()}")
    return rows, relax, errors


def method_table(text, reqs):
    """「## 要件と作り方」の表と緩めた案を読み、(ERROR の一覧, NOTE の一覧) を返す。一部だけの要件は、満たせない点と緩めた案を NOTE に出す。"""
    body = section(text, "要件と作り方")
    if body is None:
        return ["「## 要件と作り方」の節が無い（`| 要件 | 作り方 | 満たすか |` の表に、要件ごとに 1 行書く）"], []
    heads = len(headings(text, re.compile(r"^## 要件と作り方\s*$", re.M)))
    rows, relax_lines, errors = method_lines(body)
    errors = ([f"「## 要件と作り方」の節が {heads} つある（1 つにまとめる）"] if heads > 1 else []) + errors
    notes, partial, seen = [], {}, set()
    for line in rows:
        cells = gfm_cells(line)
        if cells is None or not REQ_ID.fullmatch(cells[0]):
            errors.append(f"「## 要件と作り方」の行の要件のセルが `R<n>` でない（番号だけを書き、太字・コード・字下げにしない）: {line.strip()}")
            continue
        rid = cells[0]
        if rid not in reqs:
            errors.append(f"「## 要件と作り方」の {rid} は要件に無い")
        elif rid in seen:
            errors.append(f"「## 要件と作り方」に {rid} の行が 2 行ある")
        seen.add(rid)
        if len(cells) != len(METHOD_HEAD):
            errors.append(f"「## 要件と作り方」の {rid} の行のセルが 3 つでない（作り方の縦棒は `\\|` にする）: {line.strip()}")
            continue
        m = FULFIL.match(cells[2])
        if not m:
            errors.append(f"{rid} の満たすかが読めない（`全部` か `一部（<満たせない点>）`）: {cells[2]}")
        elif m.group(2):
            partial[rid] = m.group(2)
    errors += [f"「## 要件と作り方」に {rid} の行が無い" for rid in reqs if rid not in seen]
    relaxed = {}
    for line in relax_lines:
        m = RELAX.match(line)
        if not m:
            errors.append(f"緩めた案の行の形が読めない（`- 緩めた案: R<n>（<緩めた要件>。得るもの: <…>。失うもの: <…>）`）: {line}")
        elif m.group(1) not in reqs:
            errors.append(f"緩めた案の {m.group(1)} は要件に無い")
        else:
            relaxed[m.group(1)] = m.groups()[1:]
    for rid, point in partial.items():
        if rid not in relaxed:
            errors.append(f"{rid} は一部だけ満たすので、「## 要件と作り方」に `- 緩めた案: {rid}（<緩めた要件>。得るもの: <…>。失うもの: <…>）` を書く")
        else:
            what, gain, loss = relaxed[rid]
            notes.append(f"{rid} は一部だけ満たす。満たせない点: {point}。緩めた案: {what}（得るもの: {gain}。失うもの: {loss}）")
    return errors, notes


def lint(text, reqs):
    errors = purpose_errors(text, reqs)
    stages, reasons, bad = plan(text)
    if not stages:
        return errors + ["「## QA の方向性」の表に段の列が無い（`| 要件 | 段 | 確かめ方 | 合格基準 |`。段は " + "・".join(STAGES) + "）"]
    for rid in reqs:
        stage = stages.get(rid)
        if stage is not None and stage not in STAGES:
            errors.append(f"{rid} の段が読めない（{'・'.join(STAGES)} のどれか。今は「{stage}」）")
        if stage in NEEDS and (NEEDS[stage], rid) not in reasons:
            errors.append(f"{rid} は段が{stage}なので、QA の方向性に `- {NEEDS[stage]}: {rid}（<理由>）` を書く")
    body = COMMENT_BLOCK.sub("", section(text, "QA の方向性") or "")
    errors += [f"{rid} の合格基準が unverified なので、QA の方向性に `- unverified の承認: {rid}（<理由>）` を書く"
               for rid, criteria in QA_ROW4.findall(body) if "unverified（" in criteria and ("unverified の承認", rid) not in reasons]
    errors += [f"理由の行の形が読めない（`- <種類>: R<n>（<理由>）`）: {line}" for line in bad]
    errors += [f"{kind} の {rid} は要件に無い" for kind, rid in sorted(reasons) if rid not in reqs]
    return errors


def deployed_reqs(text):
    """段がデプロイ後の要件。段の列が無い旧い spec は、全部をデプロイ後として扱う（マージ後の QA を省かない）。"""
    stages, _, _ = plan(text)
    reqs = requirements(text)
    return [r for r in reqs if stages.get(r, DEPLOYED) == DEPLOYED] if stages else list(reqs)


def read_head(f):
    with open(f, "rb") as fh:
        return fh.read(READ_CAP).decode("utf-8", errors="replace")


def ran(text):
    """実行の出力の形: `$ <コマンド>` の行と、その後の空でない出力の行。"""
    seen = False  # 後ろから読み、出力の行を見た後に `$ ` の行があれば実行の形
    for line in reversed(text.splitlines()):
        if COMMAND.match(line):
            if seen:
                return True
        elif line.strip():
            seen = True
    return False


def head_rows(text):
    """先頭から続く `- <キー>: <値>` の行（頭の宣言）。[(キー, 値)]。"""
    rows = []
    for line in text.splitlines():  # 正規表現を使わない（値の長い空白で後戻りしない）
        key, colon, value = line[2:].partition(":") if line.startswith("- ") else ("", "", "")
        if not colon or not key or key[0].isspace() or "：" in key:
            break
        rows.append((key, value.strip(" \t")))
    return rows


def approved(text, rid):
    return ("unverified の承認", rid) in plan(text)[1]


def declared_for(text, merge_sha):
    """デプロイ後の evidence の頭の宣言: `- commit: <最後のマージの sha（7 字以上の頭か全部）>` と `- 結果: Confirmed` がちょうど 1 本ずつ。
    頭の外の宣言・2 本以上・ほかの値は通さない。"""
    rows = head_rows(text)
    commits = [v for k, v in rows if k == "commit"]
    results = [v for k, v in rows if k == "結果"]
    if len(commits) != 1 or len(results) != 1 or results[0] != "Confirmed" or not merge_sha:
        return False
    return same_commit(commits[0], merge_sha)


def same_commit(c, sha):
    return bool(c and sha) and (c == sha or (len(c) >= 7 and sha.startswith(c)))


GIT_TIMEOUT_SEC = 5  # Stop hook の予算（20 秒）に収めるため、git の 1 回ごとに切る
FULL_SHA = re.compile(r"^[0-9a-f]{40}([0-9a-f]{24})?$")


def same_outside_as(root, commit, sha):
    """`- commit:` の値と巡の sha の間で、spec の置き場の外のファイルが同じ。値は rev-parse で commit の sha に引き当て、
    引き当てた完全な sha だけを diff に渡す（値を option として読ませない）。git が 0 以外・引き当たらない場合は False、
    timeout は TimeoutExpired をそのまま上げる（呼び出し側が残りの巡を試さずに落とす）。"""
    try:
        found = subprocess.run(["git", "rev-parse", "--verify", "--quiet", "--end-of-options", f"{commit}^{{commit}}"],
                               cwd=root, capture_output=True, text=True, timeout=GIT_TIMEOUT_SEC)
        resolved = found.stdout.strip()
        if found.returncode != 0 or not FULL_SHA.match(resolved):
            return False
        same = subprocess.run(["git", "diff", "--quiet", resolved, sha, "--", *carry.OUTSIDE],
                              cwd=root, capture_output=True, timeout=GIT_TIMEOUT_SEC)
    except subprocess.TimeoutExpired:
        raise
    except (OSError, subprocess.SubprocessError):
        return False
    return same.returncode == 0


def checked_in_review(text, mtime, rid, reviews, approved_at, root):
    """手元で実物の出力が、今の承認の評価役の巡に結び付くか: 頭の `- commit:` が、その要件が最後に high になった巡より後の巡の sha の
    どれか（または、その巡の sha との間で spec の置き場の外が同じ commit）で、出力がその high の巡（無ければ承認）より後に書かれている。
    前の承認・fail の巡の出力は通らない。"""
    commits = [v for k, v in head_rows(text) if k == "commit"]
    if len(commits) != 1:
        return False
    last_high = max((i for i, r in enumerate(reviews) if rid in (r.get("high") or [])), default=-1)
    since = float(reviews[last_high].get("at", 0)) if last_high >= 0 else float(approved_at or 0)
    if mtime <= since:
        return False
    counted = reviews[last_high + 1:]
    if any(same_commit(commits[0], r.get("sha")) for r in counted):
        return True
    try:  # 新しい巡から当て、最初に同じと分かった巡で止める
        return any(r.get("sha") and same_outside_as(root, commits[0], r["sha"]) for r in reversed(counted))
    except subprocess.TimeoutExpired:
        return False


def _local_error(d, rid, reviews, approved_at, root):
    """段が手元で実物の要件の証拠の検査。最初に当たったエラーの文か None。"""
    f = d / "evidence" / f"{rid}.txt"
    if not f.is_file() or f.stat().st_size == 0:
        return f"{rid} は段が{LOCAL}なので、実行の出力を {d.name}/evidence/{rid}.txt に残す（空でないファイル）"
    if not ran(read_head(f)):
        return f"{rid} の {d.name}/evidence/{rid}.txt に、実行したコマンドの行（`$ <コマンド>`）とその出力が無い"
    if not checked_in_review(read_head(f), f.stat().st_mtime, rid, list(reviews), approved_at, root):
        return (f"{rid} の evidence/{rid}.txt の頭の `- commit:` が、{rid} を最後に確かめた評価役の巡の tip でない"
                "（前の承認か fail の巡の出力。確かめ直して、渡された tip を頭に書いて書き直す）")
    return None


def _deployed_error(d, rid, deployed_at, merge_sha, no_deploy=False):
    """段がデプロイ後の要件の証拠の検査（baseline〔R<n>.baseline.txt など〕と分けて R<n>.txt を見る）。最初に当たったエラーの文か None。
    no_deploy（デプロイの起動が「なし」）なら、QA の起点はデプロイでなくマージの記録なので、文はマージで言う。"""
    f = d / "evidence" / f"{rid}.txt"
    if deployed_at is None:
        if no_deploy:
            return f"{rid} は段がデプロイ後なのに、最後のマージの記録が無い（pass にできない。マージした後に、その commit で確かめる）"
        return f"{rid} は段がデプロイ後なのに、最後のマージの commit のデプロイを確かめた記録が無い（pass にできない）"
    if not f.is_file() or f.stat().st_size == 0:
        return f"{rid} は段がデプロイ後なので、実環境の出力を {d.name}/evidence/{rid}.txt に残す（空でないファイル）"
    if f.stat().st_mtime <= deployed_at:
        if no_deploy:
            return f"{rid} の evidence/{rid}.txt がマージの前のもの。マージした commit で確かめ直して書き直す"
        return f"{rid} の evidence/{rid}.txt がデプロイの前のもの。デプロイの後に実環境で確かめ直して書き直す"
    if not declared_for(read_head(f), merge_sha):
        return (f"{rid} の evidence/{rid}.txt の頭に `- commit: <最後のマージの sha>` と `- 結果: Confirmed` が 1 本ずつ無い"
                "（Insufficient は fail、Inconclusive は unverified にする）")
    if not ran(read_head(f)):
        return f"{rid} の evidence/{rid}.txt に、実行したコマンドの行（`$ <コマンド>`）とその出力が無い"
    return None


def check(d, rows, parked_reqs, deployed_at, stage="all", merge_sha=None, reviews=(), approved_at=0, no_deploy=False):
    """qa.md の行（{要件: (結果, 証拠)}）に段ごとの要求を当てる。deployed_at は最後のマージの commit のデプロイが通った時刻か None。
    stage が pr（PR の前）なら、デプロイ後の要件はまだ確かめられないので unverified を通し、pass を落とす。
    段の列の無い旧い spec には当てない（承認したときの規則のまま）。"""
    text = (d / "spec.md").read_text(encoding="utf-8")
    stages, reasons, _ = plan(text)
    if not stages:
        return []
    errors = []
    root = repo_root(d)
    for rid, (result, _) in rows.items():
        stage_of = stages.get(rid)
        if stage_of == DEPLOYED and stage == "pr":
            if result == "pass":
                errors.append(f"{rid} は段がデプロイ後なので、PR の前は pass にしない（`unverified（デプロイ後に確かめる）`）")
            continue
        if result == "unverified" and ("unverified の承認", rid) not in reasons and rid not in parked_reqs:
            errors.append(f"{rid} は unverified だが、spec の `- unverified の承認: {rid}（<理由>）` も、"
                          f"その要件を積んだ park も無い（本物で確かめるか、積む）")
        if result != "pass" or stage_of not in (LOCAL, DEPLOYED):
            continue
        error = (_local_error(d, rid, reviews, approved_at, root) if stage_of == LOCAL
                 else _deployed_error(d, rid, deployed_at, merge_sha, no_deploy))
        if error:
            errors.append(error)
    return errors
