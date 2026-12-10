#!/usr/bin/env python3
"""承認の門（人の発言・相談役の記録）が「いつより後」を数えるかの起点を、承認の中身のハッシュで決める。

- 承認の中身のハッシュは、spec.md の全体（作り方の節を含める）から、先頭の `- ADR:` 行の連番の桁だけを外して計算する。
  連番は並行の branch との番号の取り合いで改番されるので外す。要件・作り方の文は 1 文字でも変えれば別のハッシュになる
- `autopilot.py lint` の CLI が通ったときだけ、{ハッシュ, そのハッシュを初めて見た時刻} を state.json の `consent` に残す
  （同じハッシュでは書き換えない）。approve の中の lint の検査は記録しない。前の版が残した full・mtime の欄は読まずに受ける
- 起点は、今のハッシュの記録があるときだけ、記録の時刻（spec.md の最後の変更の時刻より前のときだけ）。mtime は見ない
  （git switch・merge で mtime だけが変わっても起点は動かない）。記録は最後に lint を通した中身 1 つだけなので、
  lint(A)→lint(B)→A に戻すと記録 B と合わず、記録が無い・読めないときと同じく spec.md の最後の変更の時刻になる。
  lint を通さずに見せた B に OK をもらって A に戻す場合は守らない（手順違反。ADR の Consequences）
- 想定するのは事故（中身の違う spec で承認を通すこと）。state.json の偽造は守らない
"""
import contextlib
import fcntl
import hashlib
import json
import math
import os
import re
import time
from pathlib import Path

from after import after_name
from stages import SIZE_ANY, repo_root, section_span
from state import load_state, why

ADR_LINE = re.compile(r"^- ADR:\s*(\S+)\s*$", re.M)
OWN_ADR = "\0ADR\0"  # 本文に素では書けない置き換え記号
ADR_NUMBER = re.compile(r"(?!\d{4}-\d{2}-\d{2}-)(\d+)-")  # 連番の ADR のファイル名の番号。日付の名前は番号と読まない
GATED = ("discovery", "blocked", "done")  # approve が受ける phase。ほかの phase の state.json は書かない


def adr_error(d):
    """spec の先頭の `- ADR:` 行と、それが指すファイルを確かめ、足りなければ理由を返す。"""
    adr = ADR_LINE.search((d / "spec.md").read_text(encoding="utf-8").split("\n## ", 1)[0])
    if not adr:
        return "spec.md の先頭に `- ADR: docs/adr/<file>.md` が無い"
    if not (repo_root(d) / adr.group(1)).is_file():
        return f"ADR {adr.group(1)} が無い"
    return None


def after_errors(d, queue=False):
    """依る spec のある spec を --queue なしで承認しようとしたときの ERROR の一覧。"""
    if not queue and after_name(d) and load_state(d).get("phase") == "discovery":
        return ["依る spec のある spec は --queue で承認する（着手のときに lineup.py next が依る spec の先端に載せ替える）"]
    return []


def phase_errors(d, goal=False):
    """phase と先頭の `- ADR:` 行で approve が断る ERROR の一覧。goal では phase は discovery だけを受ける（goal.approve の断りと同じ）。"""
    phase = load_state(d).get("phase")
    errors = []
    if phase not in (("discovery",) if goal else GATED):
        errors.append(f"approve{' --goal' if goal else ''} は壁打ち中（discovery）{'' if goal else '・block の後・done の後'}だけ受ける（phase={phase}）")
    if adr := adr_error(d):
        errors.append(f"{adr}。作り方の選択を ADR に書いてから承認する")
    return errors


def refusals(d, goal=False, queue=False):
    """approve が人の発言の門のほかの理由で断る検査（依る spec の行と --queue・phase・ADR 行）の全部。lint --goal が呼ぶ。
    approve は相談役の検査（--by-advisor）より前に after_errors、後に phase_errors を呼ぶ（相談役の「人の返事が要る」の案内を先に出すため）。"""
    return after_errors(d, queue) + phase_errors(d, goal)


def numberless(head):
    """spec の先頭（最初の `## ` より前）の `- ADR:` 行から、連番の桁を外す（ディレクトリと slug は残す）。"""
    def one(m):
        folder, name = os.path.split(m.group(1))
        number = ADR_NUMBER.match(name)
        return m.group(0).replace(m.group(1), os.path.join(folder, OWN_ADR + name[number.end(1):])) if number else m.group(0)

    return ADR_LINE.sub(one, head)


def without_size_line(text):
    """「## 制約」の節の中の `- 大きさ:` の行だけを外す（大きさは止める理由にしないので、書き換えで承認し直しにしない。ほかの節の行と予算の行は外さない）。"""
    span = section_span(text, "制約")
    return text if span is None else text[:span[0]] + SIZE_ANY.sub("", text[span[0]:span[1]]) + text[span[1]:]


def content_sha(text):
    """承認の中身のハッシュ。作り方の節を含め、先頭の `- ADR:` 行の連番の桁と、「## 制約」の `- 大きさ:` の行だけを外す。"""
    head, sep, rest = without_size_line(text).partition("\n## ")
    return hashlib.sha256((numberless(head) + sep + rest).encode("utf-8")).hexdigest()


def _hex(v):
    return isinstance(v, str) and re.fullmatch(r"[0-9a-f]{64}", v) is not None


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def valid(rec):
    """記録の形の検査。sha256 は 64 桁の 16 進、at は有限の数。前の版の full・mtime の欄は読まずに受ける。"""
    return isinstance(rec, dict) and _hex(rec.get("sha256")) and _num(rec.get("at"))


def origin(d, s):
    """承認の門の起点（秒）。今の中身の記録があればその時刻、無ければ spec.md の最後の変更の時刻。"""
    spec = d / "spec.md"
    mtime = spec.stat().st_mtime
    rec = s.get("consent")
    if not valid(rec):
        return mtime
    if rec["sha256"] == content_sha(spec.read_text(encoding="utf-8")):
        return min(rec["at"], mtime)
    return mtime


def record(d):
    """lint が通った spec の中身を残す。lint 同士が同時に書いても互いの記録を落とさないよう、spec のディレクトリの fd に
    flock を取り（ロック用のファイルは作らない）、その中で state.json を読み直し、`consent` だけを当てる。
    守るのは lint 同士の書き込みだけで、ほかのコマンドの state.json の書き込みとは排他にならない。
    返すのは利用者に知らせる NOTE の文。"""
    notes = []
    f = d / "state.json"
    if not f.is_file():
        return notes
    spec = d / "spec.md"
    digest = content_sha(spec.read_text(encoding="utf-8"))
    try:
        fd = os.open(d, os.O_RDONLY)
    except OSError as e:
        return [f"spec のディレクトリを開けない（{type(e).__name__}）ので、承認の中身の記録は残さない"]
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        try:
            s = load_state(d)
            phase = s.get("phase")
        except (OSError, ValueError) as e:
            return [f"state.json が読めない（{why(e)}）ので、承認の中身の記録は残さない"]
        if phase not in GATED:
            return notes
        cur = s.get("consent")
        if valid(cur) and cur["sha256"] == digest:
            return notes
        tmp = d / f".state.json.{os.getpid()}"
        try:
            if "consent" in s and not valid(cur):
                kept = d / f"state.json.consent-broken-{time.time_ns()}"
                kept.write_text(json.dumps(cur, ensure_ascii=False) + "\n", encoding="utf-8")
                notes.append(f"state.json の consent の形が違う。元の中身は {kept.name} に残し、今の中身で記録し直す")
            s["consent"] = {"sha256": digest, "at": time.time()}
            tmp.write_text(json.dumps(s, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            os.replace(tmp, f)
        except OSError as e:
            with contextlib.suppress(OSError):
                tmp.unlink()
            return [*notes, f"state.json の隣に書き込めない（{type(e).__name__}）ので、承認の中身の記録は残さない"]
    finally:
        os.close(fd)
    return notes
