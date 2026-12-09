# ADR: object でない state.json は、読む側で ValueError にして読めない記録の 1 行に流す

- 日付: 2026-12-09
- 状態: Accepted
- spec: docs/specs/2026-12-09-nonobject-state-411

## Context
load_state は object かを確かめずに返す。goal.py の cmd と advisor_approval.reply_errors は、読んだ直後に `s.get` を呼ぶので、`[1]` などの state.json で AttributeError の traceback を出す（Issue #411）。

## 選択肢
1. 2 か所で、読んだ直後に object でなければ ValueError にして、今の except の 1 行に流す: 変えるのは 2 か所で各 2 行。goal.py の cover と同じ形
2. load_state に object の確かめを足す: 呼ぶ側が scripts・hooks で 60 か所を超え、object でない値を別の理由（「object でない」）で扱う読み手もあるので、影響を確かめる範囲が Issue を大きく超える

## Decision
1 を選ぶ。R1・R2 は 2 か所の受け口の 1 行を求め、R3 は今の読めない形と object の値で挙動を変えないことを求める。読んだ直後に ValueError にすれば、今の受け口がそのまま 1 行にする。

- 直し方: 局所の継ぎ足し
- 退けた: 要らなくする（object でない state.json を知らせずに traceback で落とすと、どの記録を直せばよいかが分からない）
- 退けた: 入力の約束を変える（load_state に object の確かめを足すのは選択肢 2 で、60 か所を超える呼ぶ側の挙動を変える）
- 退けた: 設計を変える（読み手ごとの受け口は #389・#404 で決めた形で、2 か所の traceback のために読む層を作り直しても、目的の「1 行で知らせる」には近づかない）
- 価値観で退けた: 2（YAGNI。Issue が名指ししない 60 か所の挙動を一緒に変える）

## Consequences
- object でない state.json も、2 か所でほかの読めない state.json と同じ 1 行になる
- 同じ形のほかの読み手は残りうる（T3 で洗い出す）
