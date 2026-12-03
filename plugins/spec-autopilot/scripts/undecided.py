"""spec に決めていない点（「未決」「TBD」）が残っていないかの lint。承認の前に決めさせる（自走の途中で人に問わないため）。
「人が決める」は数えない（マージ・本番など、人に残すと決めた確定の文で使うため）。「未決済」「未決裁」「未決算」の複合語、
識別子・path の一部、インラインのコード・コードブロック・URL の中、`- 人の発言:` の原文の引用も数えない。"""
import re

WORDS = re.compile(r"未決(?![済裁算])|(?<![A-Za-z0-9_./-])TBD(?![A-Za-z0-9_./-])", re.I)
CODE = re.compile(r"`[^`]*`|https?://[!-~]+")  # URL は ASCII の URL の文字までにする（後ろの日本語は数える）
QUOTE = re.compile(r"^\s*- 人の発言:")
FENCE = re.compile(r"^\s*```")


def lint(text):
    """コメントを除いた spec.md の本文から ERROR の一覧を返す（当たった行を添える）。"""
    errors, in_block = [], False
    for line in text.splitlines():
        if FENCE.match(line):
            in_block = not in_block
            continue
        if in_block or QUOTE.match(line):
            continue
        errors += [f"spec に決めていない点「{m.group(0)}」が残っている: {line.strip()}。承認の前に決めて書き直す（自走の途中で人に問わないため）"
                   for m in WORDS.finditer(CODE.sub("", line))]
    return errors
