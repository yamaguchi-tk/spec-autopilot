"""自走中に外の原因（spec を直す所の無い、差分の外のテストの赤など）で止めた spec を、人の発言なしに自走へ戻す判定と、その案内の文。
autopilot.py の block --outside と resume と status が使う下の層（building・stages だけに依る。節の hash は呼び出し側が scope_sha で求めて渡す）。"""
import time

from building import sha

COUNT_KEY = "outside_blocks"  # 外の原因の block の回数。blocked は block のたびに上書きされるので別のキーに数える（begin が承認のたびに消す）


def mark(s, blocked):
    """`--outside` の block を記録する。blocked に印を付け、この承認の巡での回数を数える。"""
    blocked["outside"] = True
    s[COUNT_KEY] = int(s.get(COUNT_KEY) or 0) + 1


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
