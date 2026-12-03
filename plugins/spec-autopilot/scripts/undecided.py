"""spec に決めていない点（「未決」「TBD」）が残っていないかの lint。承認の前に決めさせる（自走の途中で人に問わないため）。
「人が決める」は数えない（マージ・本番など、人に残すと決めた確定の文で使うため）。「未決済」「未決裁」「未決算」の複合語、
英数字に挟まれた TBD、インラインのコード（識別子・path は `` ` `` で囲む）・閉じたコードブロック・URL の中、`- 人の発言:` の「」の中の原文は数えない。
閉じないコードブロックは、本文として数える（止める側に倒す）。"""
import re

WORDS = re.compile(r"未決(?![済裁算])|(?<![A-Za-z0-9_])TBD(?![A-Za-z0-9_])", re.I)  # 識別子・path はバッククォートで囲めば数えない（CODE）
CODE = re.compile(r"`[^`]*`|https?://[!-~]+")  # URL は ASCII の URL の文字までにする（後ろの日本語は数える）
QUOTE = re.compile(r"^(\s*- 人の発言:\s*)「[^」]*」")  # 原文の引用だけを消し、残りは数える
FENCE = re.compile(r"^\s*(`{3,})[^`]*$")


def _hits(line):
    return [f"spec に決めていない点「{m.group(0)}」が残っている: {line.strip()}。承認の前に決めて書き直す（自走の途中で人に問わないため）"
            for m in WORDS.finditer(CODE.sub("", QUOTE.sub(r"\1", line)))]


def lint(text):
    """コメントを除いた spec.md の本文から ERROR の一覧を返す（当たった行を添える）。"""
    errors, block, fence = [], [], None
    for line in text.splitlines():
        m = FENCE.match(line)
        if fence is None and m:
            fence, block = m.group(1), [line]
        elif fence is not None:
            if line.strip().startswith(fence) and line.strip().strip("`") == "":
                fence, block = None, []
            else:
                block.append(line)
        else:
            errors += _hits(line)
    return errors + [e for line in block for e in _hits(line)]  # 閉じなかった block は本文として数える
