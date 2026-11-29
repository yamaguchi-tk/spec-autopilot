#!/usr/bin/env python3
"""このセッションの人の発言の原文を、repo の外（SPEC_AUTOPILOT_HOME の下の said/<spec のディレクトリ名>.md）に書いてパスを出す。

  said.py <dir>    main が承認の前に照合役を起動するとき、先に実行して出力を照合役に渡す

- 集めるのは、このセッションの transcript（UserPromptSubmit hook が記録したパス）の、origin が human の行（user 行と
  queued_command の attachment）の本文。壁打ちの発言は init より前にあるので、init で切らず全部集める
- 読めないとき（記録・transcript が無い、origin の無い transcript〔headless の claude -p など〕）は、理由を 1 行出して rc=0 で終わる
- 発言は公開の repo に入れない。書き先は SPEC_AUTOPILOT_HOME の下だけで、毎回 transcript から全部書き直す
"""
import json
import os
import sys
import tempfile
from pathlib import Path

import autopilot
from transcript import _text


def collect(path):
    """transcript の origin が human の行の本文の並び。origin のある行が 1 つも無ければ None。読めなければ例外を投げる。
    origin を含まない行は読まない。origin を含む行が壊れていれば読み飛ばす。"""
    out, has_origin = [], False
    for line in autopilot.transcript_lines(path):
        if '"origin"' not in line:
            continue
        try:
            o = json.loads(line)
        except ValueError:
            continue
        att = o.get("attachment") if isinstance(o, dict) and isinstance(o.get("attachment"), dict) else {}
        has_origin = has_origin or isinstance(o.get("origin") if isinstance(o, dict) else None, dict) or isinstance(att.get("origin"), dict)
        if not autopilot._human_row(o) or o.get("isCompactSummary"):
            continue
        text = att.get("prompt") if o.get("type") == "attachment" else _text((o.get("message") or {}).get("content"))
        if isinstance(text, str) and text.strip():
            out.append(text)
    return out if has_origin else None


def write(target, texts):
    """同時に走っても、置き換えは 1 回で完結する（一時ファイルに書いてから置き換える）。"""
    target.parent.mkdir(parents=True, exist_ok=True)
    body = "".join(f"## 発言 {i}\n\n{t}\n\n" for i, t in enumerate(texts, 1))
    fd, tmp = tempfile.mkstemp(dir=target.parent, prefix=".said-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as h:
            h.write(body)
        os.replace(tmp, target)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def main(argv):
    d = Path(argv[0]).resolve() if argv else Path.cwd()
    tp = autopilot.prompt_record(d).get("transcript_path")
    if not isinstance(tp, str) or not tp:
        print("said: 人の発言を読めない（このセッションの発言の記録か transcript のパスが無い）")
        return 0
    try:
        texts = collect(tp)
    except OSError as e:
        print(f"said: 人の発言を読めない（transcript を読めない: {type(e).__name__}）")
        return 0
    if texts is None:
        print("said: 人の発言を読めない（transcript に origin が無く、人の発言を見分けられない）")
        return 0
    home = Path(os.environ.get("SPEC_AUTOPILOT_HOME") or Path.home() / ".claude" / "spec-autopilot")
    target = home / "said" / f"{d.name}.md"
    write(target, texts)
    print(f"said: {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
