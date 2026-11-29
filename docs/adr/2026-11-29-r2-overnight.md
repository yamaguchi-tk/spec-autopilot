# ADR: overnight.py の複雑度の高い 5 本は、条件の塊の抽出と分岐の表で下げる

- 日付: 2026-11-29
- 状態: Accepted
- spec: docs/specs/2026-11-29-r2-overnight

## Context
overnight.py の cmd_await（41）・launch_errors（25）・cmd_handoff（25）・impl_name（24）・cmd_rolled_back（22）は、親の R2 の上限 20 を超える。5 本は夜の間の自走の門（CI・デプロイの待ち、実装役の起動の照合、handoff、段の選び、戻しの記録）で、判定を変えると、事実と違う報告や定義と違う model の実装を通す道を開きうる。

## 選択肢
1. 中身を変えずに、条件の塊を overnight.py の中の小さい関数に抜き出し、結果から終了コード・文を引く分岐を表（dict）にする
2. 5 本を新しいモジュール（待ち・照合など）に移す: overnight.py の fan-out が増え、親の R4 の層の決めごとと照らし直しが要る。複雑度を下げるのに移す必要は無い
3. 5 本を別の子に分ける: 5 本とも overnight.py の中で、合わせても M に収まる
- 価値観で退けた: 判定を単純にして複雑度を下げる（親の非目標の「挙動を変えること」に当たり、自走の門を弱める）

## Decision
1 を選ぶ。抜き出した関数は overnight.py の中に置き、新しいモジュールは作らない。前の子（deploy.py・transcript.py）と同じ形にする。

- 直し方: 設計を変える
- 退けた: 要らなくする（5 本とも /autopilot の手順と hook が打つ CLI の門で、消せない）
- 退けた: 入力の約束を変える（state.json と spec の形を変えると、既存の spec が読めなくなる）

## Consequences
- overnight.py の 5 本の複雑度は 20 以下になる
- overnight.py の関数の数が増える。LCOM4 は、抜き出した関数が元の関数から呼ばれるので上がらない見込みで、評価役が測る
- cmd_await の同値の確かめは、gh・時刻・sleep を差し替えて回す（実物の gh を打たない）
