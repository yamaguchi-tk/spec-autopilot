#!/usr/bin/env python3
"""spec-autopilot の成果物の検査と状態の記録。

使い方:
  autopilot.py init <slug>                         docs/specs/<日付>-<slug>/ を雛形から作る（phase=discovery）
  autopilot.py lint <dir>                          spec.md の形を検査する（誤りは exit 1、曖昧な語は警告）
  autopilot.py approve <dir> --by <返事の要約>      lint が通れば承認を記録する（phase=building）。壁打ち中・block の後・done の後に受ける
                                                   （done の後は、PR のレビューなどで人に直しを頼まれたとき。done の後の人の発言が要る）
  autopilot.py check <dir> [--stage pr]            要件→タスク→QA の証拠の対応を検査する（既定は範囲の完了条件も見る。
                                                   pr は PR を作る前の検査で、マージ・デプロイ・QA の記録を見ない）
  autopilot.py done <dir>                          check が通れば phase=done にする
  autopilot.py block <dir> --req R<n> --reason .. --evidence .. [--outside]   満たせない要件を記録する（phase=blocked）。--outside は原因が spec の外のとき（outside.py）
  autopilot.py wait <dir> --reason ..             安全規則の確認を人に求める間、自走を止める（phase=wait）
  autopilot.py resume <dir>                        人の返事の後に自走へ戻す（phase=building）。block --outside の後は、spec が承認のときと同じなら人の発言なしに戻す。ほかの spec が自走中なら断る
  autopilot.py adopt <dir>                         自走中・確認待ちの spec をこのセッションが引き継ぐ（以後 Stop hook が止める）
  autopilot.py status <dir>                        phase・予算・梯子・残り・続け方・次に読む段のファイルを出す（中断・引き継ぎ・compaction の後に読む）
  autopilot.py active                              自走中（building）の spec のディレクトリを出す
  autopilot.py anomalies <transcript>...           承認から done までの自走の異常を型ごとに数える（知らせるだけで止めない）

人の承認と返事は、UserPromptSubmit hook（hooks/user_prompt.py）が書く記録と、その記録が指す transcript の
origin が human の行の時刻で確かめる（hook は知らせや subagent の報告でも動くので、記録の時刻だけでは決めない）。
origin が無い transcript（headless の claude -p など）では止める。人の役を agent が演じる run だけ、Claude Code を
起動する側が選び、hook が記録に印を書く（README の「前提と制限」）。
approve と resume は、その時刻が spec.md（block・done の後はその時刻、resume は wait）より後のときだけ通る。例外は block --outside の後の resume で、人の発言を求めない（spec.md・ADR の先頭・自走の範囲の節が承認のときと同じで、承認の巡に 1 回だけ。outside.py）。

行の形だけを読み、形の合わない行は誤りにする（自由文は解釈しない）:
  spec.md   要件 `- R1: ...`、QA の方向性の表の行 `| R1 | ... | ... |`、予算 `- 予算: 30 分`
  tasks.md  `- [x] T1: ... [R1, R2]`
  qa.md     `| R1 | pass|unverified|fail | 証拠 |`。pass の証拠の文法は EVIDENCE_* のコメント
"""
import argparse
import datetime
import functools
import glob
import hashlib
import os
import re
import shutil
import sys
import time
from pathlib import Path

import consent  # noqa: E402
from after import NEXT, after_name, remember  # noqa: E402（lineup.py から出した下の層。remember は対の記録を読む pairs と同じ after.py）
from building import begin, head_and_body, sha  # noqa: E402（同上。light.py・lineup.py も使う）
from consent import ADR_LINE, ADR_NUMBER, adr_error  # noqa: E402
import goal  # noqa: E402
import handbook  # noqa: E402
import premises  # noqa: E402
from premises import RANGE, at_start  # noqa: E402（前提の節の文法を下の層に移した。RANGE は影響範囲の文法も使う）
import stages  # noqa: E402
from stages import (  # noqa: E402（deploy.py・stages.py が autopilot に依らないよう下の層に移した名前。テストは autopilot.<名前> で使い続ける）
    COMMENT_BLOCK, MAX_REWORKS, QA_ROW, SPEC_FILES, TASK, classify, git_lines, repo_root, try_git, requirement_lines, requirements, section, stated_size,
)
from light_rules import EMPTY_TREE, errors as light_errors, first_errors, reapproval_errors  # noqa: E402（light.py の判定を下の層に出した。light.py は autopilot.py の上に立つ入口）
import outside  # noqa: E402（外の原因の block から resume で戻す判定と案内。building・stages だけに依る下の層）
import morning  # noqa: E402（overnight.py から出した朝の報告と通知。deploy・transcript・stages・state だけを import する下の層。`from morning import report` は out.report とぶつかるので使わない）
import review_rules  # noqa: E402（overnight.py から出した review の前提の判定。stages・deploy だけを import する下の層）
from out import refuse, report  # noqa: E402（goal.py が autopilot に依らないよう下の層に移した名前。テストは autopilot.<名前> で使い続ける）
from session import open_record, read_recorded, release, session_file  # noqa: E402
from state import approver_line, enter, load_state, missing_line, read_specs, save_state, why  # noqa: E402
from waits import running_other, take_over  # noqa: E402（自走を引き受けるセッションの記録。light.py は waits.take_over で使う）
from transcript import _iso_epoch, anomaly_line, cmd_anomalies, done_anomalies, done_usage, transcript_lines, usage_line  # noqa: E402

TEMPLATES = Path(__file__).resolve().parents[1] / "templates"
ARTIFACTS = ("spec.md", "tasks.md", "qa.md")
SECTIONS = ("目的", "要件", "非目標", "作り方", "QA の方向性", "制約", "止まる条件")
EXISTING_SECTIONS = ("影響範囲", "変えない挙動")  # init の時点でコードがあった repo だけで必須
REGRESSION = re.compile(r"^- 回帰テスト:[ \t]*\S", re.M)
_PATH = rf"`?(?P<path>[^`\s:（）]+){RANGE}`?"
_NAME = r"`?[A-Za-z_$][\w$]*(?:[.#][A-Za-z_$][\w$]*)*(?:\(\))?`?"
_INPUT = r"`?[^`\s、（）]+`?"  # 設定キー・環境変数・テーブル名など、変えるコードが読む入力の名前
IMPACT_KINDS = [  # 影響範囲の行の文法（許可リスト）。合わない行は ERROR にし、0 件に数えない。バッククォートは有っても無くても受ける
    ("変える", re.compile(rf"^- 変える:[ \t]*{_PATH}[ \t]*（(?P<names>全体|{_NAME}(?:、{_NAME})*)）[ \t]*$")),
    ("新規", re.compile(rf"^- 新規:[ \t]*(?!`?なし`?[ \t]*$){_PATH}[ \t]*$")),  # `なし` だけの行は読めない行にする（新しいファイルが無ければ行ごと書かない）
    ("呼び出し元なし", re.compile(r"^- 呼び出し元:[ \t]*なし[ \t]*$")),  # _PATH より先に当てる（`なし` をパスに読まない）
    ("呼び出し元", re.compile(rf"^- 呼び出し元:[ \t]*{_PATH}[ \t]*$")),
    ("別の実装なし", re.compile(r"^- 別の実装:[ \t]*なし[ \t]*$")),  # 呼び出し元なしと同じく _PATH より先に当てる
    ("別の実装", re.compile(rf"^- 別の実装:[ \t]*{_PATH}[ \t]*$")),
    ("同じ入力", re.compile(rf"^- 同じ入力:[ \t]*(?P<inputs>なし|{_INPUT}(?:、{_INPUT})*)[ \t]*$")),
    ("自由", re.compile(r"^- (?:手本|回帰テスト):[ \t]*\S.*$")),
    ("メモ", re.compile(r"^[ \t]+- メモ:")),
]
NAME_IN = re.compile(r"[A-Za-z_$][\w$]*(?:[.#][A-Za-z_$][\w$]*)*")
SIZES = "SML"
VAGUE = ("適切", "正しく", "十分", "なるべく", "柔軟", "いい感じ", "使いやすい", "appropriately", "properly")

QA_PLAN_ROW = re.compile(r"^\|\s*(R\d+)\s*\|", re.M)
TASK_NOTE = re.compile(r"^\s+- メモ:")
HEADING = re.compile(r"^#{1,6}\s")
QA_HEAD = re.compile(r"^\|\s*要件\s*\|\s*結果\s*\|\s*証拠\s*\|\s*$")
QA_SEP = re.compile(r"^\|[\s|:-]+\|\s*$")
LADDER_INVESTIGATE, LADDER_REWORK = 2, 3  # references/dead-end.md の段（2 回で調べ、3 回で作り方へ。作り直しの回数 MAX_REWORKS は stages.py）
FAIL_SOURCES = ("impl", "qa", "review")
PROMPT_FILE = "spec-autopilot-last-user-prompt"
# pass の証拠の欄の文法（許可リスト。agents/autopilot-reviewer.md の出力の節と同じ形）:
#   <テスト>[<区切り><テスト>...][ と cmd: ...][。<文>][（注記）]  か  cmd: ...  か  manual: ...
#   末尾の 1 組の（…）は注記、最初の 。から後ろは文として読まない（文の中に :: があれば落とす）
#   テストは <path>::<名前>[::<名前>...]。path を省いた ::<名前> は直前の path を使う。名前は全部ファイルの中に要る
EVIDENCE_FREE = re.compile(r"(?:^|(?<=[\s・、,。]))(?:cmd|manual):")  # ここから後ろは自由文（中の :: は見ない）
EVIDENCE_SEP = re.compile(r"[・、,](?=\s*`?[^\s・、,:（）`]*::)")  # 直後がテストのときだけ区切る（jest の名前の中の 、では区切らない）
EVIDENCE_PARAM = re.compile(r"\[[^\]]*\]$")  # pytest の parametrize の id
EVIDENCE_FORMS = "形が読めない（`<path>::<テスト名>` を `・` で並べ、続けて ` と cmd: ...` か、`cmd: ...`・`manual: ...`）"


def is_new_repo(s):
    """state.json の existing が bool の False のときだけ新しく作る repo。キーが無い・null・文字列・0 などは既存の repo（止める側に倒す）。"""
    return s.get("existing") is False


def own_adr_words(text):
    """本文（作り方の節を除く）が自分の連番の ADR を指す語（ファイル名か `ADR-<番号>`）。改番で書き換わり承認が外れるので lint が止める。"""
    head, body = head_and_body(text)
    adr = ADR_LINE.search(head)
    number = adr and ADR_NUMBER.match(os.path.basename(adr.group(1)))
    if not number:
        return []
    name = os.path.basename(adr.group(1))
    found = [name] if name in body else []
    return found + re.findall(rf"ADR-0*{int(number.group(1))}(?!\d)", body)


def git_dir(start):
    out = try_git(start, ["rev-parse", "--absolute-git-dir"])
    return Path(out.stdout.strip()) if out and out.returncode == 0 else None


def prompt_file(session):
    """セッションごとの、人の最後の発言の記録。"""
    f = session_file(session)
    return f.with_suffix(".prompt.json") if f else None


def prompt_record(d):
    """人の最後の発言の記録（dict）。記録が無い・読めなければ {}。

    Claude Code の Bash では、自分のセッション（CLAUDE_CODE_SESSION_ID）の発言だけを読む。cwd がどこでも同じ記録を
    読み、同じ repo の別のセッションの発言は数えない。環境変数が無いときだけ、spec の worktree の git dir の記録を読む。
    """
    session = os.environ.get("CLAUDE_CODE_SESSION_ID")
    f = prompt_file(session) if session else None
    if f is None and not session:
        g = git_dir(d)
        f = g / PROMPT_FILE if g else None
    try:
        rec = stages.loads(f.read_text(encoding="utf-8"), "人の発言の記録") if f else {}
        return rec if isinstance(rec, dict) else {}
    except (OSError, ValueError):
        return {}


def last_user_prompt(d):
    """(時刻, session_id) を返す。記録が無い・読めなければ (None, None)。"""
    rec = prompt_record(d)
    try:
        return float(rec["at"]), os.environ.get("CLAUDE_CODE_SESSION_ID") or rec.get("session_id")
    except (KeyError, TypeError, ValueError):
        return None, None


def _human_row(o):
    """transcript の行が人の発言か。host が書く origin.kind が human のものだけを受ける（許可リスト）。
    入力中に打った発言は user 行、作業中に送った発言は queued_command の attachment に残る。"""
    if not isinstance(o, dict) or o.get("isSidechain") or o.get("isMeta"):
        return False
    if o.get("type") == "user":
        content = (o.get("message") or {}).get("content") if isinstance(o.get("message"), dict) else None
        if isinstance(content, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
            return False
        origin = o.get("origin")
    elif o.get("type") == "attachment" and isinstance(o.get("attachment"), dict) and o["attachment"].get("type") == "queued_command":
        origin = o["attachment"].get("origin")
    else:
        return False
    return isinstance(origin, dict) and origin.get("kind") == "human"


def _originless_row(o):
    """origin の無い発言の候補の行か（_human_row と同じ候補。会話の要約は除く）。印を立てた run だけが人の役の発言に数える。"""
    if not isinstance(o, dict) or o.get("isSidechain") or o.get("isMeta") or o.get("isCompactSummary"):
        return False
    if o.get("type") == "user":
        content = (o.get("message") or {}).get("content") if isinstance(o.get("message"), dict) else None
        if isinstance(content, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
            return False
        return not isinstance(o.get("origin"), dict)
    if o.get("type") == "attachment" and isinstance(o.get("attachment"), dict) and o["attachment"].get("type") == "queued_command":
        return not isinstance(o["attachment"].get("origin"), dict)
    return False


def human_said_at(path, trusted=False):
    """transcript の (origin が human の行の最後の時刻, origin の無い発言の行の最後の時刻) を返す。host が origin を
    どの行にも書いていなければ（headless の claude -p など）None を返す。読めなければ例外を投げる。
    origin を含まない行は、印を立てた run（trusted）だけが読む。印の無い run の判定は変えない。
    読む行のうち origin を含まない行が壊れていても、読み飛ばす（origin を含む行が壊れていれば止める）。"""
    human, originless, has_origin = 0.0, 0.0, False
    for line in transcript_lines(path):
        with_origin = '"origin"' in line
        if not with_origin and not (trusted and ('"user"' in line or "queued_command" in line)):
            continue
        try:
            o = stages.loads(line, "transcript の行")
        except ValueError:
            if with_origin:
                raise
            continue
        if with_origin:
            has_origin = has_origin or isinstance(o.get("origin"), dict) or isinstance((o.get("attachment") or {}).get("origin"), dict)
        if _human_row(o):
            human = max(human, _iso_epoch(o.get("timestamp")) or 0.0)
        elif _originless_row(o):
            originless = max(originless, _iso_epoch(o.get("timestamp")) or 0.0)
    return (human, originless) if has_origin else None


def find_transcript(path, session):
    """記録の transcript_path のファイルが無いとき、同じ session id の transcript を設定の置き場（CLAUDE_CONFIG_DIR か
    ~/.claude）の projects/*/<session>.jsonl から引く。EnterWorktree で移ると、Claude Code は transcript を移った先の
    project のディレクトリへ移すが、hook の記録は古いまま残る。ファイル名は変わらないので session id で探し直す。
    ちょうど 1 つのときだけそのパスを返し、0 か 2 つ以上ならもとの path を返す（呼び出し元は今と同じ文で止まる）。"""
    if not isinstance(path, str) or not path or Path(path).exists():
        return path
    if not isinstance(session, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", session):
        return path
    home = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    found = [p for p in home.glob(f"projects/*/{glob.escape(session)}.jsonl") if p.is_file()]
    return str(found[0]) if len(found) == 1 else path


def require_user_after(d, since, what):
    """人の発言の後でなければ止める。承認を実行しているセッション（環境変数が無ければ発言したセッション）の id を返す。

    UserPromptSubmit hook は、background の終わりの知らせや subagent の報告でも動くので、hook の記録だけでは人の発言と
    分からない。記録が指す transcript の、origin が human の行の時刻で確かめる。host が origin をどの行にも書かない
    transcript では見分けられないので止める。人の役を別の agent が演じる run だけは、hook が記録に書いた印（trust が
    true）があれば、記録の時刻で確かめる。origin のある transcript でも、印があれば origin の無い発言の行を人の役の
    発言に数える（origin の付いた知らせ・subagent の報告だけでは通さない）。印は hook が自分の環境（Claude Code を
    起動した側）で書くので、agent が Bash でこの CLI に環境変数を立てても通らない。"""
    at, session = last_user_prompt(d)
    if at is None or at <= since:
        sys.exit(f"{what}の後に人の発言が記録されていない。人に示して返事を受けてから実行する")
    path = find_transcript(prompt_record(d).get("transcript_path"), session)
    trusted = prompt_record(d).get("trust") is True
    try:
        said = human_said_at(path, trusted) if isinstance(path, str) and path else None
        if not isinstance(path, str) or not path:
            raise ValueError("transcript の場所が記録されていない")
    except (OSError, ValueError, AttributeError, TypeError) as e:
        sys.exit(f"人の発言を transcript で確かめられない（{why(e)}）。人に示して返事を受けてから実行する")
    if said is None:
        if trusted:
            return session
        sys.exit("transcript に発言の出どころ（origin）が無いので、人の発言か確かめられない（headless の claude -p など）。"
                 "対話のセッションで人の返事を受けてから実行する")
    if (max(said) if trusted else said[0]) <= since:
        sys.exit(f"{what}の後に人の発言が記録されていない（届いたのは知らせ・subagent の報告だけ）。人に示して返事を受けてから実行する")
    return session


def counted(path):
    return stages.is_code(path)


def _input_row(found, start, o, m, decl):
    """`- 同じ入力:` の 1 行を読む。(`なし` と書いたか, ERROR の一覧) を返す。"""
    if m.group("inputs") == "なし":
        return True, []
    errors = []
    for name in m.group("inputs").replace("`", "").split("、"):
        if found("grep", "-q", "-w", "-F", "-e", name, start) is not False:
            decl["inputs"].add(name)
        else:
            errors.append(f"`- 同じ入力:` の名前 {name} が、{o}のどこにも無い（新しく作る入力なら `なし` と書く）")
    return False, errors


def _changed_names(found, start, o, path, m, decl):
    """`- 変える:` の名前が照合の起点の commit の path の中にあるかを見て、ERROR の一覧を返す。"""
    errors = []
    if m.group("names") == "全体":
        return errors
    for name in {n.split(".")[-1].split("#")[-1] for n in NAME_IN.findall(m.group("names"))}:
        if found("grep", "-q", "-w", "-F", "-e", name, start, "--", path) is not False:
            decl["names"].add(name)
        else:
            errors.append(f"`- 変える:` の名前 {name} が、{o}の {path} の中に無い")
    return errors


def _path_row(found, start, o, role, m, decl):
    """`- 変える:`・`- 新規:`・`- 呼び出し元:`・`- 別の実装:` の 1 行を読み、ERROR の一覧を返す。"""
    path = os.path.normpath(m.group("path"))
    exists = found("cat-file", "-e", f"{start}:{path}")
    if role in ("新規", "変える"):
        decl["paths"].add(path)  # 書いた行は、起点に path が無くても書き漏れに数えない
    if role == "新規":
        return [f"`- 新規:` の {path} は {o}にもうある（`- 変える:` に書く）"] if exists else []
    if exists is False:
        return [f"`- {role}:` の {path} が {o}に無い（新しく作るなら `- 新規:` に書く）"]
    if role == "変える":
        return _changed_names(found, start, o, path, m, decl)
    decl["callers" if role == "呼び出し元" else "others"].add(path)
    return []


def _input_gaps(rows, none_said):
    """`- 同じ入力:` の書き漏れと、`なし` と名前の両方の書きを ERROR にして返す。"""
    errors = []
    if not none_said and not any(role == "同じ入力" for role, _ in rows):
        errors.append("既存の repo では「## 影響範囲」に `- 同じ入力: <名前>、…`（変えるコードが読む設定キー・環境変数・テーブル名など。無ければ `なし`）の行を書く")
    if none_said and any(role == "同じ入力" and m.group("inputs") != "なし" for role, m in rows):
        errors.append("`- 同じ入力:` に `なし` と名前を両方書いている（どちらかにする）")
    return errors


def _caller_gaps(rows):
    """`- 呼び出し元:` の書き漏れと、`なし` とパスの両方の書きを ERROR にして返す。"""
    errors = []
    roles = {role for role, _ in rows}
    if not roles & {"呼び出し元", "呼び出し元なし"}:  # 変えたファイルの名前では grep しないので、書き漏れを行の有無で止める
        errors.append("既存の repo では「## 影響範囲」に `- 呼び出し元: <path>:<行>`（変えるファイル・関数を使うほかのファイル。無ければ `- 呼び出し元: なし`）の行を書く")
    if {"呼び出し元", "呼び出し元なし"} <= roles:
        errors.append("`- 呼び出し元:` に `なし` とパスを両方書いている（どちらかにする）")
    return errors


def _other_gaps(rows):
    """`- 別の実装:` に `なし` とパスの両方を書いたとき ERROR にして返す（行は必須にしない）。"""
    roles = {role for role, _ in rows}
    return ["`- 別の実装:` に `なし` とパスを両方書いている（どちらかにする）"] if {"別の実装", "別の実装なし"} <= roles else []


def _impact_gaps(rows, decl, none_said):
    """書き漏れと、`なし` と値の両方の書きを ERROR にして返す。"""
    errors = ["既存の repo では「## 影響範囲」に `- 変える:` か `- 新規:` の行を書く"] if not decl["paths"] else []
    return errors + _input_gaps(rows, none_said) + _caller_gaps(rows) + _other_gaps(rows)


def found_at(root, start, commit, *args):
    """start の commit の中の git の問い合わせ（at_start）。commit が偽なら突き合わせを外して None。"""
    return at_start(root, start, *args) if commit else None


def impact(root, start, text, commit=True, *, origin_word=premises.ORIGIN_INIT):
    """影響範囲の行を許可リストで読み、照合の起点（start の commit。origin_word は init の時点か依る spec の先端）と突き合わせる。(書いたもの, ERROR の一覧) を返す。
    commit が偽なら突き合わせを外し、行の形と必須の行だけを見る（依る spec の承認。着手のときに当て直す）。"""
    found, o = functools.partial(found_at, root, start, commit), premises.origin(start, origin_word)
    rows, bad = classify(text, IMPACT_KINDS)
    errors = [f"影響範囲の行の形が読めない（`- 変える: <path>:<行>（<名前>、…）` か `（全体）`、`- 新規: <path>`、"
              f"`- 呼び出し元: <path>:<行>` か `なし`、`- 別の実装: <path>:<行>`、`- 同じ入力: <名前>、…` か `なし`、`- 手本:`、`- 回帰テスト:`、`  - メモ:` の形で 1 行に 1 つ）: {line}"
              for line in bad]
    decl = {"paths": set(), "callers": set(), "names": set(), "others": set(), "inputs": set()}
    none_said = False
    for role, m in rows:
        if role in ("自由", "メモ", "呼び出し元なし", "別の実装なし"):
            continue
        if role == "同じ入力":
            said, more = _input_row(found, start, o, m, decl)
            none_said = none_said or said
        else:
            more = _path_row(found, start, o, role, m, decl)
        errors += more
    return decl, errors + _impact_gaps(rows, decl, none_said)


def git_out(root, *args):
    """git の標準出力（前後の空白を除く）。失敗したら空。"""
    out = try_git(root, list(args))
    return out.stdout.strip() if out and out.returncode == 0 else ""


def main_only(root, start, tip):
    """統合先（origin/HEAD）だけが変え、今の中身（tip か作業ツリー）が統合先と同じファイルの集合。統合先を取り込んだ・載せ替えた分を数えないために使う。
    統合先を引けないときは空（init の時点からの差分を全部数える側に倒す）。start が無い（init の時点で docs/specs・docs/adr の外を追っていない repo）ときは空の木を起点にする。この branch がもう統合先に入った後は自分の変更も外れるが、
    それは手順の外（マージ済みの PR の直しは CLI init で新しい spec にする）で、早送りの取り込みと見分けられない（見分けずに承認の門を止める側に置く）。"""
    here = tip or "HEAD"
    ref = git_out(root, "rev-parse", "--verify", "--quiet", "refs/remotes/origin/HEAD^{commit}")
    if not ref:
        return set()
    base0 = git_out(root, "merge-base", start, ref) if start else EMPTY_TREE  # 統合先の線の上で、init の時点より前の点（stacked なら前の spec の分岐点）
    if not base0:
        return set()
    out = set()
    for merged in {git_out(root, "merge-base", here, ref), ref} - {""}:  # 取り込んだ点と、統合先の先端（取り込みの途中や squash の形）
        mine = set(git_lines(root, "diff", "--name-only", *stages.GATE_DIFF, merged, *([tip] if tip else [])))
        out |= set(git_lines(root, "diff", "--name-only", *stages.GATE_DIFF, base0, merged)) - mine
    return out


def grep(root, tip, words):
    """words のどれかを含むファイル（tip があればその commit の中、なければ作業ツリー）。"""
    hits = set()
    for word in sorted(words):
        found = git_lines(root, "grep", "-l", "-w", "-F", "-e", word, *([tip] if tip else []))
        hits |= {f.split(":", 1)[1] if tip else f for f in found}
    return hits


def diff_size(root, start, tip, decl):
    """init の時点（start）からの差分で (大きさ, 数の dict, 差分のファイルの数) を返す。統合先だけが変えたファイル（main_only）は数えない。tip が無ければ作業ツリーと、git がまだ追っていないファイルまでを数える。
    変えたファイルには影響範囲の変える・新規のパス（テストと docs/ の下を除く）を、呼び出し元には、変える関数の名前を含むファイルと、
    影響範囲の呼び出し元のパスを足す（変えたファイルの名前〔main・app など〕は、無関係のファイルにも当たるので grep しない）。別の実装は、同じ入力の名前を含むほかのファイルと、影響範囲の別の実装のパス（どれも数を増やす側だけに働く）。
    git が失敗したら例外を投げる。"""
    theirs = main_only(root, start, tip)
    if tip:
        files = [f for f in git_lines(root, "diff", "--name-only", *stages.GATE_DIFF, start, tip) if f not in theirs]
    else:
        files = ([f for f in git_lines(root, "diff", "--name-only", *stages.GATE_DIFF, start) if f not in theirs]
                 + git_lines(root, "ls-files", "--others", "--exclude-standard"))
    diffed = {f for f in files if not SPEC_FILES.search(f) and (counted(f) or f in decl["paths"])}  # 試作の有無は、数えるファイルか、影響範囲に書いたパスの差分で決める
    changed = {f for f in diffed | decl["paths"] if counted(f)}
    callers = {f for f in grep(root, tip, decl["names"]) if f not in changed and counted(f)} | (decl["callers"] - changed)
    others = ({f for f in grep(root, tip, decl["inputs"]) if counted(f)} | decl["others"]) - changed - callers
    counts = {"変える": len(changed), "呼び出し元": len(callers), "別の実装": len(others)}
    if counts["変える"] >= 6:
        size = "L"
    elif counts["変える"] <= 1 and counts["呼び出し元"] + counts["別の実装"] <= 2:
        size = "S"
    else:
        size = "M"
    return size, counts, len(diffed)


def counted_size(d, text, tip=None):
    """(大きさ, 差分のファイルの数, 説明, 影響範囲の ERROR の一覧) を返す。git が失敗したときは RuntimeError を投げる。"""
    start = load_state(d).get("start")
    if not start:
        raise RuntimeError("init の時点の commit が state.json に無い（init し直す）")
    root = repo_root(d)
    try:
        decl, errors = impact(root, start, text, origin_word=premises.origin_kind(load_state(d)))
        size, counts, diffed = diff_size(root, start, tip, decl)
    except (OSError, RuntimeError) as e:
        raise RuntimeError(f"差分を数えられない（git が失敗した: {e}）") from e
    return size, diffed, f"数えた大きさ {size}（" + "・".join(f"{k} {v}" for k, v in counts.items()) + "）", errors


# L の ERROR の文。範囲: 文だけを変え、出す条件は変えない。想定する脅威: なし（案内の文）。やらないこと: 目的の spec の道で ERROR を消すこと
DEPENDENT_SMALL = "依る spec のある spec は、承認の時点で S の試作を作れない。大きさを M 以上にする"
SPLIT_L = "大きさ L の spec は 1 本のまま合意しない。呼び出しの関係でまとまるファイルの塊ごとに spec を分け、それぞれを S か M にする"
GOAL_WAY = ("。目的の spec にするなら、ほかの ERROR を 0 にし、/autopilot の A の 3 の L の項のとおり照合役を回して 1 本のまま示し、"
            "`approve <dir> --by \"<返事の要約>\" --goal` で承認する（子へ分けるのは承認の後）")  # --goal を案内する spec（申告 L・discovery で、依る spec も親 spec も無い。子は --queue --by-advisor で承認する）にだけ足す
SPLIT_PR = "大きさが L になった。PR は 1 本にせず、呼び出しの関係でまとまるファイルの塊ごとに stacked PR に分ける"


def size_notes(d, s):
    """「大きさが L になった」の NOTE の本文の一覧を返す（NOTE: は付けない。`done` と `check --stage pr` が出す）。
    PR を作る前に、PR を分けるかを決められるようにする。範囲がマージ以上の spec は done が PR の後になるので、check --stage pr でも出す。
    申告の大きさか数えた大きさが L のとき出す。大きさの行が読めないときは L とみなす（cmd_size と同じ向き）。新しく作る repo は数えない。"""
    text = (d / "spec.md").read_text(encoding="utf-8")
    out = []
    stated, size_err = stated_size(COMMENT_BLOCK.sub("", section(text, "制約") or ""))
    size, detail = None, "数えていない"
    if size_err:
        stated, detail = "L", size_err
    if not is_new_repo(s):
        try:
            size, _, detail, _ = counted_size(d, COMMENT_BLOCK.sub("", section(text, "影響範囲") or ""))
        except RuntimeError as e:
            out.append(f"大きさを数えられない（{e}）。PR の大きさは差分を見て決める")
    if "L" in (stated, size):  # 合意し直しと自走中に育った L も、PR を作る前に受け持つ
        out.append(f"{SPLIT_PR}（申告 {stated or 'なし'}・{detail}）")
    return out


def size_errors(d, impact_text, stated, first_agreement, at_approve, goal_way="", at_start=False):
    """既存の repo の、申告した大きさと数えた大きさを突き合わせる。(errors, warnings) を返す。大きさは申告と数えた大きさの大きい側だけで決め、人の発言では小さくしない。L は初回の合意（first_agreement）でだけ止める。
    at_start は依る spec の着手の時点。spec を分けられる時点は過ぎているので、L は止めずに SPLIT_PR の NOTE にする（申告が数えた大きさより小さいときの ERROR も L では出さない）。"""
    if stated is None:
        return ["既存の repo では「## 制約」に `- 大きさ: <S|M|L>` を書く"], []
    try:
        size, diffed, detail, errors = counted_size(d, impact_text)
    except RuntimeError as e:
        return [str(e)], []
    if errors:
        return errors, []
    if at_start and "L" in (stated, size):
        return [], [f"{SPLIT_PR}（申告 {stated}・{detail}）"]
    if first_agreement and "L" in (stated, size):  # 合意し直しでは L を理由には止めない。実装はもう同じブランチにあり、spec を分けても PR は分かれない。PR は check --stage pr か done の NOTE で分けさせる
        return [f"{SPLIT_L}（申告 {stated}・{detail}）{goal_way}"], []
    if stated == "S" and diffed == 0:
        if at_approve:
            return ["大きさ S を確かめる試作の差分が無い。承認の前に試作を作って数えるか、大きさを M 以上にする"], []
        return [], [f"大きさ S は試作の差分がまだ無いので確かめていない（試作を作ったら lint を回し直す）。{detail}"]
    if SIZES.index(stated) >= SIZES.index(size):
        return [], [detail]
    return [f"大きさ {stated} は{detail}より小さい。「## 制約」を `- 大きさ: {size}` に直し、予算と実装の分け方も合わせる"], []


def _requirement_errors(text):
    """要件の行の検査。(ERROR の一覧, 要件の dict) を返す。"""
    errors = []
    pairs, bad = requirement_lines(text)
    for line in bad:
        errors.append(f"要件の行の形が読めない（`- R1: ...` の形で書く）: {line}")
    ids = [rid for rid, _ in pairs]
    for rid in sorted({r for r in ids if ids.count(r) > 1}):
        errors.append(f"{rid} が要件に 2 回以上ある")
    reqs = dict(pairs)
    if not reqs:
        errors.append("要件が無い（「## 要件」に `- R1: ...` の形で書く）")
    return errors, reqs


def _plan_errors(text, reqs):
    """QA の方向性の表と予算の検査。ERROR の一覧を返す。"""
    planned = set(QA_PLAN_ROW.findall(section(text, "QA の方向性") or ""))
    errors = [f"{rid} の確かめ方が「## QA の方向性」の表に無い" for rid in reqs if rid not in planned]
    if stages.budgets(text)[0] is None:
        errors.append("予算が無い（「## 制約」に `- 予算: <分> 分` の形で書く）")
    return errors


def _form_errors(text):
    """節・要件・QA の方向性・予算の検査。(ERROR の一覧, 要件の dict) を返す。"""
    errors = [f"spec.md に「## {name}」の節が無い" for name in SECTIONS if section(text, name) is None]
    req_errors, reqs = _requirement_errors(text)
    return errors + req_errors + _plan_errors(text, reqs), reqs


def _premise_lint(d, text, base):
    """「## 前提」の検査。(ERROR の一覧, NOTE の一覧) を返す。"""
    premise_text = COMMENT_BLOCK.sub("", section(text, "前提") or "")
    if not premise_text.strip():
        return ["「## 前提」を書く（目的に届くか・運用・普通のやり方・過去・既存の振る舞いについての前提）"], []
    return premises.check(repo_root(d), load_state(d).get("start"), premise_text, commit=base, origin_word=premises.origin_kind(load_state(d)))


def _goal_way(d, stated):
    """申告が L より小さいと --goal の lint が申告の小ささで止める。目的の spec に分ける道を示すのは、L の初回の合意で依る spec も親も無いときだけ。"""
    return GOAL_WAY if (stated == "L" and load_state(d).get("phase") == "discovery" and not after_name(d)
                        and not goal.parent_lines(d)[0]) else ""


def _existing_sections(text):
    """既存の repo の節と回帰テストの行の検査。(ERROR の一覧, 影響範囲の本文) を返す。"""
    errors = []
    body = {name: COMMENT_BLOCK.sub("", section(text, name) or "") for name in EXISTING_SECTIONS}
    for name in EXISTING_SECTIONS:
        if not body[name].strip():
            errors.append(f"既存の repo では「## {name}」を書く")
    if not REGRESSION.search(body["影響範囲"]):
        errors.append("既存の repo では「## 影響範囲」に `- 回帰テスト: <関係するテストを回すコマンド>` を書く")
    return errors, body["影響範囲"]


def _existing_repo_lint(d, text, stated, size_err, flags):
    """既存の repo の節と大きさの検査。(ERROR の一覧, NOTE の一覧) を返す。flags は (base, first_agreement, at_approve, goal_way, at_start)。"""
    base, first_agreement, at_approve, goal_way, at_start = flags
    errors, impact_text = _existing_sections(text)
    if size_err:
        return errors, []
    if base:
        more_err, size_warn = size_errors(d, impact_text, stated, first_agreement, at_approve, goal_way, at_start)
        return errors + more_err, size_warn
    # 依る spec の承認: 数えるのは着手のとき。行の形と申告だけを見る
    errors += impact(repo_root(d), None, impact_text, commit=False)[1]
    errors += ["既存の repo では「## 制約」に `- 大きさ: <S|M|L>` を書く"] if stated is None else []
    errors += [SPLIT_L + goal_way] if first_agreement and stated == "L" else []
    return errors, []


def _own_adr_errors(text):
    return [f"本文が自分の ADR を「{word}」で指している。ADR の番号は並行の branch と取り合って改番されるので、"
            "本文では「この spec の ADR」と書く（作り方の節では書いてよい）" for word in sorted(set(own_adr_words(text)))]


def _method_lint(text, reqs):
    """段・モデル・要件と作り方の表の検査。(ERROR の一覧, NOTE の一覧) を返す。"""
    errors = stages.lint(text, reqs) + __import__("ladder").lint(section(text, "モデル"))
    table_err, table_note = stages.method_table(text, reqs)  # 要件と作り方の表（本体は stages.py）
    return errors + table_err, table_note


def _closing_lint(d, text, warnings, first_agreement, night):
    """範囲・夜通しの前提・合意の ADR の段の行の検査。ERROR の一覧を返し、NOTE は warnings に足す（合意の ADR の NOTE が先、範囲と夜通しの NOTE が後）。
    night は夜通しの前提を見るときの (ahead, goal)、見ないなら None。"""
    import deploy  # 範囲と段の規則は PR の後のループと一緒に置く（このファイルの行の予算のため）
    more_err, more_warn = deploy.scope_lint(text, repo_root(d))
    pre_err, pre_warn = __import__("preflight").check(text, time.time() + night[0] * 60, goal=night[1]) if night else ([], [])  # 夜通しの前提は人がいる lint と承認のとき
    errors = more_err + pre_err + (__import__("rootcause").consent(d, text, warnings) if first_agreement else [])  # 合意の ADR の段の行（初回の合意だけ）
    warnings += more_warn + pre_warn
    return errors


def lint(d, at_approve=False, preflight=False, base=None, ahead=0, goal=False):
    """(errors, warnings) を返す。goal なら大きさ L を理由に止めない（目的の spec の承認）。base が偽なら init の時点との突き合わせを外し、書式だけを見る（依る spec の着手で回す）。
    base が None なら、着手の前の依る spec（「## 制約」に `- 依る spec:`）だけ外す。ahead は前に並ぶ spec の分。"""
    text = (d / "spec.md").read_text(encoding="utf-8")
    if base is None:
        base = not (load_state(d).get("phase") in ("discovery", "queued") and after_name(d))
    errors, reqs = _form_errors(text)
    warnings = []
    premise_errors, premise_notes = _premise_lint(d, text, base)
    errors += premise_errors
    warnings += premise_notes
    constraints = COMMENT_BLOCK.sub("", section(text, "制約") or "")
    stated, size_err = stated_size(constraints)
    errors += ([size_err] if size_err else []) + __import__("playbooks").lint(constraints)
    first_agreement = ((st := load_state(d)).get("phase") == "discovery" or (st.get("phase") == "queued" and st.get("queued_from", "discovery") == "discovery")) and not goal  # L を止めるのは初回の合意だけ（queued_from は queue に入れる前の phase。承認し直しは数えない）。目的の spec（--goal）は止めない
    goal_way = _goal_way(d, stated)
    at_start = bool(base and load_state(d).get("phase") == "queued" and after_name(d))  # 依る spec の着手（承認の lint は base が偽）
    errors += [DEPENDENT_SMALL] if first_agreement and stated == "S" and after_name(d) else []  # 前の spec の変更が載っていない木には試作を作れない
    if not is_new_repo(load_state(d)):
        more_err, more_warn = _existing_repo_lint(d, text, stated, size_err, (base, first_agreement, at_approve, goal_way, at_start))
        errors += more_err
        warnings += more_warn
    elif first_agreement and stated == "L":
        errors.append(SPLIT_L + goal_way)
    errors += _own_adr_errors(text) + __import__("undecided").lint(COMMENT_BLOCK.sub("", text))
    method_err, method_note = _method_lint(text, reqs)
    errors += method_err
    warnings += method_note
    errors += _closing_lint(d, text, warnings, first_agreement, (ahead, goal) if at_approve or preflight else None)
    for rid, body in reqs.items():
        for word in VAGUE:
            if word in body:
                warnings.append(f"{rid} に曖昧な語「{word}」がある。確かめられる形に直すとよい")
    return errors, warnings


MAX_ARTIFACT_BYTES = 200_000  # check が解析する qa.md・tasks.md の大きさの上限
MAX_ARTIFACT_LINE = 4_000  # 1 行の字数の上限（実データの証拠の欄の最長は 482 字）。TASK は行の長さに比例する
MAX_EVIDENCE_FILE = 2_000_000  # 証拠が指すファイルの大きさの上限
MAX_EVIDENCE_SCAN = 256_000_000  # 1 回の check で、証拠の名前を探すために走査するバイト数の合計の上限


def read_capped(f, limit):
    """上限 +1 バイトまでだけ読む（読む前に全量を読まない）。上限を超えていれば None を返す。"""
    with open(f, "rb") as h:
        data = h.read(limit + 1)
    return None if len(data) > limit else data


def bounded(d, name, errors):
    """成果物を読み、上限を超える分を ERROR にして、解析してよい行だけを返す（Stop hook の timeout より前に終えるため）。"""
    data = read_capped(d / name, MAX_ARTIFACT_BYTES)
    if data is None:
        errors.append(f"{name} が大きすぎる（{MAX_ARTIFACT_BYTES:,} バイトまで）。解析していない")
        return ""
    lines = []
    for i, line in enumerate(data.decode("utf-8").splitlines(), 1):
        if len(line) > MAX_ARTIFACT_LINE:
            errors.append(f"{name} の {i} 行目が長すぎる（{len(line):,} 字。{MAX_ARTIFACT_LINE:,} 字まで）。解析していない")
        else:
            lines.append(line)
    return "\n".join(lines)


def _task_problems(d, reqs, errors):
    """tasks.md を読み、終わっていないタスクと、受け持つタスクが無い要件を errors に積む。"""
    covered, count = set(), 0
    kept, bad = classify(bounded(d, "tasks.md", errors),
                         [("head", HEADING), ("note", TASK_NOTE), ("task", TASK)])
    for line in bad:
        errors.append(f"tasks.md の行の形が読めない（`- [x] T1: ... [R1]` か、タスクの下の `  - メモ: ...` で書く）: {line}")
    for name, m in kept:
        if name != "task":
            continue
        count += 1
        mark, tid, refs = m.groups()
        if mark == " ":
            errors.append(f"{tid} が終わっていない")
        covered.update(r.strip() for r in refs.split(",") if r.strip())
    if not count:
        errors.append("tasks.md にタスクが無い（`- [ ] T1: ... [R1]` の形で書く）")
    for rid in reqs:
        if rid not in covered:
            errors.append(f"{rid} を受け持つタスクが tasks.md に無い")


def _qa_rows(d, errors):
    """qa.md を読み、要件ごとの (結果, 証拠) を返す。形の誤りと重複は errors に積む。"""
    rows = {}
    kept, bad = classify(bounded(d, "qa.md", errors),
                         [("head", HEADING), ("table_head", QA_HEAD), ("sep", QA_SEP), ("row", QA_ROW)])
    for line in bad:
        errors.append(f"qa.md の行の形が読めない（`| R1 | pass か fail か unverified | 証拠 |` で書く）: {line}")
    for name, m in kept:
        if name != "row":
            continue
        if m.group(1) in rows:
            errors.append(f"qa.md に {m.group(1)} の行が 2 本ある。最新の結果の 1 行にする")
        else:
            rows[m.group(1)] = (m.group(2), m.group(3).strip())
    return rows


def _result_problems(root, reqs, rows, errors, notes):
    """要件ごとの QA の結果を見る。pass の証拠は evidence_problem で突き合わせる。"""
    seen = {"texts": {}, "found": set(), "scanned": 0}  # 1 回の check の中で、証拠のファイルを 1 回だけ読み、同じ名前を 1 回だけ探す
    for rid in reqs:
        if rid not in rows:
            errors.append(f"{rid} の QA の結果が qa.md に無い")
            continue
        result, evidence = rows[rid]
        if result == "unverified":
            if evidence:
                notes.append(f"{rid} は unverified（{evidence}）。PR 本文に書き、充足を主張しない")
            else:
                errors.append(f"{rid} は unverified だが理由が無い")
        elif result != "pass":
            errors.append(f"{rid} の QA の結果が {result}")
        else:
            problem = evidence_problem(root, evidence, seen)
            if problem:
                errors.append(f"{rid} の証拠: {problem}")


def check(d, stage="all"):
    """(errors, notes) を返す。stage="pr" は PR を作る前の検査（範囲の完了条件〔マージ・デプロイ・QA〕を見ない）。"""
    s = load_state(d)
    if s.get("phase") not in ("building", "done"):
        return [f"承認されていない（phase={s.get('phase')}）"], []
    if not (d / "spec.md").exists():
        return [f"spec.md が無い（{d / 'spec.md'}）。承認した spec.md を元の場所に戻す"], []
    errors, notes = [], []
    if sha(d) != s.get("spec_sha256"):
        errors.append("spec.md の要件・QA の方向性・制約などが承認の後に変わった。"
                      "spec.md を承認の時点に戻す。1 つの要件だけを変える必要があるなら `overnight.py park` でその要件を積む。"
                      "どの要件も進められないときだけ block する（直してよいのは「## 作り方」の節と、先頭の `- ADR:` 行の番号〔改番〕だけ。「## 要件と作り方」の節は直さない）")
    adr = adr_error(d)
    if adr:
        errors.append(f"{adr}（ADR を改番したなら、先頭の `- ADR:` 行をファイルの名前に合わせる）")
    reqs = requirements((d / "spec.md").read_text(encoding="utf-8"))
    _task_problems(d, reqs, errors)
    rows = _qa_rows(d, errors)
    _result_problems(repo_root(d), reqs, rows, errors, notes)
    import deploy
    errors += ladder_errors(s) + review_rules.review_errors(d, s) + review_rules.round_cap_errors(d, s)
    errors += deploy.stage_errors(d, s, {r: rows[r] for r in reqs if r in rows}, stage)
    return errors + (deploy.scope_errors(d, s) if stage != "pr" else []) + light_errors(d, s), notes


def ladder_errors(s):
    """レビューの記録と、行き詰まりの梯子（references/dead-end.md）の段を検査する。"""
    errors = []
    reviews = s.get("reviews") or []
    if not reviews:
        errors.append("最後のレビューが記録されていない（autopilot-reviewer を回し、autopilot.py review で記録する）")
    elif reviews[-1]["high"]:
        errors.append(f"最後のレビューに high（{', '.join(reviews[-1]['high'])}）が残っている。直してレビューし直す")
    parked = {p.get("req") for p in s.get("parked") or []}
    for rid, n in sorted((s.get("streak") or {}).items()):
        if n < LADDER_REWORK or rid in parked:
            continue
        if len((s.get("reworks") or {}).get(rid, [])) < MAX_REWORKS:
            errors.append(f"{rid} は失敗のあった巡が累計 {n} 巡。作り方を変える"
                          "（references/dead-end.md の 2。新しい ADR を書き、autopilot.py rework で記録する）")
        else:
            errors.append(f"{rid} は作り直しを {MAX_REWORKS} 回しても満たせない。autopilot.py block で人に戻す")
    return errors


def without_note(text):
    """末尾の 1 組の（…）を注記として除く（中の括弧は対にして数える。対にならなければ除かない）。"""
    if not text.endswith("）"):
        return text
    depth = 0
    for i in range(len(text) - 1, -1, -1):
        depth += {"）": 1, "（": -1}.get(text[i], 0)
        if depth == 0:
            return text[:i]
    return text


def without_tail(text):
    """末尾の区切り（空白・、・,・。）と「 と」を、右から 1 回の走査で除く。"""
    i = len(text)
    while i:
        c = text[i - 1]
        if c.isspace() or c in "・、,。" or (c == "と" and i >= 2 and text[i - 2].isspace()):
            i -= 1
        else:
            break
    return text[:i]


def evidence_items(root, tests):
    """pass の証拠の欄を、テストの並びに区切る。区切りの候補（EVIDENCE_SEP）の後ろの `::` の前が空か repo のファイルのときだけ区切る（名前の中の ・、 は前の名前に戻す）。"""
    out, start = [], 0
    for m in EVIDENCE_SEP.finditer(tests):
        head = tests[m.end():].split("::", 1)[0].strip().strip("`")
        try:
            if head and not (root / head).is_file():
                continue
        except OSError:
            continue
        out.append(tests[start:m.start()])
        start = m.end()
    return out + [tests[start:]]


def _load_evidence(root, path, seen):
    """証拠が指すファイルを seen["texts"] に 1 回だけ読む。無い・大きすぎる・読めないときは問題を返す。"""
    if path not in seen["texts"]:
        try:
            f = root / path
            data = read_capped(f, MAX_EVIDENCE_FILE) if f.is_file() else False
        except OSError as e:
            return f"{path} が読めない（{e.strerror or e}）"
        seen["texts"][path] = data if data in (None, False) else data.decode("utf-8", errors="replace")
    text = seen["texts"][path]
    if text is False:
        return f"{path} が無い"
    if text is None:
        return f"{path} が大きすぎる（{MAX_EVIDENCE_FILE:,} バイトまで）。テストのファイルでなければ cmd: で書く"
    return None


def _missing_name(path, names, seen):
    """ファイルの中に名前が全部あるかを見る。無い名前と、探す量の超過は問題を返す。"""
    text = seen["texts"][path]
    for name in names:
        if (path, name) in seen["found"]:
            continue
        seen["scanned"] += len(text)
        if seen["scanned"] > MAX_EVIDENCE_SCAN:
            return f"証拠の名前を探す量が多すぎる（{MAX_EVIDENCE_SCAN:,} バイトまで）。並べるテストを減らす"
        if name not in text:
            return f"{path} に「{name}」が無い"
        seen["found"].add((path, name))
    return None


def evidence_problem(root, evidence, seen=None):
    """pass の証拠の欄を EVIDENCE_* の文法で読み、テストが 1 つでも無ければ問題を返す。
    seen は 1 回の check の中で共有する、読んだファイル・見つけた名前・走査したバイト数。"""
    seen = seen if seen is not None else {"texts": {}, "found": set(), "scanned": 0}
    body = without_note(evidence.strip())
    m = EVIDENCE_FREE.search(body)
    tests, free = (body[:m.start()], body[m.start():]) if m else (body, "")
    if free and not free.split(":", 1)[1].strip():
        return "中身が空"
    tests, _, rest = tests.partition("。")  # 。の後ろは文（「。加えて cmd: ...」など）。テストを書き足すなら 。で切らない
    if "::" in rest:
        return EVIDENCE_FORMS
    tests = without_tail(tests)
    if not tests:
        return None if free else EVIDENCE_FORMS
    path = None
    for item in evidence_items(root, tests):
        p, sep, names = item.strip().strip("`").partition("::")
        path = p.strip() or path
        names = [n.strip() for n in names.split("::")]
        names[-1] = EVIDENCE_PARAM.sub("", names[-1])
        if not sep or not path or not all(names):
            return EVIDENCE_FORMS
        problem = _load_evidence(root, path, seen) or _missing_name(path, names, seen)
        if problem:
            return problem
    return None


def spec_dirs(root):
    return [f.parent for f in sorted((root / "docs" / "specs").glob("*/state.json"))]


def active(root):
    found = []
    for d in spec_dirs(root):
        try:
            if load_state(d).get("phase") == "building":
                found.append(d)
        except (OSError, ValueError, AttributeError):
            continue
    return found


def has_code(root):
    """docs/specs・docs/adr の外に、ファイルが 1 つでもあるか（ファイルの種類は見ない）。

    git の中なら git が追っているファイルで、git の外（上のどこにも .git が無い）ならファイルシステムで決める。
    .git があるのに git が失敗したか、git を呼べなければ、決められないので止める。
    """
    out = try_git(root, ["ls-files", "-z"], text=False)  # git を呼べなければ None。git の外なら下のファイルシステムの数え方に進む
    if out and out.returncode == 0:
        return any(not f.startswith((b"docs/specs/", b"docs/adr/")) for f in out.stdout.split(b"\0") if f)
    if any((p / ".git").exists() for p in (root, *root.parents)):
        sys.exit(f"git ls-files が失敗したので、既存の repo かを決められない: {out.stderr.decode(errors='replace').strip() if out else 'git を呼べない'}")
    for dirpath, dirs, files in os.walk(root):
        rel = Path(dirpath).relative_to(root)
        dirs[:] = [d for d in dirs if (rel / d).as_posix() not in ("docs/specs", "docs/adr")]
        if files:
            return True
    return False


def cmd_init(a):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", a.slug):
        sys.exit("slug は英小文字・数字・ハイフンで書く")
    root = repo_root(Path.cwd())
    d = root / "docs" / "specs" / f"{datetime.date.today():%Y-%m-%d}-{a.slug}"
    if d.exists():
        sys.exit(f"{d} はもうある")
    existing = has_code(root)
    d.mkdir(parents=True)
    for name in ARTIFACTS:
        (__import__("ladder").write_spec if name == "spec.md" else shutil.copy)(TEMPLATES / name, d / name)
    s = {"phase": "discovery", "slug": a.slug, "created_at": time.time(), "existing": existing, "init_start": None}  # init_start は start の控え（置き換わらない。照合の起点が置き換わったかを見る）
    if existing:
        out = try_git(root, ["rev-parse", "--verify", "HEAD"])  # git を呼べなければ None（git の外でファイルを数えたとき）
        s["start"] = s["init_start"] = out.stdout.strip() if out and out.returncode == 0 else None  # 無ければ lint が大きさを数えられずに止める
    if s.get("start"):
        # spec を commit する慣行の無い repo（init の時点で docs/specs・docs/adr の下を 1 つも追っていない）では、その置き場を commit から外す
        tracked = git_lines(root, "ls-files", "--", "docs/specs/", "docs/adr/")
        uncommitted = [k for k in ("docs/specs/", "docs/adr/") if not any(f.startswith(k) for f in tracked)]
        if uncommitted:
            s["uncommitted"] = uncommitted
        keep_out_of_commits(root, uncommitted)
    save_state(d, s)
    open_record(os.environ.get("CLAUDE_CODE_SESSION_ID"))
    exclude_check_scripts(root)
    keep_run_records_out(root, s)
    if s.get("uncommitted"):
        print(f"NOTE: この repo は {'・'.join(s['uncommitted'])} の下を commit していない。{'・'.join(s['uncommitted'])} は "
              "commit しない（置き場に中身が `*` の .gitignore を書いた。git add -f もしない）。spec を commit しないときは要件の要約を、"
              "ADR を commit しないときは作り方の選択を、PR の本文に書く", file=sys.stderr)
    print(d)
    return 0


def keep_out_of_commits(root, uncommitted):
    """追っていない置き場には中身が `*` の .gitignore を書き（そのファイル自身も無視され、効くのはこの worktree だけ）、
    追い始めた置き場からは、前の init が書いたその .gitignore を消す。"""
    for k in ("docs/specs/", "docs/adr/"):
        p = root / k / ".gitignore"
        if k in uncommitted:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("*\n", encoding="utf-8")
        elif p.is_file() and p.read_text(encoding="utf-8") == "*\n" and not git_lines(root, "ls-files", "--", str(p.relative_to(root))):
            p.unlink()


def keep_run_records_out(root, s):
    """docs/specs を追う repo だけ、置き場の .gitignore に実行の記録の行を足し（重ねず、ほかの行は残す）、git がまだ追う分は外し方を NOTE に出す。"""
    if "docs/specs/" in (s.get("uncommitted") or []):
        return
    ignore = ("*/state.json", "*/awaits.jsonl", "*/handoff.md", "*/watch-report.md", "*/await.json", "*/.await.json.*", "*/.state.json.*", "*/state.json.consent-broken-*")
    spec = [f":(glob)docs/specs/{ln}" for ln in ignore]  # pathspec の `*` は `/` をまたぐので glob にして .gitignore の行と同じ範囲にする
    p = root / "docs" / "specs" / ".gitignore"
    lines = p.read_text(encoding="utf-8").splitlines() if p.is_file() else []
    p.write_text("".join(f"{ln}\n" for ln in [*lines, *(x for x in ignore if x not in lines)]), encoding="utf-8")
    out = try_git(root, ["ls-files", "-z", "--", *spec])
    if n := len([f for f in out.stdout.split("\0") if f]) if out and out.returncode == 0 else 0:
        print(f"NOTE: 実行の記録（{'・'.join(x[2:] for x in ignore)}）を git がまだ {n} 件追っている。ファイルは消さずに外すには `git ls-files -z -- {' '.join(map(repr, spec))} | xargs -0 git rm --cached -q --` を回す（init は index を変えない）", file=sys.stderr)


def commit_note(s):
    """done の後に commit するものの知らせ。spec を commit しない repo では commit させない。"""
    if "docs/specs/" in (s.get("uncommitted") or []):
        return "spec・state.json・qa.md・tasks.md は commit しない（この repo は docs/specs を commit していない）"
    return "state.json・awaits.jsonl は commit しない（docs/specs/.gitignore で外してある）。qa.md・tasks.md を commit する"


def exclude_check_scripts(root):
    """評価役が直しの確かめのために残す .autopilot-qa/ を、git add -A が拾わないようにする（git の外では何もしない）。"""
    out = try_git(root, ["rev-parse", "--git-path", "info/exclude"])
    if not out or out.returncode != 0:
        return
    p = Path(out.stdout.strip())
    p = p if p.is_absolute() else root / p
    lines = p.read_text(encoding="utf-8").splitlines() if p.exists() else []
    if ".autopilot-qa/" not in lines:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("\n".join([*lines, ".autopilot-qa/"]) + "\n", encoding="utf-8")


def cmd_lint(a):
    """lint の CLI。state.json の無いディレクトリ（Issue 306）は、lint・goal とも enter に投げ返して state.missing_line の 1 行にする。
    範囲: lint と goal の、state.json の無いディレクトリでの FileNotFoundError・NotADirectoryError の文だけ。権限の誤りと state.json のあるディレクトリの文は変えない
    想定する脅威: 事故（spec を init していない作業ツリーやパスの打ち間違いに打つ）だけ
    やらないこと: 通す・止めるの判定と終了コードを変えること"""
    __import__("goal").refuse_mix(a)  # approve --goal と同じく --queue と一緒には使えない
    try:
        errors, warnings = lint(Path(a.dir), at_approve=a.goal, preflight=True, goal=a.goal, ahead=ahead_minutes(Path(a.dir)) if a.queue else 0)
        errors += consent.refusals(Path(a.dir), goal=True) if a.goal else []  # approve --goal が人の発言のほかで断る検査（依る spec・phase・ADR 行）
    except OSError as e:  # spec.md や state.json を開けない（読み取り権が無い）。traceback にせず、lint を通せないと返す
        if isinstance(e, (FileNotFoundError, NotADirectoryError)) and not os.path.lexists(os.path.join(a.dir, "state.json")):
            raise  # state.json の無いディレクトリは、enter が state.missing_line の 1 行にする（Issue 306）
        return report([f"spec.md を読めない（{type(e).__name__}）。{a.dir} の権限を確かめる"], [], "")
    code = report(errors, warnings, "lint: OK")
    if not errors:
        for note in consent.record(Path(a.dir)):  # 通った中身を、承認の門の起点に使えるよう残す（approve の中の lint は残さない）
            print(f"NOTE: {note}")
    return code


def queue_minutes(d):
    """承認から夜の終わりまでの見込み（予算とマージ後の予算）。"""
    try:
        budget, post = stages.budgets((d / "spec.md").read_text(encoding="utf-8"))
    except FileNotFoundError:  # 別のブランチの spec（spec.md が作業ツリーに無い）の見込みは数えない
        return 0
    return budget + post


def session_of(d):
    return os.environ.get("CLAUDE_CODE_SESSION_ID") or last_user_prompt(d)[1]


def ahead_minutes(d):  # このセッションで d の前に並ぶ spec（queued と building）の見込みの合計。lint --queue と approve --queue が使う
    return sum(queue_minutes(x) for x, s in read_specs(read_recorded(session_of(d)), "自走中かもしれないので、直してから打ち直す")[0] if x.resolve() != d.resolve() and s.get("phase") in ("queued", "building"))


def dependency_dirs(d, name, session):
    """後の spec d が依る spec（名前 name）のディレクトリの一覧。まずこのセッションの記録から引く。
    無ければ、d と同じ置き場の同じ名前で phase が done のものを引く（`/` を含む・`.`・`..` の名前、state.json が読めないときは引かない）。"""
    found = [x for x in read_recorded(session) if x.name == name]
    if found or "/" in name or name in (".", ".."):
        return found
    try:
        phase = load_state(d.parent / name).get("phase")
    except (OSError, ValueError, AttributeError):
        return []
    return [d.parent / name] if phase == "done" else []


def queue_lint(d):
    """approve --queue の lint。前に並ぶ spec の予算を足して夜通しの前提を見る。依る spec があれば、
    init の時点との突き合わせ（前提の path・影響範囲・大きさ）は着手のときに回す。"""
    extra = ahead_minutes(d)
    name = after_name(d)
    if name is None:
        return lint(d, at_approve=True, ahead=extra)
    errors, warnings = lint(d, at_approve=True, base=False, ahead=extra)
    if not dependency_dirs(d, name, session_of(d)):
        errors.append(f"依る spec {name} がこのセッションの記録に無い。依る spec を先に承認する")
    return errors, warnings


def enqueue(d, s, by, session, warnings):
    deps = dependency_dirs(d, name, session) if (name := after_name(d)) else []
    if name and len(deps) == 1: remember(d, deps[0])  # noqa: E701  依る spec が done・block で記録から外れても引けるよう、承認のときに対を残す
    prev = [{"approved_at": s.get("approved_at"), "approved_by": s["approved_by"], "queued_on": s.get("blocked")}] if isinstance(s.get("approved_by"), str) else []  # 上書きする前の承認を history に残す（どの経路の承認も）。着手の begin が上書き後の承認を写した行は、queued_on で朝の報告が数えない（morning._copied）
    s.update(phase="queued", queued_from=s.get("phase"), queued_at=time.time(), approved_by=by, spec_sha256=sha(d), after=name, history=[*(s.get("history") or []), *prev])  # 手元のパスを残さないため名前だけ（利用する repo では state.json が commit されうる）
    take_over(d, session, "承認")
    save_state(d, s)
    return report([], warnings, f"queued: 承認した。{NEXT} で承認した順に着手する（人の発言は要らない）")


def since_of(s, spec_mtime):  # spec_mtime は承認の起点（consent.origin）
    """承認の門が「いつより後」を見るか。(時刻, 何の後か)。承認の起点（consent.origin）を、block・done の時刻が超えればそれ。"""
    since, what = spec_mtime, "承認の起点（lint が中身を初めて見た時刻か、lint を通していなければ spec.md の最後の変更）"
    if s.get("phase") == "blocked" and float((s.get("blocked") or {}).get("at", 0)) > since:
        since, what = float(s["blocked"]["at"]), "block"
    if s.get("phase") == "done":  # done の前の発言では戻さない。done の時刻が読めなければ戻さない
        done_at = s.get("done_at")
        if isinstance(done_at, bool) or not isinstance(done_at, (int, float)):
            sys.exit("done の時刻（state.json の done_at）が読めないので approve しない")
        if done_at > since:
            since, what = float(done_at), "done"
    return since, what


def scope_sha(text):
    """`## 自走の範囲` の節の中身のハッシュ。コメントと前後の空白は外す。"""
    return hashlib.sha256(COMMENT_BLOCK.sub("", text or "").strip().encode("utf-8")).hexdigest()


def human_errors(s, scope):
    """相談役では承認し直せない形（人の返事が要る）の ERROR。phase と自走の範囲だけを見る（相談役の条件は advisor_approval.reply_errors）。"""
    if s.get("phase") != "blocked":
        return [f"相談役で承認し直せるのは、承認を記録した spec（人の承認の無い軽量フローの spec を含む）の block の後だけ（phase={s.get('phase')}）。人の返事が要る"]
    if not s.get("scope_sha256"):
        return ["最後の承認のときの自走の範囲の節の記録が無い（この版より前に承認した spec）。人の返事が要る"]
    if s["scope_sha256"] != scope:
        return ["`## 自走の範囲` の節が最後の承認のときと違う（範囲を変える承認し直し）。人の返事が要る"]
    if len(review_rules.high_rounds(s)) >= review_rules.ROUND_CAP:
        return [f"最後の承認の後に、high のあった評価役の巡が要件によらない上限（{review_rules.ROUND_CAP} 巡）に届いた。人の返事が要る"]
    return []


def scope_of(d): return scope_sha(section((d / "spec.md").read_text(encoding="utf-8"), "自走の範囲"))  # 今の節のハッシュ。承認のときの scope_sha256 と突き合わせる


def reply_needed(s, d):  # block の後の spec が、相談役で承認し直せず人の返事が要る形か。承認の門（cmd_approve）と同じ 2 つ（軽量フローの大きさ・範囲の節と巡の上限）を見る。block と status の案内が使う
    text = (d / "spec.md").read_text(encoding="utf-8")
    return reapproval_errors(s, text) or human_errors(s, scope_sha(section(text, "自走の範囲")))


def advisor_gate_errors(s, text, scope, queued):  # 相談役だけで承認する前の門。壁打ち中の最初の承認と、block の後の承認し直しで見る形が違う
    if s.get("phase") == "discovery" and not queued: return first_errors(text)  # noqa: E701
    return reapproval_errors(s, text) + human_errors(s, scope)


def cmd_approve(a):
    d, busy = Path(a.dir), None if a.queue else running_other(Path(a.dir), session_of(Path(a.dir)))  # ほかの spec が自走中なら、block の後の承認し直しは行列に入れる（lint・門は --queue なしのまま。着手のとき next が lint し直す）
    import advisor_approval, goal  # noqa: E401
    goal.refuse_mix(a)
    errors, warnings = queue_lint(d) if a.queue else lint(d, at_approve=True, goal=a.goal)
    errors += consent.after_errors(d, a.queue)
    if errors:
        return report(errors, warnings, "")
    s = load_state(d)
    text = (d / "spec.md").read_text(encoding="utf-8")
    scope = scope_sha(section(text, "自走の範囲"))
    child = a.by_advisor and a.queue and s.get("phase") == "discovery"  # 目的の spec の子の承認（親の記録と相談役 2 本で通す）
    if a.by_advisor and not child and (errors := advisor_gate_errors(s, text, scope, a.queue)): return report(errors, warnings, "")  # noqa: E701
    if errors := consent.phase_errors(d, a.goal): return report(errors, warnings, "")  # 相談役の検査の後、人の発言の門の前  # noqa: E701
    since, what = since_of(s, consent.origin(d, s))
    session = os.environ.get("CLAUDE_CODE_SESSION_ID") if a.by_advisor else require_user_after(d, since, what)
    errors, excused = (goal.child_errors(d, scope, session, since) if child else advisor_approval.reply_errors(session, since, d)) if a.by_advisor else ([], [])
    if errors:
        if child:  # 断った子も、spec.md が追われないブランチへ切り替えた後に親の要件の受け持ちから落ちないよう、親のつながりを残す（ここだけ自分で save する）
            goal.remember_parent(d, s)
            save_state(d, s)
        return report(errors, warnings, "")
    by = (advisor_approval.BY_PREFIX if a.by_advisor else "") + stages.masked(d, a.by)  # 承認の要約の手元のパスは伏せる（印は伏せる文の外）
    if a.goal: return goal.approve(d, by, scope, warnings, session)  # noqa: E701
    advisor_approval.record_approval(s, scope, excused)  # 次の --by-advisor が突き合わせる控えと、数えなかった確かめられないの主張を state に置く（enqueue・begin はそのまま save する）
    goal.remember_parent(d, s)  # 承認の道（--queue の有無・--by・--by-advisor・block の後の承認し直し）を問わず、spec.md が追われないブランチへ切り替えた後も goal・次の子の承認が親のつながりを読めるように残す
    if a.queue or busy: return enqueue(d, s, by, session, warnings + ([f"{busy} が自走中なので、自走させずに行列に入れた（その spec の後に lineup.py next が着手する）"] if busy else []))  # noqa: E701
    budget = begin(d, s, by, s.get("phase"))
    take_over(d, session, "承認")
    save_state(d, s)
    return report([], warnings, f"approved: 予算 {budget} 分。ここから自走する")


def cmd_size(a):
    """評価役が観点 8 に使う大きさ（申告と、init の時点から tip までの差分で数えた大きさの大きい側）を出す。"""
    d = Path(a.dir)
    try:
        text = (d / "spec.md").read_text(encoding="utf-8")
        stated, size_err = stated_size(COMMENT_BLOCK.sub("", section(text, "制約") or ""))
        size, _, detail, errors = counted_size(d, COMMENT_BLOCK.sub("", section(text, "影響範囲") or ""), a.tip)
        if size_err or errors:
            raise RuntimeError(size_err or errors[0])
    except Exception as e:  # 数えられないときは大きい側に倒す
        print(f"ERROR: {e}。観点 8 の大きさ: L（数えられないので大きい側に倒す）")
        return 1
    print(f"{detail}。申告 {stated or 'なし'}。観点 8 の大きさ: {max(size, stated or 'S', key=SIZES.index)}")
    return 0


def cmd_check(a):
    d = Path(a.dir)
    errors, notes = check(d, a.stage)
    if a.stage == "pr" and not errors and (d / "spec.md").exists():  # PR を作る前に、PR を分けるかを決められるようにする（done の NOTE と同じ）。errors があるときは base と同じ ERROR だけ出す
        notes += size_notes(d, load_state(d))
    return report(errors, notes, "check: OK")


def cmd_done(a):
    d = Path(a.dir)
    errors, notes = check(d)
    if report(errors, notes, "check: OK"):
        return 1
    s = load_state(d)
    was_done = s.get("phase") == "done"
    s.update(phase="done", done_at=time.time())
    s["anomalies"] = done_anomalies(s, path := session_transcript())
    s["main_usage"] = done_usage(s, path)
    save_state(d, s)
    release(d)
    if not was_done:
        __import__("runlog").record(d, s, "done", s["done_at"])
    minutes = lambda since: round((s["done_at"] - since) / 60, 1)  # noqa: E731
    print(f"done: 承認から {minutes(s['approved_at'] + s.get('paused_sec', 0))} 分（確認待ちを除く）、着手から {minutes(s['created_at'])} 分。異常: {anomaly_line(s.get('anomalies') or {})}。{commit_note(s)}")
    print(f"main: {usage_line(s['main_usage'])}")
    for line in size_notes(d, s):
        print(f"NOTE: {line}")
    print("\n".join(morning.report(d)))
    morning.notify(d)
    return 0


def cmd_block(a):
    d = Path(a.dir)
    reqs = requirements((d / "spec.md").read_text(encoding="utf-8"))
    if a.req not in reqs:
        sys.exit(f"{a.req} は spec.md の要件に無い")
    if not a.reason.strip() or not a.evidence.strip():
        sys.exit("--reason と --evidence は空にできない")
    s = load_state(d)
    if s.get("phase") not in ("building", "wait"):
        refuse(s, "block は自走中（building）か確認待ち（wait）だけ受ける")
    gate = __import__("deploy").production_errors(d, s, done=False)
    if gate and not (a.no_rollback or "").strip():
        sys.exit(f"本番が良くない: {gate[0]}。戻してから block するか、戻せない理由を --no-rollback で書く（朝の報告の先頭に出る）")
    wait_at = float(s["wait"]["at"]) if s.get("phase") == "wait" and s.get("wait") else None
    s.update(phase="blocked", blocked=outside.mark(s, {"req": a.req, "reason": stages.masked(d, a.reason), "evidence": stages.masked(d, a.evidence),
                                                       "at": time.time(), **({"no_rollback": stages.masked(d, a.no_rollback)} if gate else {})}, a.outside))
    s["anomalies"] = done_anomalies(s, path := session_transcript())  # 朝の報告に出す前に、Stop hook が数えた発言を判定し直す（done と同じ）
    s["main_usage"] = done_usage(s, path)
    save_state(d, s)
    release(d)
    __import__("runlog").record(d, s, "block", s["blocked"]["at"], top_end=wait_at or s["blocked"]["at"])
    print(f"blocked: {a.req}。{outside.block_guidance(s, d, scope_of(d), reply_needed(s, d), __import__('advisor_approval').ASKED)}")
    morning.notify(d)
    return 0


def cmd_wait(a):
    d = Path(a.dir)
    if not a.reason.strip():
        sys.exit("--reason は空にできない")
    s = load_state(d)
    if s.get("phase") != "building":
        refuse(s, "wait は自走中（building）だけ受ける")
    gate = __import__("deploy").production_errors(d, s, done=False)
    if gate:
        sys.exit(f"本番が良くないまま wait にしない: {gate[0]}")
    s.update(phase="wait", wait={"reason": stages.masked(d, a.reason), "at": time.time()})
    save_state(d, s)
    print("wait: 確認を人に 1 通で示す。返事を受けたら resume で戻る")
    return 0


def cmd_resume(a):
    d = Path(a.dir)
    s = load_state(d)
    if s.get("phase") == "blocked":  # 外の原因の block は、spec が承認のときと同じなら人の発言なしに戻る（outside.py）
        if msg := outside.resume_refusal(s, d, scope_of(d)) or (not s.get("wait") and (b := running_other(d, session_of(d))) and f"{b} が自走中なので戻さない。その spec が done か block になってから、lineup.py next より先に resume する"): refuse(s, msg)  # wait に戻る道は building にならないので断らない（Issue #384）
        take_over(d, os.environ.get("CLAUDE_CODE_SESSION_ID"), "再開")
        print(outside.resumed_line(outside.resume(s, time.time())))
        save_state(d, s)
        return 0
    if s.get("phase") != "wait":
        refuse(s, "resume は wait の後だけ受ける")
    session = require_user_after(d, float(s["wait"]["at"]), "wait")
    s.setdefault("history", []).append({"phase": "wait", **s["wait"]})
    s.update(phase="building", wait=None, paused_sec=s.get("paused_sec", 0) + time.time() - float(s["wait"]["at"]))
    take_over(d, session, "再開")
    save_state(d, s)
    print("resume: 自走に戻る")
    return 0


def cmd_adopt(a):
    """自走中・確認待ちの spec を、このセッション（CLAUDE_CODE_SESSION_ID）が引き継ぐ。以後は Stop hook が止める。"""
    d = Path(a.dir)
    s = load_state(d)
    if s.get("phase") not in ("building", "wait", "queued"):
        refuse(s, "adopt は自走中（building）・確認待ち（wait）・着手待ち（queued）だけ受ける")
    take_over(d, os.environ.get("CLAUDE_CODE_SESSION_ID"), "引き継ぎ")
    pause_since_last_activity(d)  # 前のセッションが止まってから今までを予算から外す（開き直したときと同じ）
    print("adopt: このセッションが引き継いだ。" + ("確認待ちなので、人の返事を受けてから resume で戻る" if s.get("phase") == "wait" else "/autopilot の C の手順で続ける"))
    return 0


def status(d):
    """再開のときに読む状態（phase・予算・梯子・残り・続け方）を行で返す。読めなければ例外を投げる。"""
    s = load_state(d)
    phase = s.get("phase")
    lines = [f"{d}: phase={phase}", *([a] if (a := approver_line(s)) else [])]
    if phase == "building":
        import deploy
        elapsed, budget, label = deploy.budget_view(d, s)
        lines.append(f"{label} {elapsed:.0f} 分 / 予算 {budget:.0f} 分（確認待ち・機械の待ちを除く）")
        if deploy.await_record(d):
            lines.append(f"機械の待ち: {d / deploy.AWAIT_FILE} がある。待ちのプロセスが死んでいれば、overnight.py await を起動し直す")
        for rid, n in sorted((s.get("streak") or {}).items()):
            if n:
                lines.append(f"{rid}: 失敗のあった巡が累計 {n} 巡（references/dead-end.md の段に従う）")
        for rid, adrs in sorted((s.get("reworks") or {}).items()):
            if adrs:
                lines.append(f"{rid}: 作り直し {len(adrs)} 回（{', '.join(adrs)}）")
        errors, _ = check(d)
        lines += [f"残り: {e}" for e in errors] or ["残り: なし。autopilot.py done を実行する"]
    if phase != "blocked":
        lines.append(handbook.follow(d, s))
    elif (d / "spec.md").is_file():
        lines.append(outside.status_line(s, d, scope_of(d), reply_needed(s, d), __import__('advisor_approval').ASKED))
    else:  # 子のブランチの外へ切り替えた後。spec.md を読む判定は使えないので、state.json の記録だけで案内する
        lines.append(outside.detached_line(s, d))
    return lines + goal.handoff_lines(d) + [handbook.next_line(d, s)]


def cmd_status(a):
    """status の CLI。spec のディレクトリか state.json が無ければ、traceback ではなく 1 行で終わる（status は例外を呼び出し元に任せる）。

    範囲: CLI の status に、state.json が無いときの 1 行の終わり方を足すだけ。status の関数と、読める state.json の出力は変えない
    想定する脅威: 事故（パスの打ち間違い・消えた worktree）だけ
    やらないこと: 壊れた state.json（JSON の誤り・足りない鍵）の扱いを変えること、ほかの subcommand の同じ扱い
    """
    d = Path(a.dir)
    try:
        (d / "state.json").stat()  # is_file は権限の誤りも False にして「無い」と案内してしまうので、無いときだけを拾う
    except (FileNotFoundError, NotADirectoryError):
        sys.exit(missing_line(str(d)))
    print("\n".join(status(d)))
    return 0


def pause_since_last_activity(d):
    """自走中の spec の、最後の活動から今までを確認待ちと同じく予算から外す（中断の後の再開のとき）。"""
    s = load_state(d)
    if s.get("phase") != "building":
        return
    last = float(s.get("last_active_at") or s["approved_at"])
    s["paused_sec"] = float(s.get("paused_sec", 0)) + max(0.0, time.time() - last)
    save_state(d, s)


def cmd_active(a):
    for d in active(repo_root(Path.cwd())):
        print(d)
    return 0


def building_state(d):
    s = load_state(d)
    if s.get("phase") != "building":
        refuse(s, "自走中（building）だけ受ける")
    return s, requirements((d / "spec.md").read_text(encoding="utf-8"))


def add_fail(s, rid, source, evidence):
    """失敗を記録する。数えるのは次のレビューの巡（1 つの巡で何件あっても 1 回）。"""
    s.setdefault("fails", {}).setdefault(rid, []).append({"from": source, "evidence": evidence, "at": time.time()})
    return f"{rid}: 失敗を記録した。次のレビューの巡で 1 回として数える"


def ladder_message(rid, n):
    if n >= LADDER_REWORK:
        return f"{rid}: 失敗のあった巡が累計 {n} 巡。作り方を変える（references/dead-end.md の 2）"
    if n >= LADDER_INVESTIGATE:
        return f"{rid}: 失敗のあった巡が累計 {n} 巡。推測で直さず原因を調べる（references/dead-end.md の 1）"
    return f"{rid}: 失敗のあった巡が累計 {n} 巡"


def cmd_fail(a):
    d = Path(a.dir)
    s, reqs = building_state(d)
    if a.req not in reqs:
        sys.exit(f"{a.req} は spec.md の要件に無い")
    if a.source not in FAIL_SOURCES:
        sys.exit(f"--from は {' / '.join(FAIL_SOURCES)} のどれか")
    if not a.evidence.strip():
        sys.exit("--evidence は空にできない")
    msg = add_fail(s, a.req, a.source, stages.masked(d, a.evidence))
    if a.source == "impl":  # 実装役が満たせなかったら、次のレビューを待たずに段を上げて作り直す（上げた段を渡すたびに 1 段）
        reviews = s.get("reviews") or []
        msg += "\n" + (raise_impl(d, s, a.req, "実装役の失敗", reviews[-1]["at"] if reviews else float(s.get("approved_at", 0)))
                       or f"{a.req}: 上げた段をまだ渡していないので、段はそのまま")
    save_state(d, s)
    print(msg)
    return 0


def raise_impl(d, s, rid, reason, since, at=None):
    """その要件の実装役の段を 1 段上げて記録し、文を返す。since（巡の始め）か、その要件を最後に渡した dispatch の
    遅い方の後にもう上げていれば上げずに None（上げた段をまだ渡していない）。渡し直すたびに 1 段上がる。
    review の巡で上げるときの at はその巡の記録の時刻（次の巡の since と、上げた後のレビューの数えを揃える）。"""
    import ladder
    raises = s.setdefault("raises", [])
    since = max([since] + [float(x["at"]) for x in s.get("dispatches") or [] if rid in (x.get("reqs") or [])])
    if any(r.get("role") == "impl" and r.get("req") == rid and float(r["at"]) > since for r in raises):
        return None
    sec = section((d / "spec.md").read_text(encoding="utf-8"), "モデル")
    before = ladder.impl_agent(sec, raises, [rid])[0]
    if before is None:
        return None  # もう一番上を超えている
    raises.append({"role": "impl", "req": rid, "reason": reason, "at": at or time.time()})
    after = ladder.impl_agent(sec, raises, [rid])[0]
    raises[-1].update({"from": before, "to": after or "park"})
    return (f"{rid}: 実装役の段を上げた: {before}→{after}（{reason}）" if after else
            f"{rid}: 一番上の段（{before}）でも通らない。その要件を park に積む（overnight.py park <dir> --kind other --req {rid} ...）")


def raise_reason(streak_now, investigate, rework):
    """review の巡で、その要件を 1 段上げる合図。無ければ None（実装役の失敗は fail の記録の時点で上げる）。"""
    if streak_now == rework:
        return "作り直し"
    if streak_now == investigate:
        return "原因調査"
    return None


def cmd_review(a):
    d = Path(a.dir)
    s, reqs = building_state(d)
    high = [] if a.high.strip() == "none" else [r.strip() for r in a.high.split(",") if r.strip()]
    if a.high.strip() != "none" and not high:
        sys.exit("--high は none か、high を受けた要件の番号（R1,R2）")
    unknown = [r for r in high if r not in reqs]
    if unknown:
        sys.exit(f"{', '.join(unknown)} は spec.md の要件に無い。high は要件の番号に結び付ける")
    gate, tip = review_rules.review_gate(d, s)
    if gate:
        sys.exit(gate)
    reviews = s.setdefault("reviews", [])
    since = reviews[-1]["at"] if reviews else float(s.get("approved_at", 0))
    for rid in high:
        add_fail(s, rid, "review", "最後のレビューの high")
    reviews.append({"high": high, "at": time.time(), "sha": tip})
    streak, msgs = s.setdefault("streak", {}), []
    for rid in reqs:  # 巡ごとに数える: この巡に high か失敗があれば +1（無ければそのまま。戻すのは rework だけ）
        new = [f for f in (s.get("fails") or {}).get(rid, []) if float(f["at"]) > since]
        if new:
            streak[rid] = streak.get(rid, 0) + 1
            msgs.append(ladder_message(rid, streak[rid]))
            reason = raise_reason(streak[rid], LADDER_INVESTIGATE, LADDER_REWORK)
            line = reason and raise_impl(d, s, rid, reason, since, reviews[-1]["at"])  # この要件について 1 巡に 1 段、上げた段を渡した後ならもう 1 段（main は何も呼ばない）
            if line:
                msgs.append(line)
    msgs += review_rules.round_cap_errors(d, s)
    save_state(d, s)
    print("\n".join(msgs) if msgs else "review: high なし")
    return 0


def cmd_rework(a):
    d = Path(a.dir)
    s, reqs = building_state(d)
    if a.req not in reqs:
        sys.exit(f"{a.req} は spec.md の要件に無い")
    if (s.get("streak") or {}).get(a.req, 0) < LADDER_REWORK:
        sys.exit(f"{a.req} の失敗のあった巡は累計 {LADDER_REWORK} 巡に届いていない。作り直しの前に直すか原因を調べる")
    reworks = s.setdefault("reworks", {})
    if len(reworks.get(a.req, [])) >= MAX_REWORKS:
        sys.exit(f"{a.req} は作り直しを {MAX_REWORKS} 回した。autopilot.py block {d} --req {a.req} で人に戻す")
    root = repo_root(d).resolve()
    head = (d / "spec.md").read_text(encoding="utf-8").split("\n## ", 1)[0]
    used = {(root / m.group(1)).resolve() for m in ADR_LINE.finditer(head)} | {(root / p).resolve() for ps in reworks.values() for p in ps}
    adr = (root / a.adr).resolve()  # 別名（./・絶対パス・..）を同じ ADR として比べる
    if adr in used:
        sys.exit(f"{a.adr} は前に使った ADR。作り方の変更は新しい ADR に書く")
    if not adr.is_file() or root not in adr.parents:
        sys.exit(f"ADR {a.adr} が repo の中に無い")
    __import__("rootcause").refuse_if_unfit(adr, a.adr, d, reqs)
    reworks.setdefault(a.req, []).append(str(adr.relative_to(root)))
    s.setdefault("streak", {})[a.req] = 0
    save_state(d, s)
    print(f"rework: {a.req} の {len(reworks[a.req])} 回目の作り直し。spec の「## 作り方」の節と tasks.md を直して進む（「## 要件と作り方」の節は直さない）（tasks.md の `  - メモ: 前提:` の行は消さない）")
    return 0


def session_transcript():
    """このセッション（CLAUDE_CODE_SESSION_ID）の transcript の場所。UserPromptSubmit hook が人の発言ごとに記録する。無ければ None。"""
    f = prompt_file(os.environ.get("CLAUDE_CODE_SESSION_ID"))
    try:
        p = stages.loads(f.read_text(encoding="utf-8"), "人の発言の記録").get("transcript_path") if f else None
    except (OSError, ValueError, AttributeError):
        return None
    p = find_transcript(p, os.environ.get("CLAUDE_CODE_SESSION_ID"))  # EnterWorktree で移った後は、記録のパスが古い
    return p if isinstance(p, str) and p else None


def main(argv=None):
    p = argparse.ArgumentParser(prog="autopilot.py")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init").add_argument("slug")
    for name in ("done", "status"):
        sub.add_parser(name).add_argument("dir")
    gp = sub.add_parser("goal")  # 目的の spec の受け持ちの表と親の done（goal.py の cmd）
    gp.add_argument("dir")
    gp.add_argument("--satisfied", action="append")  # 人が別の PR で満たしたと決めた親の要件（何本でも）
    gp.add_argument("--by")
    lp = sub.add_parser("lint")
    lp.add_argument("dir")
    lp.add_argument("--queue", action="store_true")  # approve --queue と同じく、前に並ぶ spec の分を足して夜通しの前提を見る
    lp.add_argument("--goal", action="store_true")  # 目的の spec: approve --goal と同じ判定で ERROR を数える（大きさ L を止めない）
    cp = sub.add_parser("check")
    cp.add_argument("dir")
    cp.add_argument("--stage", choices=("all", "pr"), default="all")  # pr: PR を作る前（範囲の完了条件を見ない）
    ap = sub.add_parser("approve")
    ap.add_argument("dir")
    ap.add_argument("--by", required=True)
    ap.add_argument("--queue", action="store_true")  # 承認だけして着手は lineup.py next に回す
    ap.add_argument("--by-advisor", action="store_true")  # 夜の間の承認し直し: 人の発言の代わりに相談役 2 本の記録を受ける
    ap.add_argument("--goal", action="store_true")  # 目的の spec の承認: 大きさ L を止めず、目的として承認した記録だけを残す（phase は discovery のまま）
    bp = sub.add_parser("block")
    bp.add_argument("dir")
    for flag in ("--req", "--reason", "--evidence"):
        bp.add_argument(flag, required=True)
    bp.add_argument("--no-rollback")
    bp.add_argument("--outside", action="store_true")  # 原因が spec の外（差分の外のテストの赤など）。spec が承認のときと同じなら、resume で人の発言なしに戻れる
    wp = sub.add_parser("wait")
    wp.add_argument("dir")
    wp.add_argument("--reason", required=True)
    sub.add_parser("resume").add_argument("dir")
    sub.add_parser("adopt").add_argument("dir")
    fp = sub.add_parser("fail")
    fp.add_argument("dir")
    fp.add_argument("--req", required=True)
    fp.add_argument("--from", dest="source", required=True)
    fp.add_argument("--evidence", required=True)
    rp = sub.add_parser("review")
    rp.add_argument("dir")
    rp.add_argument("--high", required=True)
    kp = sub.add_parser("rework")
    kp.add_argument("dir")
    kp.add_argument("--req", required=True)
    kp.add_argument("--adr", required=True)
    zp = sub.add_parser("size")
    zp.add_argument("dir")
    zp.add_argument("--tip")
    sub.add_parser("active")
    sub.add_parser("anomalies").add_argument("paths", nargs="+")
    a = p.parse_args(argv)
    if a.cmd == "goal" and a.by and not a.satisfied:
        gp.error("--by は --satisfied と一緒に使う")
    if a.cmd == "goal" and a.satisfied:
        a.by or gp.error("--satisfied には --by \"<どこで満たしたか>\" が要る")
        if (at := goal.approved_at(Path(a.dir))) is not None:  # 親が読めない・目的でなければ門を当てず、goal.cmd が断る
            require_user_after(Path(a.dir), at, "目的の承認")
        a.gate_at = at  # goal.cmd はロックの中の goal.at がこれと同じときだけ通す（間に approve --goal が書いた at で門を飛ばさない）
    cmds = {"init": cmd_init, "lint": cmd_lint, "done": cmd_done, "status": cmd_status, "goal": goal.cmd, "check": cmd_check,  # main が呼ばれたときに名前で引く（テストの差し替えが効く）
            "approve": cmd_approve, "block": cmd_block, "wait": cmd_wait, "resume": cmd_resume, "adopt": cmd_adopt, "fail": cmd_fail,
            "review": cmd_review, "rework": cmd_rework, "size": cmd_size, "active": cmd_active, "anomalies": cmd_anomalies}
    return enter(cmds[a.cmd], a, detached_ok=a.cmd in ("status", "goal"))  # spec.md の無い spec は、spec.md 無しで動くと確かめた status・goal のほかを既定で断る

if __name__ == "__main__":
    sys.exit(main())
