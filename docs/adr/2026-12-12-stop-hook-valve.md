# ADR: Stop hook は同じ turn の 2 回目の停止では放す

- 日付: 2026-12-12
- 状態: Accepted
- spec: docs/specs/2026-12-12-stop-hook-valve

## Context
0.2.0 の Stop hook は、承認済みで今の HEAD の check の記録が無い spec が 1 本でもあると、何回目の停止でも block を返す（判定が出なかったときだけ、続行中は放す）。0.2.0 へ更新した後、業務の repo の main に追跡されて残っていた古い state.json（phase が building の 5 本）を読み、その repo のどの checkout でも turn が終わらなくなった。0.1.56 の Stop hook は、続行中（stop_hook_active が true）はその spec を放していた。0.2.0 の setup は info/exclude に書くだけで、追跡中のファイルには効かない。

## 選択肢
1. 続行中は放す（弁を戻す）: 得るもの: 原因によらず人を閉じ込めない。分岐は 1 つ。失うもの: 自走の止めが各 turn で 1 回になる
2. 旧版の state.json を読み分けて飛ばす: 失うもの: 壊れた記録・放置した spec など別の原因では閉じ込めが残る。旧版の形を読む分岐が増える

## Decision
1 を選び、setup に追跡を外す手順を足す。

- 直し方: 入力の約束を変える
- 理由: 閉じ込めは記録の中身によらず起きうるので、hook の側で 1 回に限るのが原因を問わず効く。出口は check と merge が守る
- 退けた: 要らなくする（Stop hook を外す。自走で check を打たずに終える回が戻る）
- 価値観で退けた: 旧版の state.json を読み分ける後方互換（利用者の CLAUDE.md の「複雑度を増やす互換レイヤーは足さない」。人の発言でも採らない）
