"""spec に決めていない点（「未決」「TBD」）が残っていないかの lint。承認の前に決めさせる（自走の途中で人に問わないため）。
「人が決める」は数えない（マージ・本番など、人に残すと決めた確定の文で使うため）。"""
import re

WORDS = re.compile(r"未決|TBD", re.I)


def lint(text):
    """コメントを除いた spec.md の本文から ERROR の一覧を返す。"""
    found = sorted({m.group(0) for m in WORDS.finditer(text)})
    return [f"spec に決めていない点「{w}」が残っている。承認の前に決めて書き直す（自走の途中で人に問わないため）" for w in found]
