"""review の前提の判定（入力の表の読み取り、最後のレビューが今の HEAD を見たか、review を記録できる状態か）。stages・deploy のほかに scripts を import しない下の層。
overnight.py（dispatch・handoff）・autopilot.py の check と hooks/agent_gate.py が呼ぶ。"""
import re
from pathlib import Path

from deploy import head, only_tests_and_docs
from stages import SPEC_FILES, git_lines, repo_root

INPUT_HEAD = ["入力の種類", "例", "期待", "今の結果", "テスト"]
INPUT_NONE = re.compile(r"^- 入力の種類: なし（(.*)）$")


def input_kinds(d, rid):
    """spec の inputs/<rid>.md を読む。(行のリスト, 問題のリスト, なしの行だけか)。行は 5 欄の辞書。"""
    path = Path(d) / "inputs" / f"{rid}.md"
    where = f"{path}"
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return [], [f"{where} が無い。`| {' | '.join(INPUT_HEAD)} |` の表を書く"], False
    except (OSError, UnicodeDecodeError) as e:
        return [], [f"{where} が読めない（{type(e).__name__}）"], False
    lines = [x.strip() for x in text.splitlines()]
    while lines and not lines[-1]:
        lines.pop()  # 空行はファイルの末尾にだけ許す
    if len(lines) == 1 and (m := INPUT_NONE.match(lines[0])) and m.group(1).strip():
        return [], [], True
    split = lambda x: [c.strip() for c in re.split(r"(?<!\\)\|", x.strip("|"))]  # noqa: E731
    sep = lambda x: bool(re.fullmatch(r"\|[\s:|-]+\|", x))  # noqa: E731
    shown = lambda n: f"{n + 1} 行目: {lines[n] or '（空行）'}"  # noqa: E731
    if not lines:
        return [], [f"{where} に見出し `| {' | '.join(INPUT_HEAD)} |` の表が無い"], False
    if split(lines[0]) != INPUT_HEAD or not lines[0].startswith("|"):
        return [], [f"{where} の表が読めない（1 行目が見出し `| {' | '.join(INPUT_HEAD)} |` でない）: {shown(0)}"], False
    if len(lines) < 2 or not sep(lines[1]):
        return [], [f"{where} の表が読めない（2 行目が区切りの行でない）: {shown(min(1, len(lines) - 1))}"], False
    # ファイルは表 1 つだけ。表の外の行（文・見出し・2 つ目の表・途中の空行）を見分けて読み飛ばさず、全部「読めない」で止める
    outside = [n for n in range(2, len(lines))
               if not (lines[n].startswith("|") and lines[n].endswith("|")) or sep(lines[n]) or split(lines[n]) == INPUT_HEAD]
    if outside:
        why = "表の外の行がある。ファイルは表 1 つだけにし、前の巡の行は同じ表に足し、補足は表の欄に書く"
        return [], [f"{where} の表が読めない（{why}）: {shown(n)}" for n in outside], False
    rows = []
    for x in lines[2:]:
        c = [v.strip("`") if k == 4 else v for k, v in enumerate(split(x))]
        rows.append(dict(zip(INPUT_HEAD, c + [""] * (5 - len(c)))) | {"raw": x, "n": len(c)})
    problems = []
    if len(rows) < 2:
        problems.append(f"{where} のデータの行が {len(rows)} 行しかない（2 行以上、落ちた入力と同じ処理を通るほかの種類を書く）")
    for r in rows:
        empty = [k for k in INPUT_HEAD[:3] if not r[k]]
        if r["n"] != 5:
            problems.append(f"{where} の行の欄が 5 つでない: {r['raw']}")
        elif empty:
            problems.append(f"{where} の {'・'.join(empty)} が空の行: {r['raw']}")
        elif r["今の結果"] not in ("pass", "fail"):
            problems.append(f"{where} の今の結果が pass・fail でない行: {r['raw']}")
    if rows and not any(r["今の結果"] == "fail" for r in rows):
        problems.append(f"{where} に今の結果が fail の行が 1 つも無い（落ちた入力の行は fail で書く）")
    return rows, problems, False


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
    root, now = repo_root(d), head(repo_root(d))
    if reviews[-1]["sha"] == now or only_tests_and_docs(root, reviews[-1]["sha"], now):
        return []
    merges = s.get("merges") or []
    if merges and merges[-1].get("rollback") and only_tests_and_docs(root, merges[-1].get("head"), now):
        return []  # 戻した PR は、spec のマージを戻したことを merged --rollback が git で確かめている
    return [f"最後のレビューの後に、テスト・文書の外のコードが変わった（{reviews[-1]['sha'][:8]}..{(now or '?')[:8]}）。"
            "overnight.py handoff を通して評価役を回し直す"]


def dirty_code(root):
    return [line[3:] for line in git_lines(root, "status", "--porcelain", "--untracked-files=all")
            if not SPEC_FILES.search(line[3:].strip('"'))]


def closed_handoff(s, now):
    """最後の dispatch を閉じた handoff のうち、tip が now のもの。無ければ None（dispatch の番号の無い旧い記録は閉じていない）。"""
    n = len(s.get("dispatches") or []) - 1
    return next((h for h in reversed(s.get("handoffs") or []) if h.get("dispatch") == n and n >= 0 and h.get("tip") == now), None)


def review_gate(d, s):
    """review の記録の前提: 今の HEAD で handoff が通っていて、commit していないコードが無い。(誤り, HEAD)。"""
    root = repo_root(d)
    now = head(root)
    if now is None or closed_handoff(s, now) is None:
        return (f"最後の dispatch を、今の HEAD（{(now or '無い')[:8]}）で overnight.py handoff が閉じていない。"
                "実装役の報告を確かめてから評価役に進む"), now
    dirty = dirty_code(root)
    if dirty:
        return f"commit していないコードがある: {', '.join(dirty)}", now
    return None, now
