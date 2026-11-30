# ADR: scripts の出し直しは、持ち主から名前で import し、使わない import を消して 0 件にする

- 日付: 2026-11-30
- 状態: Accepted
- spec: docs/specs/2026-11-30-r4-reexports-zero

## Context
親の spec の R4 は、下の層に出した名前を autopilot.py 経由で使い続ける出し直しを、最後の子で 0 件と判定すると決めた。前の子は light・lineup・overnight・watch の分を直し、ファイルごとのテストを足した。残りは said.py の transcript_lines の 1 か所と、autopilot.py が使わずに import している stages の 4 つの名前で、scripts の全部を見るテストは無い。watch.py と hooks の stop.py は、autopilot・deploy のモジュールごとを引数で渡している。前の子の ADR は、この形を後の子で直すと書いた。

## 選択肢
1. said.py を持ち主から名前で import し、使わない import を消し、scripts の全部のファイルを読むテストを 1 つ足す
2. 1 に加えて、watch.py と stop.py のモジュールごとを渡す引数もこの子で直す: 親の R4 が禁じるのは輪をモジュールごとの引数に替えて道具に見えなくする形で、autopilot.py は watch・stop を import しないので輪は無い。stop.py は Stop hook の時間の上限の中で autopilot を関数の中で import して失敗を扱うために渡しており、直すと hooks とそのテストの呼び出しの形が変わる
3. hooks の `autopilot.load_state` なども向け直す: 親の spec の非目標の hooks/ に当たり、autopilot.py が自分でも使う名前なので出し直しではない
- 価値観で退けた: 出し直しの名前を autopilot.py に定義し直して数えなくする（同じ名前の定義が 2 か所になり、親の R4 の目的と逆向き）

## Decision
1 を選ぶ。前の子の ADR が後の子で直すと書いたモジュールごとを渡す形は、親の R4 に当たらないので直さない（YAGNI）。

- 直し方: 設計を変える
- 退けた: 要らなくする（said.py は transcript をこれからも読む。消せない）
- 退けた: 入力の約束を変える（transcript の形を変えても、said.py が transcript_lines に依ることは変わらない）

## Consequences
- scripts の出し直しは 0 件になり、増えたら tests/test_import_layers.py が落とす
- watch.py と stop.py がモジュールごとを渡す形は残る
