# ADR: object でない state.json は、load_state が 1 か所で ValueError にする

- 日付: 2026-12-09
- 状態: Accepted
- spec: docs/specs/2026-12-09-load-state-object-413

## Context
load_state は object でない値をそのまま返す。読む側は、object かを確かめる 2 行の写しを 5 か所に持つ読み手と、確かめずに `.get` で AttributeError を出す読み手に分かれ、同じ記録の知らせの型名が読み手によって違う（Issue #413）。#389・#404・#411 と、読み手ごとの直しが 3 本続いた。

## 選択肢
1. load_state で object を確かめて ValueError にし、5 か所の写しを外す（stats.line は load_state に寄せる。Issue が名指ししていない直読みの agent_gate.problem・consent.record は、大きさ L を避けて 2 本目の spec にする）: 変える行は少なく、写しが減る。受け口を持つ読み手は今の except でそのまま受ける
2. 確かめない読み手ごとに 2 行を足す（#411 の形）: 足す行が読み手の数だけ増え、次の読み手でまた漏れる

## Decision
1 を選ぶ。R1・R2 は読み手によらず ValueError で扱うことを求め、R3・R4 は今の 1 行の知らせと読めない形の扱いを変えないことを求める。load_state が ValueError を上げれば、写しの 2 行と同じ例外が同じ受け口に入る。

- 直し方: 入力の約束を変える
- 入力の約束: load_state が返す値は object（読めた値が object でなければ ValueError）
- 退けた: 要らなくする（object でない state.json を確かめずに読むと、受け口の無い読み手が AttributeError で落ち、型名が読み手ごとに食い違ったまま残る）
- 価値観で退けた: 2（DRY。同じ 2 行の写しが読み手の数だけ増える）

## Consequences
- object でない state.json は、どの読み手でも ValueError「state.json が object でない」で扱われる
- goal.load_object、reply_errors・read_specs・lineup.released・stats.line の写しが無くなる
- stats.line の深い入れ子は、RecursionError の traceback から「読めない（ValueError: …）」の 1 行になる
- 直読みの agent_gate.problem・consent.record は 2 本目の spec まで残る
- CLI で読めない state.json が traceback になるのは、壊れた JSON と同じく残る（非目標。state.enter の「やらないこと」を変える別の設計）
