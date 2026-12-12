# ADR: Stop hook と SessionStart は、git が追跡している state.json を読まない

- 日付: 2026-12-12
- 状態: Accepted
- spec: docs/specs/2026-12-12-skip-tracked-state

## Context
0.2.0 の Stop hook は、承認済みで今の HEAD の check の記録が無い spec が 1 本でもあると、何回目の停止でも block を返す。0.2.0 へ更新した後、業務の repo の main に追跡されて残っていた旧版の state.json を読み、その repo のどの checkout でも turn が終わらなくなった。0.2.0 では state.json は git に入れない約束（setup が info/exclude に書く）。

## 選択肢
1. 続行中（stop_hook_active）は放す弁を戻し、setup で追跡を外す: 失うもの: 自走の止めが turn ごとに 1 回に弱まる。ほかの hook の止めと区別できない。追跡外しがほかの checkout の記録を消す
2. 追跡している state.json を読まない: 得るもの: 止めの強さと setup はそのまま。失うもの: 0.2.0 の記録を誤って commit すると、その spec を hook が見ない（出口の check と merge は守る）
3. 旧版の state.json の形を読み分ける: 失うもの: 旧版の形を読む分岐が増える

## Decision
2 を選ぶ。

- 直し方: 入力の約束を変える
- 理由: 追跡された state.json は約束の外の記録で、どの checkout の進行中の spec でもない。約束どおりに読むだけで、観測した失敗が止まる
- 退けた: 要らなくする（Stop hook を外す。自走で check を打たずに終える回が戻る）
- 価値観で退けた: 旧版の形を読み分ける後方互換（利用者の CLAUDE.md の「複雑度を増やす互換レイヤーは足さない」）
