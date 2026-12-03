"""spec に決めていない点（「未決」「TBD」）が残っていないかの lint。承認の前に決めさせる（自走の途中で人に問わないため）。
「人が決める」は数えない（マージ・本番など、人に残すと決めた確定の文で使うため）。「未決済」「未決裁」「未決算」の複合語、
英数字・`_` に隣り合う TBD、インラインのコード（識別子・path は `` ` `` で囲む）・URL の中、premises.py が「人の発言」と読む行の「」の中の原文は数えない。
コードブロックは外さずに数える（見分け方が Markdown の描画とずれると、見える本文を通してしまうため。止める側に倒す）。"""
import re

from premises import PREMISE_KINDS

WORDS = re.compile(r"未決(?![済裁算])|(?<![A-Za-z0-9_])TBD(?![A-Za-z0-9_])", re.I)
CODE = re.compile(r"`[^`]*`|https?://[!-~]+")  # URL は ASCII の URL の文字までにする（後ろの日本語は数える）
HUMAN = dict(PREMISE_KINDS)["人の発言"]  # 前提の lint が「人の発言」と読む行だけで、「」の組を外す
PAIR = re.compile(r"「[^」]*」")  # 組の間の本文は数える（premises は最初の「から最後の」までを 1 つに読むので、行ごと外すと通ってしまう）


def lint(text):
    """コメントを除いた spec.md の本文から ERROR の一覧を返す（当たった行を添える）。"""
    return [f"spec に決めていない点「{m.group(0)}」が残っている: {line.strip()}。承認の前に決めて書き直す（自走の途中で人に問わないため）"
            for line in text.splitlines() for m in WORDS.finditer(CODE.sub("", PAIR.sub("", line) if HUMAN.match(line) else line))]
