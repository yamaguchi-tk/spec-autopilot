#!/usr/bin/env python3
"""spec の `## 依頼の許可` の原文を、人の発言（transcript の origin が human の行）と照合する。transcript・light_rules・stages のほかに scripts を import しない下の層
（autopilot.py の最初の承認の門が使う）。

  heard.py <dir>    `## 依頼の許可` の行が `（session: <id>）` で名指しした親セッションの人の発言を、repo の外
                    （SPEC_AUTOPILOT_HOME の下の heard/<spec のディレクトリ名>.<session id>.md）に書いてパスを出す。
                    照合役と相談役 2 段が、承認の前に原文の前後を読める（said.py と同じ置き場の作り）。
                    spec.md を読めないときは、said.py と同じ形で理由を 1 行出して rc=0 で終わる

- 人の発言に数えるのは、このセッションの transcript と、行が名指しした session の transcript（設定の置き場
  〔CLAUDE_CONFIG_DIR か ~/.claude〕の projects/*/<id>.jsonl）の、origin が human の行の本文のうち、人が打った部分
  だけ（許可リスト。transcript._spoken）: bash モードの行（bash-input・bash-stdout などのタグを含む。出力に agent が書いた spec が
  入る）は行ごと数えず、host が差し込む system-reminder は、文字列と list の text の塊のそれぞれで、最初の開きタグから後ろを読まない。読めない transcript・壊れた行は、見つからないものとして扱い、
  読めなかった型と壊れた行の数を NOTE（CLI は出力の行）に足す
"""
import glob
import os
import sys
from pathlib import Path

import stages
from light_rules import grants
from transcript import human_texts, write_texts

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

    def humans(path):  # 人が打った部分だけの、人の発言の本文の並び。読めなければ空
        if path not in cache:
            try:
                texts, broken = human_texts(path, spoken=True)
            except OSError as e:
                texts, broken = None, 0
                notes.append(f"{Path(path).name} を読めない（{type(e).__name__}）ので、人の発言に見つからないものとして扱った")
            if broken:
                notes.append(f"{Path(path).name} の壊れた行 {broken} 本を読み飛ばした")
            cache[path] = texts or []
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
    try:
        text = (d / "spec.md").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        print(f"heard: 人の発言を読めない（spec.md を読めない: {type(e).__name__}）")
        return 0
    sessions = list(dict.fromkeys(s for _, _, s in grants(text) if s))
    if not sessions:
        print("heard: 親セッションを名指しした行が無い（`## 依頼の許可` の行の末尾に `（session: <id>）` を足した行だけ読む）")
    home = Path(os.environ.get("SPEC_AUTOPILOT_HOME") or Path.home() / ".claude" / "spec-autopilot")
    for session in sessions:
        texts, broken, failed = [], 0, []
        for path in named_transcripts(session):
            try:
                t, b = human_texts(path, spoken=True)
            except OSError as e:
                failed.append(type(e).__name__)
                continue
            texts += t or []
            broken += b
        note = (f"（壊れた行 {broken} 本を読み飛ばした）" if broken else "") + (f"（transcript を読めない: {', '.join(failed)}）" if failed else "")
        if not texts:
            print(f"heard: {session} の人の発言を読めない（transcript が無いか、origin が無く人の発言を見分けられない）{note}")
            continue
        target = home / "heard" / f"{d.name}.{session}.md"
        write_texts(target, texts)
        print(f"heard: {target}{note}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
