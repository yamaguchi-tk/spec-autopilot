"""spec の「## 前提」の lint と、その文法（autopilot.py から出した下の層。stages だけを import する）。"""
import os
import re
import subprocess

from stages import classify

RANGE = r"(?::\d+(?:[-〜～]\d+)?)?"  # 行と行の範囲。影響範囲と前提で同じものを受ける
PREMISE_ROWS = ("目的に届く", "運用", "普通のやり方", "過去", "前提")  # 前提の節の行の種類。どれも 1 行以上を求める（当たらないなら `なし（<理由>）`）
_HOW_ITEM = rf"`?(?P<p>[^`\s:（）、]+){RANGE}`?(?:（[^）]*）)?"
_HOW_LIST = _HOW_ITEM.replace("?P<p>", "?:")
_NONE = r"なし（[^）\S]*[^）\s][^）]*）"  # 理由は空白でない字を 1 つ以上（空白だけを読み飛ばし、最初の字で決める）
HOW_ROWS = ("人の発言", "path", "コマンド", "URL", "未確認")  # 確かめ方（運用では出どころ）の種類。書き手が行の頭で宣言し、lint は形から推し量らない
PREMISE_KINDS = [  # 前提の節の行の文法（許可リスト）。合わない行は ERROR にする。確かめ方は `- 前提:` の下に字下げして 1 行に 1 つ
    ("前提なし", re.compile(rf"^- 前提:[ \t]*{_NONE}[ \t]*$")),
    ("前提", re.compile(r"^- 前提:[ \t]*(?!なし)\S.*$")),
    ("運用なし", re.compile(rf"^- 運用:[ \t]*{_NONE}[ \t]*$")),
    *[(k, re.compile(rf"^- {k}:[ \t]*(?:{_NONE}|(?!なし)\S.*)[ \t]*$")) for k in PREMISE_ROWS[:-1]],  # なしで始まるなら理由の括弧が要る。運用は、なしでなければ出どころが要る
    ("人の発言", re.compile(r"^[ \t]+- 人の発言:[ \t]*「(?=.*[^」\s]).*」[ \t]*$")),
    ("path", re.compile(rf"^[ \t]+- path:[ \t]*(?P<how>{_HOW_LIST}(?:[ \t]*、[ \t]*{_HOW_LIST})*)[ \t]*$")),
    ("コマンド", re.compile(r"^[ \t]+- コマンド:[ \t]*`[^`\S]*[^`\s][^`]*`[ \t]*→[ \t]*\S.*$")),
    ("URL", re.compile(r"^[ \t]+- URL:[ \t]*https?://[!-~]+[ \t]*$")),
    ("未確認", re.compile(r"^[ \t]+- 未確認:[ \t]*\S.*$")),
    ("メモ", re.compile(r"^[ \t]+- メモ:")),
]
HOW_PATH = re.compile(_HOW_ITEM)


def at_start(root, start, *args):
    """start の commit に当てた git が 0 で終わったら True。1 と、128 で「無い」を表す句のときは False。それ以外は例外を投げる。"""
    out = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, env={**os.environ, "LC_ALL": "C"})  # 下の stderr の英語の句で読むため
    if out.returncode not in (0, 1, 128) or (out.returncode == 128 and "Not a valid object name" not in out.stderr
                                               and "does not exist" not in out.stderr and "exists on disk" not in out.stderr):
        raise RuntimeError(out.stderr.strip() or f"git {args[0]} が {out.returncode} で終わった")
    return out.returncode == 0


def _how_row(kind, m, claim, owner, notes_errors):
    """確かめ方の行を読む。主張が無いときと、`- 前提:` の下の人の発言は ERROR にし、運用の `未確認` は NOTE にする。確かめ方が付いたなら True（`- 前提:` の下の人の発言は付いたと数えない）。
    notes_errors は (ERROR の一覧, NOTE の一覧) で、そこへ積む。"""
    errors, notes = notes_errors
    if claim is None:
        errors.append(f"確かめ方の行が `- 前提:` の下に無い（`- 前提: <言い切り>` か、なしでない `- 運用: <値>` の下に字下げして書く）: {m.group(0).strip()}")
    elif kind == "人の発言" and owner == "前提":
        errors.append(f"`- 前提:` の下の人の発言は、運用の出どころだけ（`- 前提:` は path・コマンド・URL・未確認で確かめる）: {m.group(0).strip()}")
        return False
    elif owner == "運用" and kind == "未確認":
        notes.append(f"{claim} の出どころが未確認（{m.group(0).strip()[len('- 未確認:'):].strip()}）。人は承認のときに、この運用が合っているかを返す")
    return True


def _next_claim(kind, m, claim, owner, checked):
    """主張の行（か終わり）に着いたとき、前の主張に確かめ方が無ければ ERROR にし、(ERROR の一覧, 新しい owner, 新しい主張) を返す。"""
    errors = []
    if claim is not None and not checked:
        errors.append(f"`- 前提:` に確かめ方の行が無い（下に `  - path:`・`  - コマンド:`・`  - URL:`・`  - 未確認:` を書く）: {claim}"
                      if owner == "前提" else
                      f"`- 運用:` に出どころの行が無い（下に `  - 人の発言: 「<原文>」`・`  - path:`・`  - コマンド:`・`  - URL:`・`  - 未確認:` を書く）: {claim}")
    owner = kind if kind in ("前提", "運用") else None
    return errors, owner, (m.group(0).strip() if owner else None)


ORIGIN_INIT, ORIGIN_TIP = "init の時点", "依る spec の先端"  # 照合の起点の種類。依る spec の着手では起点が依る spec の先端に置き換わる（lineup.py が start を書き換える）


def origin_kind(s):
    """state.json から照合の起点の種類を返す。init が控えた init_start と start が違えば置き換わった（依る spec の先端）。欄が無い（前の版で init した）ときは init の時点。"""
    return ORIGIN_TIP if "init_start" in s and s.get("start") != s["init_start"] else ORIGIN_INIT


def origin(start, kind=ORIGIN_INIT):
    """照合の ERROR の文が言う起点。照合に使った commit の先頭 12 字と種類。"""
    return f"照合の起点の commit {(start or '')[:12]}（{kind}）"


def _path_errors(root, start, how, owner, kind=ORIGIN_INIT):
    """path の行に並べたものを照合の起点（start の commit）で確かめ、ERROR の一覧を返す。"""
    errors = []
    for p in HOW_PATH.finditer(how):
        path = os.path.normpath(p.group("p"))
        if not start:
            errors.append(f"確かめ方の {path} は、init の時点の commit が無い（新しく作る repo）ので path では確かめられない。コマンドか未確認で書く")
            continue
        try:
            if not at_start(root, start, "cat-file", "-e", f"{start}:{path}"):
                errors.append(f"`- {owner or '前提'}:` の確かめ方の {path} が {origin(start, kind)}に無い")
            elif at_start(root, start, "cat-file", "-e", f"{start}:{path}/"):  # tree なら、末尾の / でも引ける
                errors.append(f"`- {owner or '前提'}:` の確かめ方の {path} がファイルでない（読んだファイルと行を書く）")
        except (OSError, RuntimeError, ValueError) as e:
            errors.append(f"`- {owner or '前提'}:` の確かめ方の {path} を確かめられない（git が失敗した: {e}）")
    return errors


def check(root, start, text, commit=True, *, origin_word=ORIGIN_INIT):
    """前提の行を許可リストで読み、(ERROR の一覧, NOTE の一覧) を返す。確かめ方（運用では出どころ）は直前の `- 前提:` か、なしでない `- 運用:` に結びつけ、`- 運用:` の `未確認` は NOTE にし、path は並べたものを全部 init の時点（start）の commit で確かめ、ファイルでないもの（ディレクトリ）も ERROR にする。"""
    rows, bad = classify(text, PREMISE_KINDS)
    errors = [f"前提の行の形が読めない（`- 目的に届く:`・`- 運用:`・`- 普通のやり方:`・`- 過去:` は値か `なし（<理由>）`、`- 前提: <言い切り>` か `- 前提: なし（<理由>）`。なしで始める行は `なし（<理由>）` だけで、理由の中に `）` は書けない。"
              f"確かめ方は `- 前提:` の下に字下げして `  - path: <path>:<行>（<補足>）、…`・`  - コマンド: `<cmd>` → <結果>`・`  - URL: <url>`・`  - 未確認: <理由>` のどれか。`- 運用:` の出どころは、その下に同じ形か `  - 人の発言: 「<原文>」` を書く。補足は `  - メモ:`）: {line}"
              for line in bad]
    kinds = {k.removesuffix("なし") for k, _ in rows}
    errors += [f"「## 前提」に `- {k}:` の行を書く（当たらないなら `なし（<理由>）`）" for k in PREMISE_ROWS if k not in kinds]
    notes, claim, owner, checked = [], None, None, False
    for kind, m in rows + [("終わり", None)]:
        if kind in HOW_ROWS:
            checked = _how_row(kind, m, claim, owner, (errors, notes)) or checked
        elif kind != "メモ":
            more, owner, claim = _next_claim(kind, m, claim, owner, checked)
            errors += more
            checked = False
        if kind == "path" and commit:  # commit が偽なら path の突き合わせを外す（依る spec の承認）
            errors += _path_errors(root, start, m.group("how"), owner, origin_word)
    return errors, notes
