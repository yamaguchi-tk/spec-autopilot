"""自走中に外の原因（spec を直す所の無い、差分の外のテストの赤など）で止めた spec を、人の発言なしに自走へ戻す判定と、その案内の文。
autopilot.py の block --outside と resume と status が使う下の層（building・stages だけに依る。節の hash は呼び出し側が scope_sha で求めて渡す）。"""
import time

from building import sha

COUNT_KEY = "outside_blocks"  # 外の原因の block の回数。blocked は block のたびに上書きされるので別のキーに数える（begin が承認のたびに消す）


def mark(s, blocked, outside):
    """`--outside` の block を記録する。blocked に印を付け、この承認の巡での回数を数える。付けない block は何も変えない。blocked を返す。"""
    if outside:
        blocked["outside"] = True
        s[COUNT_KEY] = int(s.get(COUNT_KEY) or 0) + 1
    return blocked


def refusals(s, d, scope):
    """resume が blocked から人の発言なしに戻すのを断る理由の一覧。空なら戻せる。"""
    b = s.get("blocked") or {}
    if s.get("phase") != "blocked":
        return [f"phase が blocked でない（phase={s.get('phase')}）"]
    if not b.get("outside"):
        return ["`--outside` を付けた block ではない（spec の中の原因は承認し直しで戻す）"]
    if b.get("no_rollback"):
        return ["本番が良くないまま `--no-rollback` で記録した block（本番の扱いは人が決める）"]
    if s.get(COUNT_KEY) != 1:
        return [f"外の原因の block は承認の巡に 1 回だけ戻せる（この巡の回数 {s.get(COUNT_KEY)}）"]
    if not s.get("spec_sha256") or s["spec_sha256"] != sha(d):
        return ["spec.md か ADR の先頭が最後の承認のときと違う"]
    if not s.get("scope_sha256") or s["scope_sha256"] != scope:
        return ["`## 自走の範囲` の節が最後の承認のときと違う（記録が無い spec を含む）"]
    return []


def resume_refusal(s, d, scope):
    """resume が blocked から戻すのを断るときの、止める文。戻せるなら None。"""
    if errors := refusals(s, d, scope):
        return f"resume は wait の後と、外の原因の block（spec が承認のときと同じ）の後だけ受ける: {errors[0]}。承認し直す"


def resume(s, now):
    """block を history に移して戻す。wait が残っていれば wait に戻す（wait の resume が人の発言を求める。止めた時間は wait の resume が足す）。
    wait が無ければ building に戻し、block から今までを paused_sec に足す。移す行に approved_at は書かない（runlog が時間を二重に数えない）。
    戻した phase を返す。"""
    s.setdefault("history", []).append({"phase": "blocked", "blocked": s["blocked"]})
    if s.get("wait"):
        s.update(phase="wait", blocked=None)
    else:
        s.update(phase="building", paused_sec=s.get("paused_sec", 0) + now - float(s["blocked"]["at"]), blocked=None)
    return s["phase"]


def resume_note(d):
    return f"外の原因（spec の外）で止めた。原因が消えたのをコマンドで確かめてから `autopilot.py resume {d}` で戻る（人の発言は要らない。spec を変えていないとき、承認の巡に 1 回だけ）"


def resumed_line(phase):
    # building に戻る行は transcript.py の RESUME_OUT に当たる形のまま。wait に戻るときは自走に戻っていないので当たらない形にする
    return "resume: 自走に戻る" if phase == "building" else "resume: wait に戻る（人の返事を受けてから、もう一度 resume で戻る）"


def asked_line(d, asked):
    # approve --by-advisor は、役ごとの最後の起動の prompt に、行の先頭がこの形の行をちょうど 1 本求める（advisor_approval.reply_errors。asked は advisor_approval.ASKED。この層は advisor_approval を import しない）
    # 範囲は案内の文だけ（判定は変えない）。想定する脅威は案内どおりに起動して承認し直しが断られる事故だけ。やらないこと: approve の判定・import の層を変えない
    return f"2 本の起動の prompt に、行の先頭が `{asked} {d}` の行を 1 本ずつ書く"


def block_guidance(s, d, scope, needs_reply, asked):
    """block の出力の「次にやること」。戻せる外の原因の block は resume を示し、それ以外は承認し直し（needs_reply は相談役で承認し直せず人の返事が要る形か、asked は相談役の prompt に書く行の頭）。"""
    if not refusals(s, d, scope):
        return resume_note(d)
    if not needs_reply:
        return f"人に示す前に、spec を直し、fable-advisor → advice-checker を起動して `approve --by-advisor` で承認し直すのを試す（{asked_line(d, asked)}。数えられるのは spec を直した後に起動した相談役だけ）。通らなければ `lineup.py next` で次に進み、人に 1 通で示す"
    return "人に 1 通で示して返事を待つ（この spec は相談役で承認し直せない）"


def status_line(s, d, scope, needs_reply, asked):
    """status の blocked の行。block の出力と同じ向き（戻せるなら resume、それ以外は承認し直し）。"""
    b = s.get("blocked") or {}
    if not refusals(s, d, scope):
        guide = resume_note(d)
    elif not needs_reply:
        guide = f"まず spec を直して approve --by-advisor の承認し直しを試し（{asked_line(d, asked)}）、通らなければ人に 1 通で示して人の返事を待ち、/autopilot の「人に戻るとき」の手順に従う"
    else:
        guide = "人の返事を待ち、返事を受けたら /autopilot の「人に戻るとき」の手順に従う"
    return f"人に戻した: {b.get('req')}（{b.get('reason')}）。{guide}"


def detached_line(s, d):
    """spec.md が作業ツリーに無い（子のブランチの外へ切り替えた）blocked の行。state.json の記録だけで、止めた要件・理由と続け方を出す。"""
    b = s.get("blocked") or {}
    return (f"人に戻した: {b.get('req')}（{b.get('reason')}）。spec.md が作業ツリーに無い（この spec のブランチでだけ追われている）。"
            f"resume・承認し直しは、このブランチへ切り替えて spec.md を戻してから、/autopilot の「人に戻るとき」の手順で試す。"
            f"目的の spec の子なら、切り替えずに、この子に依らない残りの要件を進めてよい（この子の要件はこの子の受け持ちのまま）")
