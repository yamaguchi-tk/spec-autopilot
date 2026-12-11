#!/usr/bin/env python3
"""spec の `## 依頼の許可` の原文を、人の発言（transcript の origin が human の行）と照合する。transcript・light_rules・stages のほかに scripts を import しない下の層
（autopilot.py の最初の承認の門が使う）。

  heard.py <dir>    `## 依頼の許可` の行が `（session: <id>）` で名指しした親セッションの人の発言を、repo の外
                    （SPEC_AUTOPILOT_HOME の下の heard/<spec のディレクトリ名>.<session id>.md）に書いてパスを出す。
                    照合役と相談役 2 段が、承認の前に原文の前後を読める（said.py と同じ置き場の作り）

- 人の発言に数えるのは、このセッションの transcript と、行が名指しした session の transcript（設定の置き場
  〔CLAUDE_CONFIG_DIR か ~/.claude〕の projects/*/<id>.jsonl）の、origin が human の行の本文。host が差し込む
  system-reminder の塊は外してから照合する。読めない transcript の行は、見つからないものとして扱う
"""
import glob
import os
import re
import sys
from pathlib import Path

import stages
from light_rules import grants
from transcript import human_texts, write_texts

REMINDER = re.compile(r"<system-reminder>.*?(?:</system-reminder>|\Z)", re.S)


def named_transcripts(session):
    """名指しした session の transcript（設定の置き場の projects/*/<id>.jsonl）。"""
    if not isinstance(session, str) or not stages.SESSION_ID.fullmatch(session):
        return []
    home = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    return sorted(p for p in home.glob(f"projects/*/{glob.escape(session)}.jsonl") if p.is_file())


def matcher(own, notes):
    """first_errors に渡す照合の関数（種類・原文・session id → 原文が見つかった transcript のファイル名か None）。
    own はこのセッションの transcript のパス（無ければ None）。見つけたら、数えた種類と transcript のファイル名の NOTE を notes に足す。"""
    cache = {}

    def humans(path):  # system-reminder の塊を外した、人の発言の本文の並び。読めなければ空
        if path not in cache:
            try:
                texts = human_texts(path)[0] or []
            except OSError:
                texts = []
            cache[path] = [REMINDER.sub("", t) for t in texts]
        return cache[path]

    def heard(kind, quote, session):
        for path in [str(own)] * bool(own) + [str(p) for p in named_transcripts(session)]:
            if any(quote in t for t in humans(path)):
                notes.append(f"依頼の許可の `- {kind}:` を、最初の承認の人の返事の代わりに数えた（原文は {Path(path).name} の人の発言にあった）")
                return Path(path).name
        return None

    return heard


def main(argv):
    d = Path(argv[0]).resolve() if argv else Path.cwd()
    sessions = list(dict.fromkeys(s for _, _, s in grants((d / "spec.md").read_text(encoding="utf-8")) if s))
    if not sessions:
        print("heard: 親セッションを名指しした行が無い（`## 依頼の許可` の行の末尾に `（session: <id>）` を足した行だけ読む）")
    home = Path(os.environ.get("SPEC_AUTOPILOT_HOME") or Path.home() / ".claude" / "spec-autopilot")
    for session in sessions:
        texts = []
        for path in named_transcripts(session):
            try:
                texts += human_texts(path)[0] or []
            except OSError:
                pass
        if not texts:
            print(f"heard: {session} の人の発言を読めない（transcript が無いか、origin が無く人の発言を見分けられない）")
            continue
        target = home / "heard" / f"{d.name}.{session}.md"
        write_texts(target, texts)
        print(f"heard: {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
