#!/usr/bin/env python3
"""中断・compaction の後に、自走中の spec の状態を新しい文脈に渡す SessionStart hook。

- 起動・再開・compaction・clear のどれでも動く。見る spec は、このセッションの記録と cwd の repo の spec
- 壁打ち中（discovery）・自走中（building）・確認待ち（wait）・人に戻した（blocked）・着手待ち（queued）の spec の状態（autopilot.py status）を additionalContext に入れる
- 記録には足さない。このセッションの記録に無い自走中・確認待ちの spec（fork・同じ repo の別のセッション・/clear の後）は、
  予算に触らず、場所と phase だけを出し、続ける指示を出さない。引き継ぐのは、人がそのセッションで引き継ぐと言ったときの autopilot.py adopt だけ
- 起動（startup）と再開（resume）では、このセッションの記録にある自走中の spec の、最後の活動から今までを予算から外す（中断の時間を数えない）
- 状態は repo のファイルが正本で、会話の記憶には頼らせない
- spec の有無によらず、人に返事を求める前に相談役へ聞く規則（ADVISE）を毎回渡す（plugin を入れた全 repo に届く場所がここだけのため）
- 止めない。読めない spec はその旨を渡し、hook 自体が読めないときは systemMessage と ADVISE を出す。出力は ASCII の JSON
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

HEADER = ("spec-autopilot: 続きのある spec がある。状態は repo のファイル（spec.md・tasks.md・qa.md・state.json）が正本で、"
          "会話の記憶に頼らず、下の状態から続ける。手順は /autopilot の command 本文、行き詰まりは references/dead-end.md。")
SHOWN = ("discovery", "building", "wait", "blocked", "queued")
RECORDED = ("building", "wait", "queued")
SKIPPED = "skipped"  # describe の 1 つ目: 引き受けた spec だが state.json が無く、行列から飛ばした（HEADER の「続ける」に入れない）
PAUSING = ("startup", "resume")  # セッションの外で止まっていた時間がある起動。compaction・clear は同じセッションの続き
OTHERS = ("spec-autopilot: このセッションが自走を引き受けていない spec がある（fork・同じ repo の別のセッションなど）。"
          "このセッションでは続けず、Stop hook も止めない。人がこのセッションで引き継ぐと言ったときだけ、"
          "先に autopilot.py adopt <dir> を実行してから /autopilot の手順で続ける。")
ADVISE_FILE = Path(__file__).resolve().parents[1] / "references" / "advisor-rule.md"
C_EXCEPTION_FILE = Path(__file__).resolve().parents[1] / "references" / "c-exception.md"
ADVISE = ("spec-autopilot の相談役の規則: main は案（作り方・直し方・人に戻るときの選択肢）を作る前に価値観（repo と利用者の CLAUDE.md の設計原則、"
          "spec・ADR の人の決定、目的・非目標）を読み、価値観に反する案は選択肢に並べず、退けた理由を 1 行だけ "
          "ADR の `- 価値観で退けた: <案>（<当たる価値観>）` の行かタスクのメモに残す。案の数をそろえるために案を作らない。"
          "残る案が 1 つなら人に問わずにその案で進み、理由を ADR かタスクのメモに残す。"
          "人に問うのは (a) 答えを人しか持たない事実、(b) 利用者の規則が 1 操作ごとに求める操作の許可（マージ・デプロイ・apply・破壊的な削除など）、"
          "(c) 目的を変える決定（要件を落とす・狭める・非目標を広げる。"
          "spec を承認するかの問いも (c) に当たる）のうち、相談役 2 段の門が人の返事を求めたとき"
          "（相談役の否、検証役の反証ありか確かめられない 1 以上、approve が人の返事を求めた ERROR）の 3 つだけ。"
          f"(c) は相談役 2 段で決める（6 つの外でも。例外は、承認した spec の本文を変えない直しで、{C_EXCEPTION_FILE} の「(c) の例外」の 3 つの条件を満たし、advice-checker が反証なし・確かめられない 0 と返し、記録を残すもの）。それ以外の迷いは次の 3 つで決める。"
          "(1) 価値観で案が 1 つに絞れたときは、相談役も検証役も回さずに進む。"
          "(2) 価値観で残る案が 2 つ以上のとき・人に戻るときの選択肢・レビュー指摘の直し方では、相談役を回さず、main が価値観で選んだ案の"
          " `推奨:`・`理由:`・`引いた決定:` の欄を spec-autopilot:advice-checker に 1 本だけ渡して反証を探させる"
          "（依頼の原文と材料の場所も渡す）。根拠に repo の事実（path:行・コード・引いた決定）があるときだけで、無ければ回さずに進む。"
          "(3) 1 段目の相談役（spec-autopilot:fable-advisor）を回すのは、壁打ち中の spec の最初の承認（`approve --by-advisor`。`--goal` の目的の spec を含む）、"
          "目的の spec の子の承認（`approve --queue --by-advisor`）、block の後の承認し直し（`approve --by-advisor`）、"
          "軽量フローの M の承認（`light.py approve`）、人が相談役を名指ししたとき、IaC の初回の apply を含む spec の 6 つだけ。"
          "この 6 つは次の 2 段の相談で決める（fable-advisor → advice-checker。両方の起動の prompt に、行の先頭が "
          "`spec のディレクトリ: <承認する spec のディレクトリ>` の行を 1 本書く）。"
          "spec-autopilot:opus-advisor は、人が名指ししたときだけ起動する。"
          f"(2)・(3) の起動の前に、渡すもの・反証ありのときの扱いの手順を {ADVISE_FILE} で読む。"
          "repo の規則か手順（CLAUDE.md・/gdd-dev など）に別の相談の規定があれば、問う範囲の 3 つも含めてそちらに従う。")
ASK_FILE = Path(__file__).resolve().parents[1] / "commands" / "spec.md"
ASK_HEADING = "## 問いの書き方"
ADVISE += (f" /autopilot・/spec の流れの外で人に判断を求める文も、{ASK_FILE} の「{ASK_HEADING}」の 1〜5"
           "（内部の呼び名を説明なしで使わない・問う理由の具体例を先に書く・推奨を 1 つ先頭に置く・選ぶと何が変わるかで選択肢を書き分ける・"
           "「わからない」と返されたら具体例から書き直す）に従って書く。人に問う文は、`問いの種類:`（人しか知らない事実・操作の許可・目的を変える決定のどれか）・"
           "`背景:`（問う理由の出来事）・`推奨:` の 3 行を付け、`？` で終わる行は 1 つだけにする"
           "（spec を扱った後は、Stop hook がこの形でない問いで turn を終えさせない。どの種類にも当たらない問いは問わずに進む）。/autopilot・/spec の流れの中（done の後を含む）は、その流れの決まりに従う。")


def advisor_setting(session=None):
    """相談・検証・照合の段（セッションの上書き → 手元の設定 → 同梱の既定の順で決めた段）の、ADVISE に足す 1 行（段が既定でなければ「既定の名前 → 使う名前」、設定が読めなければ直し方）。無ければ None。
    session は payload の session_id（セッション id の形でなければセッションの層は使わない）。"""
    import ladder

    rows, _, over, bad = ladder.resolve(session)
    session_bad = any(layer == "セッションの上書き" for layer, _, _ in bad)
    swaps, layers = [], set()
    for role, rungs in ladder.ADVISORS.items():
        key = ladder.CONFIG_KEY[role]
        swap = ladder.swap_line(role, rows[key]) if key in rows else None
        if swap:
            swaps.append(swap)
            layers.add("session" if key in over and not session_bad else "base")
    out = []
    if swaps:  # 読み替えに寄与した層だけを挙げる
        where = "と".join(name for tag, name in [("base", f"手元の設定（{ladder.config_path()}）"),
                                                 ("session", f"このセッションの上書き（{ladder.session_path(session)}）")] if tag in layers)
        out.append(f"spec-autopilot の{where}で相談役・検証役・照合役の段が既定でない。上の規則と指す文書と /autopilot の本文の名前を次のように読み替えて起動する: "
                   + "、".join(swaps) + "（人が opus-advisor を名指ししたときは今のとおり）。")
    for layer, path, errors in bad:
        fix = "`setup --session` で書き直すか `setup --session --reset` で消す" if layer == "セッションの上書き" else "`setup` で書き直すか `setup --reset` で消す"
        use = "この上書きは使わず、手元の設定と既定の段で作る" if layer == "セッションの上書き" else "読める行だけを使う"
        out.append(f"spec-autopilot: {layer} {path} に読めない行がある（{'; '.join(errors)}）。{use}。"
                   f"`python3 {Path(ladder.__file__).resolve()} show` で見て、{fix}。")
    return " ".join(out) or None


def describe(autopilot, d, payload, own):
    """(このセッションが引き受けた spec か〔state.json が無く飛ばした spec は SKIPPED〕, 状態の文) を返す。知らせない spec は文が None。
    範囲（Issue #401）: 引き受けた spec の state.json が無いときの文を lineup.py next の skipped の行にそろえ、型名を元の型名にする。
    想定する脅威: 事故（ブランチの切り替え・worktree の削除）だけ。やらないこと: 知らせる spec の選び方と、再開を止める・止めないの変更。"""
    mine = False  # 場所が読めない spec は、引き受けていないものとして扱う（続ける指示を出さない）
    try:
        mine = d.resolve() in own
        phase = autopilot.load_state(d).get("phase")
        if phase not in SHOWN:
            return True, None
        if phase in RECORDED and not mine:  # 状態の行は指示を含むので出さない（場所と phase だけ）
            return False, f"{d}: phase={phase}。引き継ぐときだけ: autopilot.py adopt {d}"
        if phase in RECORDED and payload.get("source") in PAUSING:
            autopilot.pause_since_last_activity(d)
        report = d / "watch-report.md"  # 見回り役が起こせなかった理由
        return True, "\n".join(autopilot.status(d) + ([f"見回り役の報告: {report}（読んでから続ける）"] if report.exists() else []))
    except Exception as e:  # 型名は load_state が包む前の元の型名（Issue #401）
        from state import MISSING, why

        if not mine:
            return False, f"{d}: state.json が読めない（{why(e)}）"
        gone = False  # 有無を確かめられなければ、ある側（直してから続ける）に倒す（Path.exists は版により OSError を False にするので stat で分ける）
        if isinstance(e, MISSING):
            try:
                (d / "state.json").stat()
            except MISSING:
                gone = True
            except (OSError, ValueError):
                pass
        if gone:  # lineup.py next・Stop hook と同じく飛ばす（Issue #401）。続ける spec には数えない
            return SKIPPED, f"skipped: {d.name}（state.json が無い。ブランチか worktree を戻すまで行列から飛ばす）"
        return True, f"{d}: state.json か成果物が読めない（{why(e)}）。直してから続ける"


def main():
    try:
        import autopilot
        import stop

        payload = json.loads(sys.stdin.buffer.read() or b"{}")
        unreadable = []
        own = {d.resolve() for d in stop.recorded(autopilot, payload, [])}
        found = [describe(autopilot, d, payload, own) for d in stop.candidates(autopilot, payload, unreadable)]
        try:  # 見回り役が host の生死を読む。書けなくても再開は止めない
            __import__("watch").record_host(payload)
        except Exception:
            pass
        mine = [p for ok, p in found if ok is True and p] + unreadable
        skipped = [p for ok, p in found if ok == SKIPPED]
        others = [p for ok, p in found if not ok and p]
        try:  # 設定が読めなくても再開を止めない
            setting = advisor_setting(payload.get("session_id"))
        except Exception as e:
            setting = f"spec-autopilot: 手元の設定を読めなかった（{type(e).__name__}）。`ladder.py show` で確かめる。"
        blocks = [ADVISE] + ([setting] if setting else []) + ([HEADER + "\n\n" + "\n\n".join(mine)] if mine else []) + (["\n".join(skipped)] if skipped else []) + (
            [OTHERS + "\n\n" + "\n\n".join(others)] if others else [])
        out = {"hookSpecificOutput": {"hookEventName": "SessionStart",
                                      "additionalContext": "\n\n".join(blocks)}}
    except Exception as e:  # 再開を止めない
        out = {"systemMessage": f"spec-autopilot の SessionStart hook が状態を読めなかった（{type(e).__name__}）。autopilot.py status で確かめる",
               "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": ADVISE}}
    print(json.dumps(out))  # ASCII だけにする
    return 0


if __name__ == "__main__":
    sys.exit(main())
