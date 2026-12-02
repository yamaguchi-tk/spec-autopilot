"""spec に決めていない点が残っていないかの lint。承認の前に決めさせる（自走の途中で人に問わないため）。"""
import re

WORDS = re.compile(r"人が決める|未決|TBD", re.I)
COMMENT = re.compile(r"<!--.*?-->", re.S)


def lint(text):
    """spec.md の本文（コメントを除く）から ERROR の一覧を返す。"""
    found = sorted({m.group(0) for m in WORDS.finditer(COMMENT.sub("", text))})
    return [f"spec に決めていない点「{w}」が残っている。承認の前に決めて書き直す（自走の途中で人に問わないため）" for w in found]
