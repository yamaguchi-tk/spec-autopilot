# ADR: transcript.py の anomalies は、行の種類ごとの処理を小さい関数に抜き出して複雑度を下げる

- 日付: 2026-11-29
- 状態: Accepted
- spec: docs/specs/2026-11-29-r2-transcript

## Context
transcript.py の anomalies（53）は、親の R2 の上限 20 を超える。anomalies は、done の朝の報告と Stop hook が、承認の後の異常（空の turn の block・裏で走った agent・承認後に人へ問い・待ちの poll）を数える関数で、1 本のループの中で 7 つの局所変数を状態として持つ。

## 選択肢
1. 中身を変えずに、行の種類（assistant・tool の結果・人）ごとの処理を小さい関数に抜き出し、状態は 1 つの dict にまとめて渡す
2. 状態をクラスにして、行の種類ごとのメソッドにする: transcript.py に初めてクラスが入り、書き方が既存の関数と違う。dict で足りる
3. 抜き出さずに早期 return と continue だけで下げる: 分岐の数そのものは減らず、20 以下に届かない
- 価値観で退けた: 異常の型を減らして複雑度を下げる（親の非目標の「挙動を変えること」に当たり、朝の報告の件数が変わる）

## Decision
1 を選ぶ。抜き出した関数は transcript.py の中に置き、新しいモジュールは作らない。

- 直し方: 設計を変える
- 退けた: 要らなくする（done の朝の報告と Stop hook が件数を読む。消せない）
- 退けた: 入力の約束を変える（transcript の形は Claude Code が決め、こちらでは変えられない）

## Consequences
- anomalies の複雑度は 20 以下になる
- transcript.py の関数の数が増える。LCOM4 は、抜き出した関数が anomalies から呼ばれるので上がらない見込みで、評価役が測る
