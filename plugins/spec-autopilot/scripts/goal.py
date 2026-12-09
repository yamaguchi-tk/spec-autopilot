#!/usr/bin/env python3
"""目的の spec（大きさ L でよい）を、1 回承認して（相談役 2 段か人の返事）、夜の間に子の spec へ分けて回すための記録と判定。

  autopilot.py approve <dir> --by .. --goal [--by-advisor]   目的として承認した記録を state.json の `goal` に残す（phase は discovery のまま）
  autopilot.py approve <dir> --by .. --queue --by-advisor   子の spec を、親の記録と相談役 2 本の記録で承認する（child_errors）
  autopilot.py goal <親の dir>   親の要件ごとの子と phase を出し、全部の要件を受け持つ子が全部 done なら親を done にする（cmd）

- 目的の spec は実装役の dispatch にも自走（building）にも入らない。Stop hook は discovery を放す
- 想定するのは事故（main が人の承認の無い子を回すこと）。承認の記録の書き換えは守らない
"""
import fcntl
import json
import math
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import advisor_approval  # noqa: E402
from out import refuse, report  # noqa: E402
from session import release, session_file, type_name  # noqa: E402
import stages  # noqa: E402
from stages import COMMENT_BLOCK, REQ, repo_root, section, try_git  # noqa: E402
from state import load_state, save_state  # noqa: E402

PARENT = re.compile(r"^- 親 spec:[ \t]*(.*?)[ \t]*$", re.M)
PARENT_REQS = re.compile(r"^- 親の要件:[ \t]*(.*?)[ \t]*$", re.M)
REQ_ID = re.compile(r"R\d+")


def req_ids(text):
    """spec.md の本文の `## 要件` の要件の番号の、書かれた順のリスト（重ねない）。"""
    body = COMMENT_BLOCK.sub("", section(text, "要件") or "")
    return list(dict.fromkeys(m[0] for m in REQ.findall(body)))


def load_object(d):
    """load_state の結果が object（dict）でなければ ValueError にする（読めない state.json と同じ受け口に流す）。"""
    s = load_state(d)
    if not isinstance(s, dict):
        raise ValueError("state.json が object でない")
    return s


def record(d, by, scope, reqs=None):
    """目的として承認した記録（時刻・要約・自走の範囲の節のハッシュ・親の要件の番号 reqs）を足す。書く直前に state.json を読み直し、goal のキーだけを変える。
    reqs は spec.md が追われないブランチへ切り替えた後も、親の要件を読むため（state.json は git が追わない）。
    ロックの中で読み直した phase が discovery でなければ（goal --satisfied が親を done にした後など）書かずに False を返す。書いたら True。"""
    fd = os.open(d, os.O_RDONLY)  # goal.cmd と同じく spec のディレクトリに掛けたロックの中で読み・書きする（goal --satisfied の done を上書きで消さない）
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        s = load_state(d)
        if s.get("phase") != "discovery":
            return False
        s["goal"] = {"at": time.time(), "by": by, "scope_sha256": scope, **({"reqs": reqs} if reqs else {})}
        save_state(d, s)
        return True
    finally:
        os.close(fd)


def goal_at(g):
    """goal の記録の at（目的の承認の時刻）。数（bool・nan・inf を除く）でなければ None。"""
    at = g.get("at") if isinstance(g, dict) else None
    try:  # float にできない桁数の整数（OverflowError）も読めないとみなす
        return float(at) if isinstance(at, (int, float)) and not isinstance(at, bool) and math.isfinite(at) else None
    except OverflowError:
        return None


def approved_at(d):
    """親 d の目的の承認の時刻（state.json の goal の at）。読めない・目的でなければ None。goal --satisfied の人の発言の門が使う。
    goal が dict で at だけが読めないときも None を返すが、その親は goal.cmd が --satisfied を断る（0 時として門を当てると、承認の前の発言が通ってしまう）。"""
    try:
        return goal_at(load_state(d)["goal"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def refuse_mix(a):
    """--goal は --queue（子の承認）と一緒に使わせない。--by-advisor（相談役 2 段の承認）とは使える。approve と lint --goal が呼ぶ。"""
    if a.goal and a.queue:
        sys.exit("--goal は --queue と一緒に使えない（目的の承認は子の承認と別）")


def goals_file(session):
    """このセッションが目的として承認した親の絶対パスの記録（セッションの記録の隣）。session の形が受理集合の外なら None。"""
    f = session_file(session)
    return f.with_name(f"{session}.goals.json") if f else None


def recorded_goals(session):
    """記録した親のディレクトリ。記録が無ければ []、形が読めなければ OSError か ValueError（Stop hook が 1 回止める）。深い入れ子の RecursionError などは、元の型名を入れた ValueError に包む。"""
    f = goals_file(session)
    if f is None or not f.exists():
        return []
    try:
        paths = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise
    except Exception as e:
        raise ValueError(f"{f.name} が読めない（{type(e).__name__}）") from e
    if not isinstance(paths, list) or not all(isinstance(x, str) for x in paths):
        raise ValueError(f"{f.name} の形が読めない")
    return [Path(x) for x in paths]


def add_goal(d, session):
    """親 d を goals.json に足す。隣のロックファイルを排他で取り、その中で読み直して足し、一時ファイルに書いて置き換える。
    形が読めない記録は、別の名前に残して知らせ、残せる分（今の親）だけで続ける。セッションが分からなければ False。"""
    f = goals_file(session)
    if f is None:
        return False
    f.parent.mkdir(parents=True, exist_ok=True)
    with open(f.with_name(f.name + ".lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            paths = [str(x) for x in recorded_goals(session)]
        except (OSError, ValueError) as e:
            kept = f.with_name(f"{f.name}.broken-{time.time_ns()}")
            f.replace(kept)
            print(f"NOTE: {f.name} が読めなかった（{type_name(e)}）。中身は {kept.name} に残し、今の親だけで続ける")
            paths = []
        if str(d.resolve()) not in paths:
            paths.append(str(d.resolve()))
        tmp = f.with_name(f"{f.name}.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(paths, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp.replace(f)
    return True


def approve(d, by, scope, warnings, session=None):
    """approve --goal。人の発言の門と lint は呼び出し側が通した後に呼ぶ。壁打ち中（discovery）の spec だけ受ける。
    session（承認を実行したセッションの id）の goals.json に親を足す（Stop hook が残りの子を求める）。"""
    s = load_state(d)
    if s.get("phase") != "discovery":
        refuse(s, "--goal は壁打ち中（discovery）の spec だけ受ける")
    try:
        if not add_goal(d, session):
            warnings = [*warnings, "承認したセッションが分からないので、残りの子を Stop hook が求める記録は書けなかった"]
    except OSError as e:
        sys.exit(f"このセッションの目的の記録を書けない（{type(e).__name__}）ので承認しない")
    if not record(d, by, scope, req_ids((d / "spec.md").read_text(encoding="utf-8"))):  # ロックの外の確かめの後に phase が変わった
        refuse(load_state(d), "--goal は壁打ち中（discovery）の spec だけ受ける")
    return report([], warnings, "goal: 目的として承認した（phase は discovery のまま。子の spec は main が分けて --queue で承認する）")


def parse_reqs(text):
    """`R1、R2` の形の番号のリスト。形が違えば（空・末尾の読点・区切りが読点でない）None。"""
    ids = text.split("、")
    return ids if all(REQ_ID.fullmatch(x) for x in ids) else None


def valid_reqs(x):
    """state.json に残した要件の番号が、`R<n>` の空でないリストか。"""
    return isinstance(x, list) and bool(x) and all(isinstance(r, str) and REQ_ID.fullmatch(r) for r in x)


def parent_lines(d):
    """子の `## 制約` の (`- 親 spec:` の値のリスト, `- 親の要件:` の値のリスト)。コメントの中は読まない。"""
    text = COMMENT_BLOCK.sub("", section((d / "spec.md").read_text(encoding="utf-8"), "制約") or "")
    return PARENT.findall(text), PARENT_REQS.findall(text)


def parent_facts(parent):
    """親の (目的の承認の記録 or None, 親の要件の番号の `## 要件` の順のリスト or None)。読めなければ None（親が無い・壊れた）。
    親の spec.md が作業ツリーに無いときだけ、承認のときに goal の記録に残した reqs を使う。"""
    try:
        g = load_object(parent).get("goal")
        g = g if isinstance(g, dict) and isinstance(g.get("scope_sha256"), str) else None
    except (OSError, ValueError):
        g = None
    try:
        return g, req_ids((parent / "spec.md").read_text(encoding="utf-8"))
    except OSError:
        return g, (g or {}).get("reqs") if valid_reqs((g or {}).get("reqs")) else None


def child_link(x):
    """子 x の ([`- 親 spec:` の値のリスト], 親の要件の番号のリスト or None)。spec.md が読めればそれ（今のとおり）。
    作業ツリーに spec.md が無いときだけ、子の承認のときに state.json に残した parent を使う。それも無ければ None。"""
    if (x / "spec.md").is_file():
        names, lines = parent_lines(x)
        return names, parse_reqs(lines[0]) if len(lines) == 1 else None
    try:
        p = load_object(x).get("parent")
        if isinstance(p, dict) and isinstance(p.get("spec"), str) and valid_reqs(p.get("reqs")):
            return [p["spec"]], p["reqs"]
    except (OSError, ValueError):
        pass
    return None


def remember_parent(d, s):
    """子 d の spec.md の `- 親 spec:`（1 行）と `- 親の要件:`（`R1、R2` の形の 1 行）が読めれば state s の parent をその値で書き直し、読めなければ parent を消す。
    承認のたびに今の spec.md で書き直すので、断られたときや block の前の古い要件は残らない。書き込みは呼ぶ側の save に任せる。"""
    names, reqs_lines = parent_lines(d)
    name, reqs = parent_name(names), parse_reqs(reqs_lines[0]) if len(reqs_lines) == 1 else None
    if name and name != d.name and reqs:
        s["parent"] = {"spec": name, "reqs": reqs}
    else:
        s.pop("parent", None)


def last_sibling_queued_at(d, name):
    """同じ親（`- 親 spec: name`）のほかの子のうち、最後に --queue で承認した時刻。無ければ 0。
    先の子のための相談の記録で、相談していない後の子が通らないように、相談の記録を数え始める時刻に使う。"""
    times = [0.0]
    for x in d.parent.iterdir():
        if x.resolve() == d.resolve() or not (x / "state.json").is_file():
            continue
        try:
            at = load_object(x).get("queued_at")
            if (child_link(x) or ([], None))[0] == [name] and isinstance(at, (int, float)) and not isinstance(at, bool):
                times.append(float(at))
        except (OSError, ValueError):
            continue
    return max(times)


def child_errors(d, scope, session, origin):
    """子の承認の条件（親が目的として承認されている・自走の範囲の節が親と同じ・`- 親の要件:` が全部親にある・相談役の条件）
    を満たさないものの一覧と、数えなかった確かめられないの主張の (errors, excused)。errors が空なら通る。足りない条件は全部挙げる。
    origin は承認の起点（consent.origin。lint が通した中身なら lint が初めて見た時刻で、spec.md の最後の変更とは限らない）。"""
    errors, since_goal = [], 0.0
    names, reqs_lines = parent_lines(d)
    name = parent_name(names)
    if name is None:
        errors.append(f"`## 制約` に `- 親 spec: <親の spec のディレクトリ名>` が 1 行要る（{len(names)} 行。子の承認は目的の spec の子だけ）")
        name = None
    elif name == d.name:
        errors.append("`- 親 spec:` が自分自身を指している（子の親は別の目的の spec）")
        name = None
    reqs = parse_reqs(reqs_lines[0]) if len(reqs_lines) == 1 else None
    if reqs is None:
        errors.append("`## 制約` に `- 親の要件: R<n>、…` が 1 行要る（`R1、R2` の形。空・区切りの違い・複数行は受けない）")
    if name:
        g, ids = parent_facts(d.parent / name)
        if g is None:
            errors.append(f"親 spec {name} が目的として承認されていない（`approve --goal` の記録が無い）")
        elif g["scope_sha256"] != scope:
            errors.append("`## 自走の範囲` の節が親の承認のときと違う（子は親と同じ節だけを受ける）")
        if g is not None:
            since_goal = goal_at(g) or 0.0  # 親の目的の承認より後の、この子についての否を数える（読めなければ全部数える）
        if ids is None:
            errors.append(f"親 spec {name} の `## 要件` が読めない")
        elif reqs and (missing := [x for x in reqs if x not in ids]):
            errors.append(f"`- 親の要件:` に親 spec {name} の要件に無い番号がある: {'、'.join(missing)}")
    since = max(origin, last_sibling_queued_at(d, name) if name else 0.0)
    more, excused = advisor_approval.reply_errors(session, since, d)
    return errors + more + advisor_approval.no_errors(session, since_goal, d), excused


def cover(parent):
    """({親の要件: [(子のディレクトリ名, 子の phase)]}, 親の要件の番号の並び or None, 読めない子の [(ディレクトリ名, 例外の型)])。
    `- 親 spec:` が親で、`- 親の要件:` が読める子だけを数える。state.json はそのたびに読む。
    子の phase は作業ツリーの state.json だけで読む（子のブランチの記録は読まない）。
    spec.md が読めない子は親が分からないので、読めない子として挙げる。state.json が読めない子は、spec.md が親を指すときだけ挙げる。"""
    _, ids = parent_facts(parent)
    table, unreadable = {}, []
    for x in sorted(parent.parent.iterdir()):
        if x.resolve() == parent.resolve() or not (x / "state.json").is_file():
            continue
        try:
            names, reqs = child_link(x) or ([], None)
            if names != [parent.name] or reqs is None:
                continue
            phase = load_object(x).get("phase")
        except (OSError, ValueError) as e:  # UnicodeDecodeError・JSONDecodeError は ValueError
            unreadable.append((x.name, type_name(e)))
            continue
        for r in reqs:
            table.setdefault(r, []).append((x.name, phase))
    return table, ids, unreadable


def unreverted(child):
    """子 child の block の記録が、本番を戻していない（no_rollback を持つ）か。読めなければ False。"""
    try:
        b = load_object(child).get("blocked")
    except (OSError, ValueError):
        return False
    return isinstance(b, dict) and bool(b.get("no_rollback"))


def remaining(parent, session):
    """目的の spec（親）の、いま進める子と要件の ([discovery の子のディレクトリ名], [子の無い親の要件の番号])。
    R1 で断られた子（この子についての否が、親の目的の承認より後にある）は、残る子に数えない。親が discovery の目的の spec でなければ ([], [])。
    state.json が読めなければ OSError・ValueError、親の `## 要件` が読めなければ ValueError を投げる。"""
    s = load_object(parent)
    g = s.get("goal")
    if s.get("phase") != "discovery" or not isinstance(g, dict):
        return [], []
    at = goal_at(g) or 0.0  # 読めない at は child_errors と同じく 0 時から数える
    table, ids, _ = cover(parent)
    if not ids:
        raise ValueError(f"{parent.name} の `## 要件` が読めない")
    if any(unreverted(parent.parent / n) for kids in table.values() for n, p in kids if p == "blocked"):
        return [], []  # 本番を戻していない block は、人が決めるまで子を作らない
    open_children = sorted({n for kids in table.values() for n, p in kids if p == "discovery"})
    return ([n for n in open_children if not advisor_approval.no_errors(session, at, parent.parent / n)],
            [r for r in ids if r not in table])


SATISFIED_WAY = ("人が別の PR で満たしたと決めた要件があれば、人に示して返事を受けてから、"
                 "`--satisfied R<n> --by \"<どこで満たしたか>\"` を付けて打ち直す（親は done になり、その要件だけを受け持つ done でない子は取り下げる）")


def withdraw_children(d, table, ids, satisfied):
    """親 d の、受け持つ親の要件が全部 satisfied に挙がった done でない子を、このセッションの記録から外し、名前のリストを返す（spec・state.json は消さない）。"""
    covers = {}
    for r in ids:
        for n, p in table.get(r, []):
            covers.setdefault(n, [p, set()])[1].add(r)
    names = sorted(n for n, (p, rs) in covers.items() if p != "done" and rs <= set(satisfied))
    for n in names:
        release(d.parent / n)
    return names


def cmd(a):
    """goal <親> [--satisfied R<n>.. --by 文]。受け持ちの表を出し、親の要件が全部どれかの子に挙がり、挙げた子が全部 done なら親を done にする。
    --satisfied の要件は、人が別の PR で満たしたと決めたものとして子の判定から外し、親に satisfied_elsewhere を残し、その要件だけを受け持つ done でない子を取り下げる。
    判定と書き込みは spec のディレクトリに掛けたロックの中で、その時点の子と親の記録から求める（同時の呼び出しで done の行を 2 つ書かない）。"""
    d = Path(a.dir)
    if not d.is_dir():
        return report([f"{d} が無い（spec のディレクトリではない）"], [], "")
    try:
        fd = os.open(d, os.O_RDONLY)  # ロックは spec のディレクトリ自身に掛ける（隣にロックファイルを残さない）
    except OSError as e:
        return report([f"{d.name} を開けない（{type(e).__name__}）。読み取り権を確かめる"], [], "")
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        try:
            s = load_object(d)
        except (OSError, ValueError) as e:
            if isinstance(e, FileNotFoundError) and not os.path.lexists(d / "state.json"):
                raise  # state.json の無いディレクトリは、enter が state.missing_line の 1 行にする（Issue 306）
            return report([f"{d.name} の state.json が読めない（{type_name(e)}）"], [], "")
        g = s.get("goal")
        if not isinstance(g, dict):
            return report([f"{d.name} は目的として承認されていない（`approve --goal` の記録が無い）"], [], "")
        if s.get("phase") == "done":
            return report([], [], "goal: 親はすでに done")
        if getattr(a, "satisfied", None) and goal_at(g) is None:  # 人の発言の門は at を基準にする。読めない親には当てられないので断る
            return report([f"{d.name} の目的の承認の時刻（state.json の goal.at）が読めない。`approve --goal` を人の発言の後でやり直す"], [], "")
        if getattr(a, "satisfied", None) and goal_at(g) != getattr(a, "gate_at", None):  # 門の後に approve --goal が at を書き換えたか、門の時点で読めなかった
            return report([f"{d.name} の目的の承認の時刻（goal.at）が、人の発言を確かめたときに使った時刻と違う"
                           "（確かめた後に approve --goal が書き換えたか、確かめたときは読めなかった）。goal --satisfied を打ち直す"], [], "")
        table, ids, unreadable = cover(d)
        if not ids:
            return report([f"{d.name} の `## 要件` が読めない"], [], "")
        satisfied = list(dict.fromkeys(getattr(a, "satisfied", None) or []))
        if unknown := [r for r in satisfied if r not in ids]:
            return report([f"{'、'.join(unknown)} は {d.name} の `## 要件` に無い（--satisfied は親の要件の番号を渡す）"], [], "")
        by = stages.masked(d, a.by) if satisfied else ""
        errors = [f"{n} が読めない（{t}）" for n, t in unreadable]
        for r in ids:
            row = [f"{n}（{p}）" for n, p in table.get(r, [])] + ([f"別の PR で満たした（{by}）"] if r in satisfied else [])
            print(f"{r}: " + ("、".join(row) or "子なし"))
            if r not in table and r not in satisfied:
                errors.append(f"{r} を `- 親の要件:` に挙げた子が無い（子の無い要件）")
        errors += [f"{n} が done でない（phase={p}。{r} の子）" for r in ids if r not in satisfied for n, p in table.get(r, []) if p != "done"]
        if any(r not in satisfied and (r not in table or any(p != "done" for _, p in table[r])) for r in ids):
            errors.append(SATISFIED_WAY)
        errors = list(dict.fromkeys(errors))
        if not errors and s.get("phase") != "discovery":
            errors.append(f"目的の spec は discovery のときだけ done にする（phase={s.get('phase')}）")
        if errors:
            return report(errors, [], "")
        s.update(phase="done", done_at=time.time())
        if satisfied:
            s["satisfied_elsewhere"] = [{"req": r, "by": by, "at": s["done_at"]} for r in satisfied]
        save_state(d, s)
    finally:
        os.close(fd)
    release(d)
    withdrawn = withdraw_children(d, table, ids, satisfied)
    __import__("runlog").record(d, {**s, "approved_at": goal_at(g)}, "done", s["done_at"])  # 親に approved_at は無いので、目的の承認の時刻から数える
    try:
        (d / HANDOFF).unlink(missing_ok=True)  # 区切りのメモの後始末
    except OSError as e:
        print(f"NOTE: 区切りのメモ {d / HANDOFF} を消せなかった（{type(e).__name__}）。手で消す")
    if withdrawn:
        print(f"goal: 取り下げた子（このセッションの記録から外した。spec・state.json は残す）: {'、'.join(withdrawn)}")
    print(f"goal: {d.name} を done にした（要件 {len(ids)} 件のうち、{len(satisfied)} 件は別の PR で満たし、残りは子が全部 done で受け持った）" if satisfied
          else f"goal: {d.name} を done にした（要件 {len(ids)} 件を、子が全部 done で受け持った）")
    return 0


HANDOFF = "handoff.md"  # 目的の spec の子の区切りのメモ。親の spec のディレクトリに置き、git に載せない（docs/specs/.gitignore）


def parent_name(names):
    """`- 親 spec:` の値のリストから、1 段のディレクトリ名を返す。1 行でない・空・`/` を含む・`.`・`..` なら None。"""
    name = names[0] if len(names) == 1 else None
    return name if name and name == Path(name).name and name not in (".", "..") else None


def handoff_lines(d):
    """d が親ならその、子なら親の、区切りのメモがあれば status・lineup.py next に出す行。メモは git に載せないよう、その 1 本だけを
    .git/info/exclude に足す（前の版の init で作った repo の docs/specs/.gitignore には行が無い。clone のほかの spec には効かせない）。
    親が無い・spec が読めない・メモが無ければ []。"""
    try:
        name = None if (d / HANDOFF).is_file() else parent_name((child_link(d) or ([], None))[0])
        memo = d / HANDOFF if name is None else d.parent / name / HANDOFF
        if not memo.is_file():
            return []
    except (OSError, ValueError):
        return []
    return [f"引き継ぎのメモ: {memo}（読んでから続ける）", *exclude_memo(memo)]


def exclude_memo(memo):
    """memo の repo の root からのパスを、先頭を `/` で留めて .git/info/exclude に足す（git の外では何もしない）。足せなければ NOTE の 1 行。"""
    try:
        root = repo_root(memo.parent)
        out = try_git(root, ["rev-parse", "--git-path", "info/exclude"])
        if not out or out.returncode != 0:
            return []
        p = Path(out.stdout.strip())
        p = p if p.is_absolute() else root / p
        line = "/" + re.sub(r"([*?\[\\])", r"\\\1", memo.resolve().relative_to(root.resolve()).as_posix())
        old = p.read_text(encoding="utf-8").splitlines() if p.exists() else []
        lines = [x for x in old if x != "docs/specs/*/handoff.md"]  # 0.1.32 が書いた、clone のすべての spec に効く行を外す
        if line not in lines or lines != old:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("\n".join([*lines, *([line] if line not in lines else [])]) + "\n", encoding="utf-8")
        return []
    except (OSError, ValueError):
        return ["NOTE: .git/info/exclude に区切りのメモの行を足せなかった。メモを commit しないよう確かめる"]
