"""review の前提の判定（入力の表の読み取り、最後のレビューが今の HEAD を見たか、review を記録できる状態か）。stages・deploy のほかに scripts を import しない下の層。
overnight.py（dispatch・handoff）・autopilot.py の check と hooks/agent_gate.py が呼ぶ。"""
import re
from pathlib import Path

from deploy import head, stacked_head, stacked_prefix
import stages
from stages import SPEC_FILES, git_lines, only_tests_and_docs, repo_root

INPUT_HEAD = ["入力の種類", "例", "期待", "今の結果", "テスト"]
INPUT_NONE = re.compile(r"^- 入力の種類: なし（(.*)）$")


def _split(x):
    return [c.strip() for c in re.split(r"(?<!\\)\|", x.strip("|"))]


def _is_sep(x):
    return bool(re.fullmatch(r"\|[\s:|-]+\|", x))


def _shown(lines, n):
    return f"{n + 1} 行目: {lines[n] or '（空行）'}"


def _read_lines(path):
    """(行のリスト, 読めない理由)。読めれば理由は None。"""
    where = f"{path}"
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return [], f"{where} が無い。`| {' | '.join(INPUT_HEAD)} |` の表を書く"
    except (OSError, UnicodeDecodeError) as e:
        return [], f"{where} が読めない（{type(e).__name__}）"
    lines = [x.strip() for x in text.splitlines()]
    while lines and not lines[-1]:
        lines.pop()  # 空行はファイルの末尾にだけ許す
    return lines, None


def _shape_problems(lines, where):
    """表の形（見出し・区切り・表の外の行）の問題。形が読めれば []。"""
    if not lines:
        return [f"{where} に見出し `| {' | '.join(INPUT_HEAD)} |` の表が無い"]
    if _split(lines[0]) != INPUT_HEAD or not lines[0].startswith("|"):
        return [f"{where} の表が読めない（1 行目が見出し `| {' | '.join(INPUT_HEAD)} |` でない）: {_shown(lines, 0)}"]
    if len(lines) < 2 or not _is_sep(lines[1]):
        return [f"{where} の表が読めない（2 行目が区切りの行でない）: {_shown(lines, min(1, len(lines) - 1))}"]
    return _outside_problems(lines, where)


def _outside_problems(lines, where):
    # ファイルは表 1 つだけ。表の外の行（文・見出し・2 つ目の表・途中の空行）を見分けて読み飛ばさず、全部「読めない」で止める
    outside = [n for n in range(2, len(lines))
               if not (lines[n].startswith("|") and lines[n].endswith("|")) or _is_sep(lines[n]) or _split(lines[n]) == INPUT_HEAD]
    why = "表の外の行がある。ファイルは表 1 つだけにし、前の巡の行は同じ表に足し、補足は表の欄に書く"
    return [f"{where} の表が読めない（{why}）: {_shown(lines, n)}" for n in outside]


def _row(x):
    c = [v.strip("`") if k == 4 else v for k, v in enumerate(_split(x))]
    return dict(zip(INPUT_HEAD, c + [""] * (5 - len(c)))) | {"raw": x, "n": len(c)}


def _row_problem(r, where):
    empty = [k for k in INPUT_HEAD[:3] if not r[k]]
    if r["n"] != 5:
        return f"{where} の行の欄が 5 つでない: {r['raw']}"
    if empty:
        return f"{where} の {'・'.join(empty)} が空の行: {r['raw']}"
    if r["今の結果"] not in ("pass", "fail"):
        return f"{where} の今の結果が pass・fail でない行: {r['raw']}"
    return None


def _row_problems(rows, where):
    problems = []
    if len(rows) < 2:
        problems.append(f"{where} のデータの行が {len(rows)} 行しかない（2 行以上、落ちた入力と同じ処理を通るほかの種類を書く）")
    problems += [p for p in (_row_problem(r, where) for r in rows) if p]
    if rows and not any(r["今の結果"] == "fail" for r in rows):
        problems.append(f"{where} に今の結果が fail の行が 1 つも無い（落ちた入力の行は fail で書く）")
    return problems


def input_kinds(d, rid):
    """spec の inputs/<rid>.md を読む。(行のリスト, 問題のリスト, なしの行だけか)。行は 5 欄の辞書。"""
    path = Path(d) / "inputs" / f"{rid}.md"
    where = f"{path}"
    lines, unreadable = _read_lines(path)
    if unreadable:
        return [], [unreadable], False
    if len(lines) == 1 and (m := INPUT_NONE.match(lines[0])) and m.group(1).strip():
        return [], [], True
    shape = _shape_problems(lines, where)
    if shape:
        return [], shape, False
    rows = [_row(x) for x in lines[2:]]
    return rows, _row_problems(rows, where), False


def input_fail_errors(d, s):
    """R3: park に積んでいない要件の inputs/R<n>.md に今の結果が fail の行が残っていないか。"""
    parked = {p.get("req") for p in s.get("parked") or []}
    errors = []
    for f in sorted((Path(d) / "inputs").glob("R*.md")):
        if f.stem in parked:
            continue
        rows, problems, _ = input_kinds(d, f.stem)
        errors += [f"{f.stem} の入力の表に今の結果が fail の行が残っている: {r['raw']}。評価役を回し直して今の結果を書き換えさせる"
                   for r in rows if r["今の結果"] == "fail"]
        errors += [f"{f.stem} の入力の表が読めない（fail の行を見落とすので、評価役を回し直して書き直させる）: {x}" for x in problems if "1 つも無い" not in x]
    return errors


def review_errors(d, s):
    """最後のレビューが今の HEAD を見たか（テスト・文書だけの違いは許す）。check が読む。"""
    return input_fail_errors(d, s) + sha_errors(d, s)


def sha_errors(d, s):
    reviews = s.get("reviews") or []
    if not reviews or "sha" not in reviews[-1]:
        return []  # レビューが無いことは ladder_errors が言う。sha の無い旧い記録は今までどおり
    root = repo_root(d)
    pr_head = stacked_head(d, s)
    now = pr_head or head(root)  # 同じ worktree で後の spec のブランチに進んだ後は、PR の head で判定する
    if reviews[-1]["sha"] == now or only_tests_and_docs(root, reviews[-1]["sha"], now):
        return []
    if pr_head and stacked_prefix(root, reviews[-1]["sha"], pr_head, head(root)):
        return []  # stacked PR の前の PR（作業ブランチの履歴の中の commit）。今の HEAD と最後のレビューの違いがテスト・文書だけ
    merges = s.get("merges") or []
    if merges and merges[-1].get("rollback") and only_tests_and_docs(root, merges[-1].get("head"), now):
        return []  # 戻した PR は、spec のマージを戻したことを merged --rollback が git で確かめている
    return [f"最後のレビューの後に、テスト・文書の外のコードが変わった（{reviews[-1]['sha'][:8]}..{(now or '?')[:8]}）。"
            "overnight.py handoff を通して評価役を回し直す"]


def dirty_code(root):
    return [line[3:] for line in git_lines(root, "status", "--porcelain", "--untracked-files=all", *stages.GATE_DIFF)
            if not SPEC_FILES.search(line[3:].strip('"'))]


def dirty_message(root, dirty):
    """commit していないコードの誤りの文。submodule の中の変更は、中で commit するか submodule 側で除くと名指しする（GATE_DIFF は .gitmodules の ignore を上書きする）。"""
    try:
        subs = {line.split("\t", 1)[1] for line in git_lines(root, "ls-files", "-s") if line.startswith("160000 ")}
    except RuntimeError:
        subs = set()
    named = [p.strip('"') for p in dirty if p.strip('"') in subs]
    hint = (f"。submodule の中（{', '.join(named)}）の変更は、中で commit するか、ビルドの出力などは submodule の .gitignore か "
            "`git -C <path> rev-parse --git-path info/exclude` が示すファイルで除く") if named else ""
    return f"commit していないコードがある: {', '.join(dirty)}{hint}"


def closed_handoff(s, now):
    """最後の dispatch を閉じた handoff のうち、tip が now のもの。無ければ None（dispatch の番号の無い旧い記録は閉じていない）。"""
    n = len(s.get("dispatches") or []) - 1
    return next((h for h in reversed(s.get("handoffs") or []) if h.get("dispatch") == n and n >= 0 and h.get("tip") == now), None)


ROUND_CAP = 4  # 最後の承認の後の、high のあった評価役の巡の上限（要件によらない）


def high_rounds(s):
    """最後の承認の後の、high のあった巡の high（要件の番号の列）の列。承認し直しで reviews が空になり 0 から数え直す。"""
    return [r["high"] for r in s.get("reviews") or [] if r.get("high")]


def round_cap_errors(d, s):
    """high のあった巡が ROUND_CAP に届いていれば、その文と block のコマンドの 1 件の列。届いていなければ空。"""
    highs = high_rounds(s)
    if len(highs) < ROUND_CAP:
        return []
    return [f"最後の承認の後に、high のあった評価役の巡が {len(highs)} 巡になり、要件によらない上限（{ROUND_CAP} 巡）に届いた。直しを続けず、"
            f"`autopilot.py block {d} --req {highs[-1][0]} --reason \"評価役の high の巡が上限に届いた\" --evidence \"<巡ごとの high の要件と指摘>\"` で人に戻す"]


def rechecking(root, s, now):
    """確かめ直しの巡（承認の時点の HEAD が recheck に残っていて、この巡に dispatch が無い）で、承認の後に spec の置き場の外が変わっていない。
    git の timeout は受けない側に倒す。"""
    recheck = s.get("recheck")
    if not recheck or s.get("dispatches"):
        return False
    try:
        return stages.same_outside_as(root, recheck.get("tip"), now)
    except subprocess.TimeoutExpired:
        return False


def review_gate(d, s):
    """review の記録の前提: 今の HEAD で handoff が通っていて、commit していないコードが無い。(誤り, HEAD)。"""
    root = repo_root(d)
    now = head(root)
    if now is None or (closed_handoff(s, now) is None and not rechecking(root, s, now)):
        if now and s.get("recheck") and not s.get("dispatches"):
            return ("確かめ直しの巡が閉じた: 承認の後に、spec の置き場の外のファイルが変わったか、git で比べられない。"
                    "overnight.py dispatch から実装役に進める（または承認し直す）"), now
        return (f"最後の dispatch を、今の HEAD（{(now or '無い')[:8]}）で overnight.py handoff が閉じていない。"
                "実装役の報告を確かめてから評価役に進む"), now
    dirty = dirty_code(root)
    if dirty:
        return dirty_message(root, dirty), now
    return None, now
