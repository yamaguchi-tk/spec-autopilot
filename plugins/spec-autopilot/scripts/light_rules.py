"""軽量フローの判定（保護 path とデプロイ・ロールバックのコマンドの許可リスト）。stages・deploy のほかに scripts を import しない下の層。
light.py（approve の入口）と autopilot.py の check・approve --by-advisor が呼ぶ。"""
import os
import re
import subprocess
from pathlib import Path

import deploy
import stages
from stages import COMMENT_BLOCK, classify, repo_root, section, stated_size

# pattern の当て方は pathspecs() の docstring を見る
DEFAULT_PROTECTED = ("*.tf", "*.tf.json", "*.tfvars", "*.tfvars.json", "*.tfstate", "*.tfstate.*", ".terraform", "*.tofu", "*.tofu.json", "*.hcl", "terraform", "infra",
                     "*guardrails*", "CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", "GEMINI.md", ".claude", ".mcp.json", ".github",
                     ".spec-autopilot")
CONFIG = Path(".spec-autopilot") / "protected-paths"
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"


def config_lines(text):
    return [x.strip() for x in text.splitlines() if x.strip() and not x.strip().startswith("#")]


def git(root, *args):
    """NUL 区切りで読む。pathspec の magic を環境変数で切られないようにし、失敗したら例外を投げる（止める側に倒す）。"""
    env = {**os.environ, "GIT_LITERAL_PATHSPECS": "0", "GIT_GLOB_PATHSPECS": "0", "GIT_NOGLOB_PATHSPECS": "0", "GIT_ICASE_PATHSPECS": "0", "LC_ALL": "C"}
    out = subprocess.run(["git", "-c", "core.quotePath=false", args[0], "-z", *args[1:]], cwd=root, capture_output=True, text=True, env=env)
    if out.returncode:
        raise RuntimeError(out.stderr.strip() or f"git {args[0]} が {out.returncode} で終わった")
    return [f for f in out.stdout.split("\0") if f]


def patterns(root, base):
    """既定と、起点（base）の commit の設定。設定を PR の中で変えると、`.spec-autopilot` 自体が既定の保護なので止まる。"""
    extra = ""
    entries = {} if base == EMPTY_TREE else dict(  # 「無い」は木の一覧で決める
        reversed(e.split("\t", 1)) for e in git(root, "ls-tree", base, "--", CONFIG.parent.as_posix(), CONFIG.as_posix()))
    want = {CONFIG.parent.as_posix(): ("040000",), CONFIG.as_posix(): ("100644", "100755")}  # symlink などは中身を読めないので止める
    bad = [f"{k}（{v.split()[0]}）" for k, v in entries.items() if k in want and v.split()[0] not in want[k]]
    if bad:
        raise RuntimeError(f"起点の設定が普通のファイルでない: {', '.join(bad)}")
    if CONFIG.as_posix() in entries:
        out = subprocess.run(["git", "cat-file", "blob", f"{base}:{CONFIG.as_posix()}"], cwd=root, capture_output=True)
        if out.returncode:  # 木にあって読めない（blob が手元に無いなど）ときは、足した pattern を落とさずに止める
            raise RuntimeError(out.stderr.decode(errors="replace").strip() or "起点の設定を読めない")
        extra = out.stdout.decode("utf-8").removeprefix("\ufeff")  # UTF-8 でなければ ValueError で止まる。先頭の BOM は外す
        bad = [i for i, x in enumerate(extra.splitlines(), 1) if not x.isprintable()]
        if bad:  # 見えない文字（ゼロ幅空白など）が入った pattern は黙って当たらなくなるので止める
            raise RuntimeError(f"起点の設定の {', '.join(map(str, bad))} 行目に表示できない文字がある")
    return list(dict.fromkeys([*DEFAULT_PROTECTED, *config_lines(extra)]))


def pathspecs(pats, within=None):
    """pattern を git の glob pathspec にする。前後の `/` を外し、`/` を含まない行はどの深さにも、含む行は repo の root から当て、
    どちらも配下に当てる。大文字と小文字は区別しない（止める側）。within を渡すと、`/` を含まない行だけを、その下の深さに当てる。"""
    out = []
    for p in pats:
        core = p.strip("/")
        if not core or (within and "/" in core):
            continue
        if "/" not in core:
            core = f"{within}/**/{core}" if within else "**/" + core
        out += [f":(glob,icase){core}", f":(glob,icase){core}/**"]
    return out


def changed(root, base, specs):
    """起点から、PR に入りうる変更（HEAD・index・作業ツリーの差と、追っていないファイル）のうち specs に当たる path。"""
    specs = ["--", *specs]
    # rename は両側の名前を出し、submodule の無視の設定（.gitmodules・diff.ignoreSubmodules）に gitlink の変更を隠させない
    diff = ("diff", "--name-only", *stages.GATE_DIFF)
    files = set(git(root, *diff, base, *specs)) | set(git(root, *diff, "--cached", base, *specs))
    if subprocess.run(["git", "rev-parse", "--verify", "-q", "HEAD"], cwd=root, capture_output=True).returncode == 0:
        files |= set(git(root, *diff, base, "HEAD", *specs))
    # 追っていないファイルも、後で commit すれば PR に入るので数える（git が無視するものは --exclude-standard で外れる）
    return files | set(git(root, "ls-files", "--others", "--exclude-standard", *specs))


def hits(d, s):
    """起点から PR に入りうる変更で触れた保護 path。spec 自身の置き場は、置き場の名前では当てず、置き場の下の深さにだけ
    `/` を含まない pattern を当てる。git が無視するファイル・途中の commit で触れて戻したものは数えない（限界）。照合は git がする。"""
    root = repo_root(d)
    base = s.get("light_base") or EMPTY_TREE
    own = Path(d).resolve().relative_to(Path(root).resolve()).as_posix()
    pats = patterns(root, base)
    return sorted(changed(root, base, [*pathspecs(pats), f":(exclude){own}"]) | changed(root, base, pathspecs(pats, own)))


KEYS = ("デプロイの起動", "ロールバック")
UNCONFIRMED = re.compile(r"^[ \t]+- 未確認:[ \t]*\S.*$", re.M)


def size_of(text):
    """spec.md の本文から、`## 制約` の申告の大きさ（コメントは外す）。"""
    return stated_size(COMMENT_BLOCK.sub("", section(text, "制約") or ""))[0]


def human_rows(text):
    """人が決める・確かめる 2 行: (`- QA の書き込み先:` の値, `## 前提` の `  - 未確認:` の行の一覧)。size_errors（M の軽量フロー）と first_errors（最初の承認）が共用する。"""
    target = (deploy.scope_rows(text) or {}).get("QA の書き込み先", "")
    return target, [m.group(0).strip() for m in UNCONFIRMED.finditer(COMMENT_BLOCK.sub("", section(text, "前提") or ""))]


def gate_size(text, count=None):
    """軽量フローの門が見る大きさ: (大きさ, 数えた大きさの説明)。申告が S か M で count があるとき、申告と数えた大きさの大きい方（申告を小さく書いて門を抜けさせない）。
    count は既存の repo で数えた (大きさ, 差分の数, 説明, 影響範囲の ERROR の一覧) を返す関数（autopilot を import できない層なので、呼び出し側が渡す）。
    数えられない（RuntimeError など）・影響範囲の ERROR があるときは L。新しく作る repo は count が None で、申告だけ。"""
    size = size_of(text)
    if size not in ("S", "M") or count is None:
        return size, ""
    try:
        counted, _, detail, errors = count()
    except (RuntimeError, OSError, ValueError) as e:
        counted, detail = "L", f"数えた大きさ L（数えられない: {e}）"
    else:
        if errors:
            counted, detail = "L", f"数えた大きさ L（影響範囲の ERROR のため数えられない: {errors[0]}）"
    return ("SML"[max("SML".index(size), "SML".index(counted))], detail)


def size_errors(text, count=None):
    """軽量フローで通す大きさの ERROR。S か M だけを受け、M なら人に戻す 2 行（QA の書き込み先・未確認の前提）を挙げる。
    既存の repo は count を渡し、申告と数えた大きさの大きい方で判定する（gate_size）。
    入口（light.py approve）と、相談役だけの承認し直し（autopilot.py approve --by-advisor）が共用する。"""
    stated = size_of(text)
    size, detail = gate_size(text, count)
    if stated in ("S", "M") and size == "L":
        return [f"軽量フローは数えた大きさが M 以下の spec だけで始める（申告 {stated}・{detail}。大きさは申告と数えた大きさの大きい方で決める）。合意ありで進める"]
    if size not in ("S", "M"):
        return ["軽量フローは `- 大きさ: S` か `- 大きさ: M` の spec だけで始める（予算も人が見ないので、小さい修正に限る）"]
    if size == "S":
        return []
    target, unconfirmed = human_rows(text)
    errs = [f"M の軽量フローは QA の書き込み先が空の spec だけ（書き込みは人が決める）: - QA の書き込み先: {target}"] if target else []
    return errs + [f"M の軽量フローは未確認の前提がある spec を通さない（人が確かめる）: {m}" for m in unconfirmed]


ALLOWED = {"デプロイの起動": (deploy.AUTO_DEPLOY, deploy.NO_DEPLOY), "ロールバック": (deploy.REVERT,)}


def command_keys(text):
    """許可の形の外のコマンドを書いた行のキー（KEYS の順）。"""
    rows = deploy.scope_rows(text) or {}
    return [k for k in KEYS if (rows.get(k) or "") not in ("", *ALLOWED[k])]


def command_errors(text, after_approve=False, first=False, skip=()):
    """軽量フローの spec のデプロイ・ロールバックを許可リストで確かめる。合意ありでは承認のときに人がこの 2 行を見るが、
    軽量フローでは誰も見ない（block の後の返事も spec の全体を見たものではない）ので、agent の書いたコマンドを打たせない。
    - `## 自走の範囲` の見出し（この綴りのまま。コードブロックやコメントの中も数える）は 1 つだけで、コメントを外した後、`- <キー>: <値>` の行と空行だけ。`デプロイの起動` は「マージで自動」か「なし（マージした commit で QA）」か空、`ロールバック` は revert の PR か空
    - spec のほかの所（散文・綴りの違う見出しの節・閉じたコメント）に書いたコマンドは機械では拾わない。軽量フローの run では after-pr.md の 3・5 が
      「起動のコマンドとコマンドでの戻しは無い」と agent に言う（LLM の指示なので、守れているかは機械で確かめられない。限界）"""
    head = "最初の承認では" if first else "軽量フローでは"  # first は壁打ち中の spec の最初の承認（軽量フローとは限らない）の断り文
    way = ("`autopilot.py block` で記録して人に戻る" if after_approve else
           "マージで自動に動く workflow か revert の PR にする（デプロイの workflow が無ければ起動を「なし（マージした commit で QA）」、"
           "範囲がマージまで・PR までなら空でよい）" + ("" if first else "か、合意ありで spec を作り直す"))
    out = []
    raw = section(text, deploy.SCOPE_SECTION) or ""
    body = COMMENT_BLOCK.sub("", raw)
    _, bad = classify(body, [("row", deploy.SCOPE_ROW)])
    if raw.count("<!--") != raw.count("-->"):  # 閉じていないコメントが、後ろのコメントの閉じまでを隠さないように
        bad.append("<!-- と --> の数が合わない")
    if bad:
        out.append(f"{head} `## {deploy.SCOPE_SECTION}` に `- <キー>: <値>` の行のほかを書けない（{bad[0][:40]}）。{way}")
    n = len(re.findall(rf"^## {re.escape(deploy.SCOPE_SECTION)}\s*$", text, re.M))  # 読み手は最初の節だけを見る（コードブロックの中も数える）
    if n > 1:
        out.append(f"{head} `## {deploy.SCOPE_SECTION}` の節を 1 つにまとめる（{n} 個ある）。{way}")
    found = set(command_keys(text)) - set(skip)  # skip は、最初の承認で依頼の許可が通した行（節の形の ERROR は外さない）
    return out + [f"{head} `- {key}:` は「{'」か「'.join(ALLOWED[key])}」か空だけにする"
                  f"（人が見ないままコマンドを打つことになる）。{way}" for key in KEYS if key in found]


GRANT_ROW = re.compile(r"^- (QA の書き込み先|デプロイの起動|ロールバック|iac):[ \t]*「(.+)」(?:（session: ([A-Za-z0-9_-]+)）)?[ \t]*$", re.M)


def grant_lines(text):
    """`## 依頼の許可` の空でない行（コメントは外す）と GRANT_ROW の一致（形に当たらなければ None）の一覧。"""
    body = COMMENT_BLOCK.sub("", section(text, "依頼の許可") or "")
    return [(line, GRANT_ROW.fullmatch(line)) for line in body.split("\n") if line.strip()]


def grants(text):
    """`## 依頼の許可` の行: (種類, 原文, 親の session id か None) の一覧。"""
    return [m.groups() for _, m in grant_lines(text) if m]


def first_errors(text, heard=None):
    """壁打ち中の spec の最初の承認を相談役 2 段だけで通さない形（人の返事が要る）の ERROR。大きさは見ない。
    QA の書き込み先が空でない・未確認の前提がある・playbook に iac を含む・デプロイの起動かロールバックが許可の形（command_errors）の外。
    heard（種類・原文・session id を受け、原文が人の発言にあれば transcript のファイル名、無ければ None を返す関数。autopilot を import できない層なので呼び出し側が渡す）が
    `## 依頼の許可` の行の原文を見つけた種類の ERROR は外す（未確認の前提と節の形の ERROR は外さない）。見つからなかった行と、節の中の形に当たらない行は、
    残った ERROR の後ろに書く（ERROR が無ければ、形に当たらない行で止めない）。"""
    rows = grants(text)
    target, unconfirmed = human_rows(text)
    needs = {"QA の書き込み先": bool(target), "iac": bool(deploy.iac_playbook(text)), **{k: True for k in command_keys(text)}}  # ERROR がある種類だけ照合する
    passed = set()
    for kind, quote, session in rows:
        if kind not in passed and needs.get(kind) and heard and heard(kind, quote, session):
            passed.add(kind)
    errs = [f"QA の書き込み先が空でない（書き込みは人が決める）: - QA の書き込み先: {target}"] if target and "QA の書き込み先" not in passed else []
    errs += [f"未確認の前提がある（人が確かめる）: {m}" for m in unconfirmed]
    iac = deploy.iac_playbook(text) and "iac" not in passed
    if iac:
        errs.append(f"playbook に {deploy.IAC} を含む（取り消しにくい IaC は人が見る）")
    errs = [f"{e}。相談役だけでは最初の承認はできない。人の返事が要る" for e in errs + command_errors(text, first=True, skip=passed)]
    left = {"QA の書き込み先": bool(target) and "QA の書き込み先" not in passed, "iac": bool(iac), **{k: k not in passed for k in command_keys(text)}}
    errs += [f"依頼の許可の `- {kind}:` 「{quote}」は、人の発言に見つからない（探すのは、このセッションと、行の末尾の `（session: <id>）` が名指しした親セッションの、"
             "人が打った発言だけ。原文は、始まりと終わりが文の切れ目〔本文の頭と終わり・改行・。！？!? の直後〕に当たる 1 文以上のまとまりで引く）。"
             "親セッションの人の原文なら、行の末尾に `（session: <親の CLAUDE_CODE_SESSION_ID>）` を足せる"
             for kind, quote, _ in rows if kind not in passed and left.get(kind)]
    return errs and errs + [f"`## 依頼の許可` の行「{line.strip()}」は形に当たらないので読んでいない（形は `- <種類>: 「<原文>」`。種類は QA の書き込み先・デプロイの起動・"
                            "ロールバック・iac。親セッションの原文なら末尾に全角の括弧で `（session: <id>）`）" for line, m in grant_lines(text) if not m]


def reapproval_errors(s, text, count=None):
    """相談役だけの承認し直し（approve --by-advisor）の、大きさと M の 2 行の ERROR。軽量フローの run だけに当て（count もこのときだけ呼ぶ）、合意ありの run では []。
    人の返事を求める文を添える（相談役の記録の判定は advisor_approval.reply_errors）。"""
    if not s.get("light"):
        return []
    return [f"{e}。相談役だけでは承認し直せない（入口と同じ形に限る）。人の返事が要る" for e in size_errors(text, count)]


def errors(d, s):
    """軽量フローの run の check の ERROR。合意ありの run では []。大きさは、承認のハッシュが `- 大きさ:` の行を見ない（#441）ので、ここで申告の行だけを見る:
    申告が S・M でなければ止める（#441 の前は申告の行の書き換えが承認のハッシュの ERROR で止まった）。数えた大きさは見ない（実装の差分が L に育つのは L の NOTE で stacked PR に分ける）。
    M の 2 行は承認し直しの門が見る。ここでは止めない。"""
    if not s.get("light"):
        return []
    text = (Path(d) / "spec.md").read_text(encoding="utf-8")
    out = command_errors(text, after_approve=True)
    if size_of(text) not in ("S", "M"):
        out.append(f"軽量フローの run は大きさが S か M の間だけ進める（申告 {size_of(text) or '無し'}）。"
                   "`autopilot.py block` で記録して人に戻る（合意ありで進めるなら spec を作り直す）")
    try:
        found = hits(d, s)
    except (RuntimeError, OSError, ValueError) as e:  # 数えられないときは止める側に倒す
        return out + [f"保護された path を確かめられない（{e}）"]
    if found:
        out.append(f"保護された path に触れた: {', '.join(found)}。軽量フローでは進めない。"
                   "`autopilot.py block` で記録して人に戻る（spec の全体を人に示す。合意ありで進めるなら spec を作り直す）")
    return out
