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
PAUSING = ("startup", "resume")  # セッションの外で止まっていた時間がある起動。compaction・clear は同じセッションの続き
OTHERS = ("spec-autopilot: このセッションが自走を引き受けていない spec がある（fork・同じ repo の別のセッションなど）。"
          "このセッションでは続けず、Stop hook も止めない。人がこのセッションで引き継ぐと言ったときだけ、"
          "先に autopilot.py adopt <dir> を実行してから /autopilot の手順で続ける。")
ADVISE = ("spec-autopilot の相談役の規則: main は案（作り方・直し方・人に戻るときの選択肢）を作る前に価値観（repo と利用者の CLAUDE.md の設計原則、"
          "spec・ADR の人の決定、目的・非目標）を読み、価値観に反する案は選択肢に並べず、退けた理由を 1 行だけ "
          "ADR の `- 価値観で退けた: <案>（<当たる価値観>）` の行かタスクのメモに残す。案の数をそろえるために案を作らない。"
          "残る案が 1 つなら人に問わずにその案で進み、理由を ADR かタスクのメモに残す。"
          "人に問うのは (a) 答えを人しか持たない事実、(b) 利用者の規則が 1 操作ごとに求める操作の許可（マージ・デプロイ・apply・破壊的な削除など）、"
          "(c) 目的を変える決定（要件を落とす・狭める・非目標を広げる。要件の数・範囲・合格の条件・非目標のどれかが承認時より狭まるか広がるか）の 3 つだけ。"
          "(c) に当たるなら、検証役が反証なしでも人に問う。それ以外の迷いは、次の 3 つに分けて決める。"
          "(1) 価値観で案が 1 つに絞れたときは、相談役も検証役も回さずに進む。"
          "(2) 価値観で残る案が 2 つ以上のとき・人に戻るときの選択肢・レビュー指摘の直し方では、相談役を回さず、main が価値観で選んだ案の"
          " `推奨:`・`理由:`・`引いた決定:` の欄を spec-autopilot:advice-checker に 1 本だけ渡して反証を探させる"
          "（依頼の原文と材料の場所も渡す）。根拠に repo の事実（path:行・コード・引いた決定）があるときだけで、無ければ回さずに進む。"
          "advice-checker は main の案を確かめる役で、新しい案は出さない。`判定: 反証なし` なら人に問わず進む。"
          "反証ありなら、自走中（spec の phase が building でこのセッションが引き受けている。状態の行で分かる）は当たる要件だけ park に積んで他を続け、"
          "自走していないときは反証（判定と根拠）と自分の案を添えて人に問う。反証は main が自分でしない（main は案の作り手で、自分の案に寄るため）。"
          "(3) 1 段目の相談役（spec-autopilot:fable-advisor）を回すのは、目的の spec の子の承認（`approve --queue --by-advisor`）、"
          "block の後の承認し直し（`approve --by-advisor`）、軽量フローの M の承認（`light.py approve`）、"
          "人が相談役を名指ししたとき、IaC の初回の apply を含む spec の 5 つだけ。"
          "この 5 つは次の 2 段の相談で決める。"
          "相談役は main の代わりに選ぶ役ではなく、main が価値観で選んだ案が人の選びと同じかを確かめる役。"
          "1 段目は spec-autopilot:fable-advisor を 1 本、main の案を渡さず（案に寄らせないため）材料を場所で渡して起動し、推奨を先に出させる。"
          "main は推奨を受け取った後に、自分の案と並べて比べる。2 段目は、その推奨の `推奨:`・`理由:`・`引いた決定:` の欄だけ"
          "（推論の過程・比較の軸は渡さない）と、依頼の原文と材料の場所を spec-autopilot:advice-checker に渡して 1 本起動し、"
          "根拠を repo の事実に当てて反証を探させる。`判定: 反証あり` なら、最初の材料の場所・最初の推奨・成り立たない主張を"
          "渡して最初の推奨を出した相談役を 1 本起動し、1 回だけ推奨を直させ、検証はし直さない（段は 2 段で止める）。"
          "main の案と相談役の推奨が同じで advice-checker が `判定: 反証なし` なら人に問わず進む。"
          "違うか反証ありなら、自走中は当たる要件だけ park に積んで他を続け、"
          "自走していないときは食い違い（推奨・反証の判定と根拠・自分の案）を添えて人に問う。推奨を直したときは最初の推奨と並べて、直した推奨が検証されていないと書く。"
          "推奨の反証は main が自分でしない。"
          "案か推奨が `引いた決定:` を持つとき、advice-checker がその主張を `成り立つ` としたならその検証で読み直しに代える。"
          "反証ありで直させた推奨と、`確かめられない` とされた主張は、main が引かれた行を読み直してから使う。"
          "advice-checker を回さなかった・起動できなかったときも、main が引いた行を読み直してから使う。"
          "fable-advisor か advice-checker を起動できないとき（再試行は 1 回まで）は、本文に `<agent>: unavailable（理由）` と書いて進む。"
          "2 段目を起動できなければ、推奨が検証されていないと書く。"
          "spec-autopilot:opus-advisor は、人が名指ししたときだけ起動する。名指しのときは opus-advisor を 1 段目にし、"
          "2 段目の advice-checker は同じく回し、反証ありの直しは最初の推奨を出した opus-advisor にさせる。"
          "1 つの確認に 1 回で、人の直しを受けた示し直しでは相談し直さない。決めることの無い報告は相談の対象にしない。"
          "repo の規則か手順（CLAUDE.md・/gdd-dev など）に別の相談の規定があれば、問う範囲の 3 つも含めてそちらに従う。")
ASK_FILE = Path(__file__).resolve().parents[1] / "commands" / "spec.md"
ASK_HEADING = "## 問いの書き方"
ADVISE += (f" /autopilot・/spec の流れの外で人に判断を求める文（pre-pr-review で止まったときの相談など）も、{ASK_FILE} の「{ASK_HEADING}」の 1〜5"
           "（内部の呼び名を説明なしで使わない・問う理由の具体例を先に書く・推奨を 1 つ先頭に置く・選ぶと何が変わるかで選択肢を書き分ける・"
           "「わからない」と返されたら具体例から書き直す）に従って書く。/autopilot・/spec の流れの中（done の後を含む）は、その流れの決まりに従う。")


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
        out.append(f"spec-autopilot の{where}で相談役・検証役・照合役の段が既定でない。上の規則と /autopilot の本文の名前を次のように読み替えて起動する: "
                   + "、".join(swaps) + "（人が opus-advisor を名指ししたときは今のとおり）。")
    for layer, path, errors in bad:
        fix = "`setup --session` で書き直すか `setup --session --reset` で消す" if layer == "セッションの上書き" else "`setup` で書き直すか `setup --reset` で消す"
        use = "この上書きは使わず、手元の設定と既定の段で作る" if layer == "セッションの上書き" else "読める行だけを使う"
        out.append(f"spec-autopilot: {layer} {path} に読めない行がある（{'; '.join(errors)}）。{use}。"
                   f"`python3 {Path(ladder.__file__).resolve()} show` で見て、{fix}。")
    return " ".join(out) or None


def describe(autopilot, d, payload, own):
    """(このセッションが引き受けた spec か, 状態の文) を返す。知らせない spec は文が None。"""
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
    except Exception as e:
        if not mine:
            return False, f"{d}: state.json が読めない（{type(e).__name__}）"
        return True, f"{d}: state.json か成果物が読めない（{type(e).__name__}）。直してから続ける"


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
        mine = [p for ok, p in found if ok and p] + unreadable
        others = [p for ok, p in found if not ok and p]
        try:  # 設定が読めなくても再開を止めない
            setting = advisor_setting(payload.get("session_id"))
        except Exception as e:
            setting = f"spec-autopilot: 手元の設定を読めなかった（{type(e).__name__}）。`ladder.py show` で確かめる。"
        blocks = [ADVISE] + ([setting] if setting else []) + ([HEADER + "\n\n" + "\n\n".join(mine)] if mine else []) + (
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
