# ADR: 入口の light・lineup・overnight は、下の層の名前をモジュールの import で持ち主から使う

- 日付: 2026-11-29
- 状態: Accepted
- spec: docs/specs/2026-11-29-reexports-entries

## Context
前の子で、autopilot.py の補助を state・stages・out・session・building に出したが、light.py・lineup.py・overnight.py は、それらを `ap.<名前>`・`autopilot.<名前>` で使い続けている。親の spec の R4 は、この出し直しを最後に 0 件にすると決めた。overnight.py は morning から report を名前で import していて、out の report と名前が重なる。

## 選択肢
1. `<持ち主のモジュール>.<名前>` に書き換え、持ち主を `import <モジュール>` で import する。写しで測ると悪化 0、fan-out は light.py 6・lineup.py 10・overnight.py 10
2. `from <モジュール> import <名前>` で名前を import する: overnight.py の report が morning の report と重なり、片方を別名にすることになる
3. 1 ファイルずつ子を分ける: 3 ファイルとも同じ書き換えで、合わせても M に収まる
- 価値観で退けた: autopilot.py に名前を定義し直して出し直しでなくする（同じ名前の定義が 2 か所になり、親の R4 の目的と逆向き）

## Decision
1 を選ぶ。autopilot.py に定義のある名前の呼び出しは変えない。

- 直し方: 設計を変える
- 退けた: 要らなくする（入口は state の読み書きや spec の読み取りをこれからも使う。消せない）
- 退けた: 入力の約束を変える（state.json や spec の形を変えても、入口が下の層の名前に依ることは変わらない）

## Consequences
- light.py・lineup.py・overnight.py の出し直しは 0 件になる
- lineup.py・overnight.py の fan-out は 10 で、警告の目安ちょうど。次にこの 2 つへ import を足す子は、同じ子で 1 つ減らすか、分ける
