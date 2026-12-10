#!/usr/bin/env python3
"""まとめて承認した spec を、夜の間に 1 本ずつ着手する（PR 7）。

  autopilot.py approve <dir> --by .. --queue   承認だけする（phase=queued。予算の時計は着手で始まる）
  lineup.py next                               次の spec に着手する（人の発言は要らない）
  lineup.py hold <dir> --pr <n>                必須レビューの承認待ちの spec を脇に置き（wait、kind=review）、次へ進む

- 順はこのセッションの記録の並び（承認した順）。依る spec は spec.md の「## 制約」の `- 依る spec: <ディレクトリ名>` に書く
- 着手は、承認のときのハッシュが同じで、着手の時点の lint が通るときだけ。通らなければ blocked にする（queued のまま残さない）
- state.json の `after` は依る spec のディレクトリ名だけ（手元のパスを残さない。利用する repo では、追ったままの state.json が commit されうる）。このセッションの記録から名前で引く。
  done・block で記録から外れた依る spec は、承認のときに repo の外（SPEC_AUTOPILOT_HOME の lineup-after.json）に書いた「後の spec → 依る spec」の対から引く
- 1 本に決まらないとき・依る spec が block のときは、後の spec を block にせず queued のまま待たせる（理由を state.json の waiting_on に 1 回だけ書き、runs.jsonl には書かない）。
  依る spec が着手できる状態に戻れば、次の next が着手する。対のファイルか、記録から外れた依る spec の state.json が読めないとき・対の先の state.json が無い（ディレクトリが消えたなど）ときは、戻らない待ちなので blocked にする
- 今のブランチに spec.md が無い spec（同じ worktree でブランチを替え、追っていない state.json だけが残った）も queued のまま待たせる。知らせず、Stop hook も着手できる spec に数えない。記録に残る spec の state.json が無いときは、名前と理由を 1 行出して飛ばし、それに依る spec は queued のまま待たせる（自走中だった spec でも飛ばす）。state.json があるのに読めない spec があれば、何にも着手せずに ERROR で止まる
- 依る spec が終わっていれば、その先端（マージしたならマージの commit、レビュー待ちならその PR の head）の上に載せ替えて着手する
- レビュー待ちは、GitHub の承認が付き、head が記録と同じなら building に戻す（人の発言の代わりに GitHub の承認を根拠にする）
"""
import argparse
import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import autopilot as ap  # noqa: E402
import goal  # noqa: E402
import out  # noqa: E402
import premises  # noqa: E402
import stages  # noqa: E402
import state  # noqa: E402
from after import NEXT, after_name, pairs  # noqa: E402, F401（autopilot.py から使えるよう下の層に出した。light.py・テストが lineup.<名前> で読む）
from building import begin, sha  # noqa: E402, F401
from session import recorded_specs, release, unreadable_line  # noqa: E402（引数・局所変数の session と重なるので名前で import する）
from stages import masked  # noqa: E402, F401（autopilot.py・overnight.py からも使えるよう下の層に出した。テストが lineup.masked で読む）

WAITING = ("queued", "building", "wait")  # 依る spec がこの phase なら、まだ着手しない


def block(d, s, reason):
    import overnight

    reason = masked(d, reason)

    if s.get("queued_from", "discovery") != "discovery" and (s.get("approved_at") is not None or s.get("blocked")):
        # 前の巡（最上位の approved_at・blocked・paused_sec）を history に移し、最上位は空ける。次の begin が同じ巡を移し直さない
        s["history"] = list(s.get("history") or []) + [{k: s.get(k) for k in ("approved_at", "blocked", "done_at", "applied_at", "paused_sec", "merges")}]
        s.update(approved_at=None, paused_sec=0, done_at=None, applied_at=None)
    s.update(phase="blocked", blocked={"req": "着手", "reason": reason, "evidence": NEXT, "at": time.time()})
    state.save_state(d, s)
    release(d)
    __import__("runlog").record(d, s, "block", s["blocked"]["at"], top_end=None)
    print(f"blocked: {d.name}（{reason}）")
    overnight.notify(d)


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, timeout=120)


def base_of(dep, ds):
    """依る spec の先端。マージしたならマージの commit、まだなら依る spec の HEAD。"""
    if review_wait(ds):  # レビュー待ちの依る spec は、その PR の head の上に載せる
        return ds["wait"].get("head")
    merges = ds.get("merges") or []
    if merges and merges[-1].get("sha"):
        return merges[-1]["sha"]
    out = git(stages.repo_root(dep), "rev-parse", "HEAD")
    return out.stdout.strip() if out.returncode == 0 else None


SPECS_DIR = "docs/specs/"


def commit_spec_changes(root):
    """載せ替えの前に、追跡済みのファイルの変更が全部 docs/specs の下なら、それだけを 1 つの commit にする（未追跡のファイルは入れない）。
    外にも変更があるときは何もしない（rebase が今のとおり失敗する）。commit できなければ誤りの文、それ以外は None。--no-verify は使わない。
    submodule の中の作業ツリーの汚れは数えない（rebase は落ちない）。submodule の指す commit の変更は数える（=dirty は gitlink の変更を出す）。
    範囲: commit できないときの誤りの文に失敗した git のサブコマンドと終了コードを足し、git の stderr を標準エラーに出す（Issue 249 の診断）
    想定する脅威: 事故（index.lock の取り合い・hook・identity の無い環境）だけ
    やらないこと: 通す・止めるの判定、git の stderr を state に残すこと（手元のパスを含みうる）"""
    out = git(root, "diff", *stages.GATE_DIFF, "--ignore-submodules=dirty", "--name-only", "-z", "HEAD")
    paths = [x for x in out.stdout.split("\0") if x] if out.returncode == 0 else []
    if not paths or not all(x.startswith(SPECS_DIR) for x in paths):
        return None
    for args in (("add", "-u", "--", SPECS_DIR), ("commit", "-q", "-m", "spec: 載せ替えの前に docs/specs の変更を commit する")):
        out = git(root, *args)
        if out.returncode != 0:
            git(root, "reset", "-q")  # 積んだ index を戻す（作業ツリーの変更は残す）
            print((out.stderr or out.stdout).strip()[:200], file=sys.stderr)  # 失敗の理由の診断（Issue 249）。手元のパスを含みうるので、state には残さない
            return f"載せ替えの前に docs/specs の変更を commit できない（git {args[0]} の終了コード {out.returncode}）"
    return None


def put_on(d, base):
    """spec の repo の HEAD を base の上に載せる。誤りの文か None。"""
    root = stages.repo_root(d)
    has_base = lambda: git(root, "cat-file", "-e", f"{base}^{{commit}}").returncode == 0  # noqa: E731
    if not has_base():
        try:  # 設定の prune も効かせない（ほかのブランチの refs/remotes を消さないため）
            code = git(root, "fetch", "--quiet", "--no-prune").returncode
            why = f"git fetch の終了コード {code}" if code else "fetch は通ったが remote に無い"
        except subprocess.TimeoutExpired:
            why = "timeout"
        if not has_base():  # ref の書き換えだけが失敗しても base は届きうるので、終了コードでなく base の有無で決める
            return f"依る spec の先端 {base[:8]} を fetch できない（{why}）"  # stderr は手元のパスを含みうるので、state（利用する repo では commit されうる）に残さない
    if git(root, "merge-base", "--is-ancestor", base, "HEAD").returncode == 0:
        return None
    err = commit_spec_changes(root)
    if err:
        return err
    out = git(root, "rebase", base)
    if out.returncode != 0:
        git(root, "rebase", "--abort")
        print((out.stderr or out.stdout).strip()[:200], file=sys.stderr)  # 手元のパスを含みうるので、state には残さない
        return f"依る spec の先端 {base[:8]} の上に載せ替えられない（git rebase の終了コード {out.returncode}）"
    return None


def fetch_origin(d):
    """着手の lint が数える大きさの統合先（refs/remotes/origin/HEAD）を最新にする。失敗しても着手は止めず、1 行だけ出す。"""
    try:  # 設定の prune も効かせない（put_on と同じ。ほかのブランチの refs/remotes を消さないため）
        code = git(stages.repo_root(d), "fetch", "--quiet", "--no-prune", "origin").returncode
        why = f"終了コード {code}" if code else None
    except subprocess.TimeoutExpired:
        why = "timeout"
    if why:  # stderr は手元のパスを含みうるので出さない
        print(f"origin の fetch に失敗した（{why}）。手元の ref のまま着手の lint を続ける")


def released(d, name):
    """記録から外れた依る spec を、承認のときに書いた対から引く（対の先の名前が name と同じときだけ）。[(ディレクトリ, state)] か []。
    対が無い・対の先のディレクトリが消えた（state.json が無い）ときは []。対のファイルか対の先の state.json が壊れているときは、
    「対が無い」と区別できるよう ValueError（理由の文つき）を上げる。"""
    dep = pairs().get(str(d.resolve()))
    if not dep or Path(dep).name != name:
        return []
    dep = Path(dep)
    try:
        ds = state.load_state(dep)
    except state.MISSING:
        return []
    except Exception as e:  # read_specs と同じく、読めない形を並べない
        raise ValueError(f"依る spec {name} の state.json が読めない（{state.why(e)}）") from e
    return [(dep, ds)]


def dependency(d, s, rows):
    """(d が依る spec のディレクトリ, その state)。依る spec が無ければ (None, None)。rows は記録した spec と state の組。
    `after` の名前（前の版の絶対パスなら最後の要素）で、まず記録から、無ければ対から引き、1 本に決まらなければ (Path(名前), None) を返す。
    対のファイルか対の先の state.json が壊れているときは、released の ValueError をそのまま上げる（呼び出し元が読めない理由として扱う）。"""
    if not s.get("after"):
        return None, None
    name = Path(s["after"]).name
    found = [(x, xs) for x, xs in rows if x.name == name] or released(d, name)
    return found[0] if len(found) == 1 else (Path(name), None)


def start(d, s, dep, ds):
    """queued の spec に着手する（dep・ds は dependency の答え。引けないときは呼ばない）。着手できたら True。着手できないなら blocked にして False。"""
    s.pop("waiting_on", None)
    if sha(d) != s.get("spec_sha256"):
        block(d, s, "承認の後に spec.md か ADR の先頭が変わった。示し直して承認を受ける")
        return False
    if dep is not None:
        base = base_of(dep, ds)
        err = put_on(d, base) if base else f"依る spec {dep.name} の先端が読めない"
        if err:
            block(d, s, err)
            return False
        s["start"] = base
        state.save_state(d, s)
    errors, notes = ap.lint(d, at_approve=True, base=True)
    tip = premises.origin(s.get("start"), premises.ORIGIN_TIP) if dep is not None else None  # 依る spec の先端との照合でだけ出る ERROR は止めず NOTE にする
    on_tip = [e for e in errors if tip and tip in e]
    errors = [e for e in errors if e not in on_tip]
    if errors:
        block(d, s, "着手の時点で lint が通らない: " + " / ".join(errors))
        return False
    budget = begin(d, s, s.get("approved_by"), s.get("queued_from", "discovery"))
    state.save_state(d, s)
    split = [f"NOTE: {n}" for n in notes if n.startswith((ap.SPLIT_PR, "大きさ "))]  # 数えた大きさ L（PR の分け方は C の 5 で決める）と、申告が数えた大きさより小さいときの NOTE
    tips = [f"NOTE: 着手の時点の照合: {e}（依る spec の先端と合わない。tasks.md のタスクのメモに写す）" for e in on_tip]
    print("\n".join([f"started: {d}。予算 {budget} 分。/autopilot の C の手順で進める", *split, *tips, *goal.handoff_lines(d)]))
    return True


def shown(d):
    """出力に出す spec の名前（記録のパスに surrogate があっても print で落ちないよう符号化する）。"""
    return d.name.encode("utf-8", "backslashreplace").decode("utf-8")


def specs(session, tell=False):
    """(記録した spec と state の組, 飛ばした spec の名前の集合, 読めない spec の 1 行の list)。
    state.json の無い spec（ブランチを替えた・worktree を消した）は飛ばし、tell なら 1 行出す（Issue #375。自走中にも数えない）。
    state.json があるのに読めない spec（壊れた・object でない）は自走中かもしれないので飛ばさず、呼び出し元が止まる。"""
    try:
        dirs = recorded_specs(session)
    except (OSError, ValueError) as e:  # 記録が読めない（深い入れ子・並びでない）。読めない spec と同じく止まる
        return [], set(), [unreadable_line(session, e)]
    rows, missing, bad = state.read_specs(dirs)
    if tell:
        for d in missing:
            print(f"skipped: {shown(d)}（state.json が無い。ブランチか worktree を戻すまで行列から飛ばす）")
    broken = [f"ERROR: {shown(d)} の state.json が読めない（{state.why(e)}）。自走中かもしれないので着手しない。直してから next を打ち直す" for d, e in bad]
    return rows, {d.name for d in missing}, broken


def has_spec(d):
    """今のブランチに spec.md があるか（os.path.isfile は state.detached_error と同じ読み方）。"""
    return os.path.isfile(d / "spec.md")


def startable(d, s, rows):
    """queued の spec に今着手してよいか（依る spec が終わったか、依る spec が無い）。依る spec が引けないとき・block のとき・spec.md が無いときは数えない（待つ）。"""
    if s.get("phase") != "queued" or not has_spec(d):
        return False
    dep, ds = dependency(d, s, rows)
    return dep is None or (ds is not None and ds.get("phase") != "blocked" and (ds.get("phase") not in WAITING or review_wait(ds)))


def review_wait(s):
    return s.get("phase") == "wait" and (s.get("wait") or {}).get("kind") == "review"


def demand(rows, over_budget):
    """Stop hook の要求の文か None。rows は (dir, state)。over_budget は予算の 2 倍を過ぎた building の dir の集合。"""
    if not any(startable(d, s, rows) or review_wait(s) for d, s in rows):
        return None
    building = [d for d, s in rows if s.get("phase") == "building"]
    if any(d not in over_budget for d in building):
        return None
    if building:
        return (f"{'・'.join(d.name for d in building)} は予算の 2 倍を過ぎた。満たせない要件を autopilot.py block で記録してから、"
                f"{NEXT} で次の spec に着手する（まとめて承認した spec が残っている）")
    return f"まとめて承認した spec が残っている。{NEXT} で次の spec に着手する（人に聞かずに続ける）"


def reread(d):
    """レビュー待ちを再開する直前に読み直した (state, ERROR の 1 行)。消えた・レビュー待ちでなくなったときは (None, None)（再開しない）。読めないときは (None, ERROR)。"""
    rows, _, bad = state.read_specs([d])
    if bad:
        return None, f"ERROR: {shown(d)} の state.json が読めない（{state.why(bad[0][1])}）。自走中かもしれないので再開しない。直してから next を打ち直す"
    return (rows[0][1] if rows and review_wait(rows[0][1]) else None), None


def resume(d, s, why):
    w = s["wait"]
    s.setdefault("history", []).append({"phase": "wait", **w})
    s.update(phase="building", wait=None, paused_sec=s.get("paused_sec", 0) + time.time() - float(w["at"]))
    state.save_state(d, s)
    print(f"resumed: {d}。{why}")


def approved(w):
    import overnight

    try:
        v = overnight.gh_json("pr", "view", str(w["pr"]), "--json", "reviewDecision,headRefOid")
    except Exception:
        return False  # 読めないときは未承認とみなして次へ進む
    return v.get("reviewDecision") == "APPROVED" and v.get("headRefOid") == w.get("head")


def wait_for(d, s, reason, tell=True):
    """queued のまま待つ。理由を state.json の waiting_on に書く（前と同じ理由なら書き直さず、知らせもしない。runs.jsonl には書かない）。
    tell=False は知らせない（知らせの先は spec.md を読むので、spec.md の無い spec では呼べない）。"""
    import overnight

    reason = masked(d, reason)
    if (s.get("waiting_on") or {}).get("reason") != reason:
        s["waiting_on"] = {"reason": reason, "at": time.time()}
        state.save_state(d, s)
        print(f"waiting: {d.name}（{reason}）")
        if tell:
            overnight.notify(d)
        return
    print(f"waiting: {d.name}（{reason}）")


def clear_wait(d, s):
    if s.pop("waiting_on", None) is not None:
        state.save_state(d, s)


def dependency_gone(d, name, rows):
    """対の先のディレクトリが消えた（記録に同じ名前が無く、対が name を指し、そこに state.json が無い）か。戻らない待ち。"""
    dep = pairs().get(str(d.resolve()))
    return bool(dep) and Path(dep).name == name and not any(x.name == name for x, _ in rows) and not (Path(dep) / "state.json").exists()


def cmd_next(a):
    session = os.environ.get("CLAUDE_CODE_SESSION_ID")
    rows, skipped, broken = specs(session, tell=True)
    if broken:
        print("\n".join(broken))
        return 1
    building = [d for d, s in rows if s.get("phase") == "building"]
    if building:
        print(f"ERROR: {building[0]} が自走中。先にそれを進める（予算の 2 倍を過ぎたなら autopilot.py block で記録する）")
        return 1
    for d, s in rows:
        if review_wait(s) and approved(s["wait"]):
            s, err = reread(d)  # 承認の問い合わせの間に、state.json が消えた・書き換わった
            if err:
                print(err)
                return 1
            if s:
                resume(d, s, "レビューの承認が付いた。マージから続ける（references/after-pr.md）")
                return 0
    fetched = set()  # 1 回の next で repo ごとに 1 回だけ fetch する
    for d, _ in rows:
        cur, now_skipped, broken = specs(session)  # 前の spec の block で、依る spec の phase が変わっている
        for name in sorted(now_skipped - skipped):  # 1 回目の読みの後に消えた
            print(f"skipped: {shown(Path(name))}（state.json が無い。ブランチか worktree を戻すまで行列から飛ばす）")
        skipped |= now_skipped
        if broken:  # 1 回目の後に、ほかの手で壊れた
            print("\n".join(broken))
            return 1
        s = next((x for y, x in cur if y == d), None)
        if s is None or s.get("phase") != "queued":  # 1 回目の後に state.json が消えた spec も飛ばす
            continue
        if not has_spec(d):  # 追っていない state.json だけが残る（同じ worktree でブランチを替えた）。戻ればまた着手できる
            wait_for(d, s, "今のブランチに spec.md が無い。spec のあるブランチに切り替えてから next を打ち直す", tell=False)
            continue
        if s.get("after") and (name := Path(s["after"]).name) in skipped:  # 記録に残る依る spec の state.json が無い。戻れば着手できるので block にしない
            wait_for(d, s, f"依る spec {name} の state.json が無い。ブランチか worktree を戻してから next を打ち直す")
            continue
        try:
            dep, ds = dependency(d, s, cur)
            gone = dep is not None and ds is None and dependency_gone(d, dep.name, cur)  # pairs() が壊れていれば、ここでも ValueError
        except ValueError as e:  # 対のファイルか依る spec の state.json が読めない。「1 本に決められない」と区別して理由に出す
            block(d, s, str(e))
            continue
        if dep is not None and ds is None:
            if gone:
                block(d, s, f"依る spec {dep.name} の state.json が無い（記録から外れた後に消えた）")
            else:
                wait_for(d, s, f"依る spec {dep.name} を名前で 1 本に決められない（このセッションの記録に無いか、2 本以上ある）")
            continue
        if dep is not None and ds.get("phase") == "blocked":
            wait_for(d, s, f"依る spec {dep.name} が block")
            continue
        if not startable(d, s, cur):
            clear_wait(d, s)
            continue
        root = stages.repo_root(d)
        if root not in fetched:
            fetched.add(root)
            fetch_origin(d)
        if start(d, s, dep, ds):
            return 0
    for d, s in rows:
        if review_wait(s):
            s, err = reread(d)  # 1 回目の読みの後に、state.json が消えた・書き換わった
            if err:
                print(err)
                return 1
            if s:
                resume(d, s, f"着手できる spec が残っていない。overnight.py await {d} --kind review --pr {s['wait']['pr']} で承認を待つ")
                return 0
    print("着手できる spec は無い")
    return 0


def cmd_hold(a):
    import deploy
    import overnight

    d = Path(a.dir)
    s = state.load_state(d)
    if s.get("phase") != "building":
        out.refuse(s, "hold は自走中（building）だけ受ける")
    gate = deploy.production_errors(d, s, done=False)
    if gate:
        sys.exit(f"本番が良くないまま脇に置かない: {gate[0]}")
    v = overnight.gh_json("pr", "view", str(a.pr), "--json", "reviewDecision,headRefOid")
    s.update(phase="wait", wait={"reason": f"PR {a.pr} のレビューの承認待ち", "kind": "review", "pr": a.pr,
                                 "head": v.get("headRefOid"), "at": time.time()})
    state.save_state(d, s)
    print(f"hold: PR {a.pr} のレビューの承認を待つ間、{NEXT} で次の spec に着手する")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="lineup.py")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("next")
    h = sub.add_parser("hold")
    h.add_argument("dir")
    h.add_argument("--pr", type=int, required=True)
    a = p.parse_args(argv)
    return state.enter({"next": cmd_next, "hold": cmd_hold}[a.cmd], a)  # next は spec のディレクトリを取らない（a.dir が無ければ断らない）


if __name__ == "__main__":
    sys.exit(main())
