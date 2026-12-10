# 複雑度を下げる前（着手の commit c9a21f7）の autopilot.py の impact・lint・check・evidence_problem の写し。test_autopilot_equivalence.py が今の autopilot.py と戻り値・例外を突き合わせる。直さない
# ほかの名前（定数・ほかの関数）は今の autopilot.py から借りる。premises は変える前の写し（premises_before.py）に差し替える
import os
import time

from autopilot import *  # noqa: F401,F403
from autopilot import (  # noqa: F401（星の import は _ で始まる名前を運ばない）
    COMMENT_BLOCK, EVIDENCE_FORMS, EVIDENCE_FREE, EVIDENCE_PARAM, IMPACT_KINDS, LADDER_REWORK, MAX_EVIDENCE_FILE, MAX_EVIDENCE_SCAN,
    NAME_IN, QA_HEAD, QA_PLAN_ROW, QA_SEP, REGRESSION, SECTIONS, SIZES, TASK_NOTE, HEADING, VAGUE,
)
import premises_before as premises  # noqa: F401,E402

# 大きさを止める理由に使わなくなる前（L の ERROR を出していた版）の定数と size_errors。今の autopilot.py の size_errors には頼らない
SPLIT_L = "大きさ L の spec は 1 本のまま合意しない。呼び出しの関係でまとまるファイルの塊ごとに spec を分け、それぞれを S か M にする"
GOAL_WAY = ("。目的の spec にするなら、ほかの ERROR を 0 にし、/autopilot の A の 3 の L の項のとおり照合役を回して 1 本のまま示し、"
            "`approve <dir> --by \"<返事の要約>\" --goal` で承認する（子へ分けるのは承認の後）")


def size_errors(d, impact_text, stated, first_agreement, at_approve, goal_way=""):
    if stated is None:
        return ["既存の repo では「## 制約」に `- 大きさ: <S|M|L>` を書く"], []
    try:
        size, diffed, detail, errors = counted_size(d, impact_text)
    except RuntimeError as e:
        return [str(e)], []
    if errors:
        return errors, []
    if first_agreement and "L" in (stated, size):
        return [f"{SPLIT_L}（申告 {stated}・{detail}）{goal_way}"], []
    if stated == "S" and diffed == 0:
        if at_approve:
            return ["大きさ S を確かめる試作の差分が無い。承認の前に試作を作って数えるか、大きさを M 以上にする"], []
        return [], [f"大きさ S は試作の差分がまだ無いので確かめていない（試作を作ったら lint を回し直す）。{detail}"]
    if SIZES.index(stated) >= SIZES.index(size):
        return [], [detail]
    return [f"大きさ {stated} は{detail}より小さい。「## 制約」を `- 大きさ: {size}` に直し、予算と実装の分け方も合わせる"], []


def impact(root, start, text, commit=True, *, origin_word="init の時点"):
    """影響範囲の行を許可リストで読み、init の時点（start）の commit と突き合わせる。(書いたもの, ERROR の一覧) を返す。
    commit が偽なら突き合わせを外し、行の形と必須の行だけを見る（依る spec の承認。着手のときに当て直す）。"""
    def found(*args):
        return at_start(root, start, *args) if commit else None
    rows, bad = classify(text, IMPACT_KINDS)
    errors = [f"影響範囲の行の形が読めない（`- 変える: <path>:<行>（<名前>、…）` か `（全体）`、`- 新規: <path>`、"
              f"`- 呼び出し元: <path>:<行>` か `なし`、`- 別の実装: <path>:<行>`、`- 同じ入力: <名前>、…` か `なし`、`- 手本:`、`- 回帰テスト:`、`  - メモ:` の形で 1 行に 1 つ）: {line}"
              for line in bad]
    decl = {"paths": set(), "callers": set(), "names": set(), "others": set(), "inputs": set()}
    none_said = False
    for role, m in rows:
        if role in ("自由", "メモ", "呼び出し元なし"):
            continue
        if role == "同じ入力":
            if m.group("inputs") == "なし":
                none_said = True
                continue
            for name in m.group("inputs").replace("`", "").split("、"):
                if found("grep", "-q", "-w", "-F", "-e", name, start) is not False:
                    decl["inputs"].add(name)
                else:
                    errors.append(f"`- 同じ入力:` の名前 {name} が、照合の起点の commit {start[:12]}（{origin_word}）のどこにも無い（新しく作る入力なら `なし` と書く）")
            continue
        path = os.path.normpath(m.group("path"))
        exists = found("cat-file", "-e", f"{start}:{path}")
        if role == "新規":
            if exists:
                errors.append(f"`- 新規:` の {path} は 照合の起点の commit {start[:12]}（{origin_word}）にもうある（`- 変える:` に書く）")
            decl["paths"].add(path)
            continue
        if exists is False:
            errors.append(f"`- {role}:` の {path} が 照合の起点の commit {start[:12]}（{origin_word}）に無い（新しく作るなら `- 新規:` に書く）")
            if role == "変える":
                decl["paths"].add(path)  # #208: 書いた行は、起点に path が無くても書き漏れに数えない
            continue
        if role == "変える":
            decl["paths"].add(path)
            if m.group("names") != "全体":
                for name in {n.split(".")[-1].split("#")[-1] for n in NAME_IN.findall(m.group("names"))}:
                    if found("grep", "-q", "-w", "-F", "-e", name, start, "--", path) is not False:
                        decl["names"].add(name)
                    else:
                        errors.append(f"`- 変える:` の名前 {name} が、照合の起点の commit {start[:12]}（{origin_word}）の {path} の中に無い")
        elif role == "呼び出し元":
            decl["callers"].add(path)
        else:
            decl["others"].add(path)
    if not decl["paths"]:
        errors.append("既存の repo では「## 影響範囲」に `- 変える:` か `- 新規:` の行を書く")
    if not none_said and not any(role == "同じ入力" for role, _ in rows):
        errors.append("既存の repo では「## 影響範囲」に `- 同じ入力: <名前>、…`（変えるコードが読む設定キー・環境変数・テーブル名など。無ければ `なし`）の行を書く")
    if none_said and any(role == "同じ入力" and m.group("inputs") != "なし" for role, m in rows):
        errors.append("`- 同じ入力:` に `なし` と名前を両方書いている（どちらかにする）")
    roles = {role for role, _ in rows}
    if not roles & {"呼び出し元", "呼び出し元なし"}:  # 変えたファイルの名前では grep しないので、書き漏れを行の有無で止める
        errors.append("既存の repo では「## 影響範囲」に `- 呼び出し元: <path>:<行>`（変えるファイル・関数を使うほかのファイル。無ければ `- 呼び出し元: なし`）の行を書く")
    if {"呼び出し元", "呼び出し元なし"} <= roles:
        errors.append("`- 呼び出し元:` に `なし` とパスを両方書いている（どちらかにする）")
    return decl, errors



def lint(d, at_approve=False, preflight=False, base=None, ahead=0, goal=False):
    """(errors, warnings) を返す。goal なら大きさ L を理由に止めない（目的の spec の承認）。base が偽なら init の時点との突き合わせを外し、書式だけを見る（依る spec の着手で回す）。
    base が None なら、着手の前の依る spec（「## 制約」に `- 依る spec:`）だけ外す。ahead は前に並ぶ spec の分。"""
    text = (d / "spec.md").read_text(encoding="utf-8")
    if base is None:
        base = not (load_state(d).get("phase") in ("discovery", "queued") and after_name(d))
    errors, warnings = [], []
    for name in SECTIONS:
        if section(text, name) is None:
            errors.append(f"spec.md に「## {name}」の節が無い")
    pairs, bad = requirement_lines(text)
    for line in bad:
        errors.append(f"要件の行の形が読めない（`- R1: ...` の形で書く）: {line}")
    ids = [rid for rid, _ in pairs]
    for rid in sorted({r for r in ids if ids.count(r) > 1}):
        errors.append(f"{rid} が要件に 2 回以上ある")
    reqs = dict(pairs)
    if not reqs:
        errors.append("要件が無い（「## 要件」に `- R1: ...` の形で書く）")
    planned = set(QA_PLAN_ROW.findall(section(text, "QA の方向性") or ""))
    for rid in reqs:
        if rid not in planned:
            errors.append(f"{rid} の確かめ方が「## QA の方向性」の表に無い")
    import stages
    if stages.budgets(text)[0] is None:
        errors.append("予算が無い（「## 制約」に `- 予算: <分> 分` の形で書く）")
    premise_text = COMMENT_BLOCK.sub("", section(text, "前提") or "")
    if not premise_text.strip():
        errors.append("「## 前提」を書く（目的に届くか・運用・普通のやり方・過去・既存の振る舞いについての前提）")
    else:
        premise_errors, premise_notes = premises.check(repo_root(d), load_state(d).get("start"), premise_text, commit=base)
        errors += premise_errors
        warnings += premise_notes
    constraints = COMMENT_BLOCK.sub("", section(text, "制約") or "")
    stated, size_err = stated_size(constraints)
    errors += ([size_err] if size_err else []) + __import__("playbooks").lint(constraints)
    first_agreement = load_state(d).get("phase") in ("discovery", "queued") and not goal  # L を止めるのは初回の合意だけ。目的の spec（--goal）は止めない
    goal_way = GOAL_WAY if (stated == "L" and load_state(d).get("phase") == "discovery" and not after_name(d)
                            and not __import__("goal").parent_lines(d)[0]) else ""  # 申告が L より小さいと --goal の lint が申告の小ささで止める
    if not is_new_repo(load_state(d)):
        body = {name: COMMENT_BLOCK.sub("", section(text, name) or "") for name in EXISTING_SECTIONS}
        for name in EXISTING_SECTIONS:
            if not body[name].strip():
                errors.append(f"既存の repo では「## {name}」を書く")
        if not REGRESSION.search(body["影響範囲"]):
            errors.append("既存の repo では「## 影響範囲」に `- 回帰テスト: <関係するテストを回すコマンド>` を書く")
        if not size_err and base:
            more_err, size_warn = size_errors(d, body["影響範囲"], stated, first_agreement, at_approve, goal_way)
            errors += more_err
            warnings += size_warn
        elif not size_err:  # 依る spec の承認: 数えるのは着手のとき。行の形と申告だけを見る
            errors += impact(repo_root(d), None, body["影響範囲"], commit=False)[1]
            errors += ["既存の repo では「## 制約」に `- 大きさ: <S|M|L>` を書く"] if stated is None else []
            errors += [SPLIT_L + goal_way] if first_agreement and stated == "L" else []
    elif first_agreement and stated == "L":
        errors.append(SPLIT_L + goal_way)
    for word in sorted(set(own_adr_words(text))):
        errors.append(f"本文が自分の ADR を「{word}」で指している。ADR の番号は並行の branch と取り合って改番されるので、"
                      "本文では「この spec の ADR」と書く（作り方の節では書いてよい）")
    import deploy  # 範囲と段の規則は PR の後のループと一緒に置く（このファイルの行の予算のため）
    errors += stages.lint(text, reqs) + __import__("ladder").lint(section(text, "モデル"))
    table_err, table_note = stages.method_table(text, reqs)  # 要件と作り方の表（本体は stages.py）
    errors += table_err
    warnings += table_note
    more_err, more_warn = deploy.scope_lint(text, repo_root(d))
    pre_err, pre_warn = __import__("preflight").check(text, time.time() + ahead * 60, goal=goal) if at_approve or preflight else ([], [])  # 夜通しの前提は人がいる lint と承認のとき
    errors += more_err + pre_err + (__import__("rootcause").consent(d, text, warnings) if first_agreement else [])  # 合意の ADR の段の行（初回の合意だけ）
    warnings += more_warn + pre_warn
    for rid, body in reqs.items():
        for word in VAGUE:
            if word in body:
                warnings.append(f"{rid} に曖昧な語「{word}」がある。確かめられる形に直すとよい")
    return errors, warnings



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
                      "どの要件も進められないときだけ block する（直してよいのは「## 作り方」の節と、先頭の `- ADR:` 行の番号〔改番〕と、「## 制約」の `- 大きさ:` の行だけ。「## 要件と作り方」の節は直さない）")
    adr = adr_error(d)
    if adr:
        errors.append(f"{adr}（ADR を改番したなら、先頭の `- ADR:` 行をファイルの名前に合わせる）")
    reqs = requirements((d / "spec.md").read_text(encoding="utf-8"))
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
    root = repo_root(d)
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
    import deploy
    errors += ladder_errors(s) + review_rules.review_errors(d, s)
    errors += deploy.stage_errors(d, s, {r: rows[r] for r in reqs if r in rows}, stage)
    return errors + (deploy.scope_errors(d, s) if stage != "pr" else []) + light_errors(d, s), notes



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

