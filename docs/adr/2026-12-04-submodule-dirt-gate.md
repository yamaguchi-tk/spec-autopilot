# ADR: 載せ替えと回帰テストの snapshot で、submodule の中の作業ツリーの汚れを数えない

- 日付: 2026-12-04
- 状態: Accepted
- spec: docs/specs/2026-12-04-submodule-dirt-gate

## Context
PR #258 で、検査の git diff・status に `--ignore-submodules=none`（`carry.GATE_DIFF`）を付けた。作業ツリーを見る 2 か所（載せ替えの前の commit_spec_changes と、回帰テストの snapshot）では、submodule の中の未追跡のファイルや commit していない変更も ` M sub` として数える。前者は docs/specs の commit を見送って rebase を落とし（Issue #280）、後者は回帰テストの記録を黙って落とす（Issue #281）。一時 repo で、git の rebase は submodule の中の汚れでは落ちないことを確かめた。

## 選択肢
1. 2 か所の git に、用途に合う `--ignore-submodules` の値（`dirty`・`untracked`）を重ねる
2. block の文に submodule の案内を足す（Issue #280 の案の 2）
3. GATE_DIFF の値を `dirty` に変える

## Decision
1 を選ぶ。2 か所とも、数えている汚れが判定に要らない（rebase は落ちない・snapshot は未追跡を数えない約束）ので、数えるのをやめれば block も記録の欠けも起きない。

- 直し方: 入力の約束を変える
- メモ: 2 か所が読む git の出力から、判定に要らない submodule の中の汚れを外す
- 退けた: 要らなくする（commit_spec_changes と snapshot を外すと、docs/specs の commit と回帰テストの中身の確かめが要るので目的に届かない）
- 価値観で退けた: 2（止まる理由を残したまま文を足すだけで、仕組みを足す側。止める必要の無い block が残る）
- 価値観で退けた: 3（check の「commit していないコード」は submodule の中の新しいファイルを数える PR #258 の決定に反する）

## Consequences
submodule の中の汚れでは、載せ替えも回帰テストの記録も止まらない。check は今のまま中の汚れを止めるので、PR の前に片付ける必要は変わらない。大きさの数え方と軽量フローの保護 path は、多く数える側のまま残る。
