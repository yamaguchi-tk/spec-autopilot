# ADR: 承認の起点は中身のハッシュだけで決め、門のコードを repo の保護 path に載せる

- 日付: 2026-11-29
- 状態: Accepted
- spec: docs/specs/2026-11-29-approval-hash-origin

## Context
consent.origin は、中身のハッシュが同じでも mtime が記録と違い本文全体も同じなら「A→B→A に戻した」とみなして mtime を起点にする。git switch・merge で mtime だけが変わった spec でも OK を求め直す。lint の記録は最後に lint を通した中身 1 つだけなので、lint(A)→lint(B)→A に戻すのはハッシュだけでも見分けられる。mtime で守っていたのは「lint を通さずに見せた B に OK をもらい A に戻す」だけで、手順（B の 3）に反する。

## 選択肢
1. 起点はハッシュだけで決め、記録を sha256 と at にする。前の版の記録も受ける
2. 記録に mtime を残し、checkout の前後で mtime を戻す: 戻す処理をすべての checkout の経路に入れる必要があり、git の外の道具でも壊れる
3. 記録の欄は 4 つのまま、origin の条件だけを変える: 読まない欄が残り、記録の形と使い方が食い違う
- 価値観で退けた: 記録に lint の履歴を全部残して A→B→A' まで見分ける（守れるのは手順違反の場合だけで、記録の形と分岐が増える。YAGNI・KISS）

## Decision
1 を選ぶ。保護 path は、この repo の設定に門のコードを載せる（既定の一覧は利用する repo の分なので変えない）。

- 直し方: 入力の約束を変える
- 退けた: 要らなくする（承認の門を外すと、中身の違う spec を承認する事故を防げない。今の仕組みは mtime だけの変更でも起点を動かすので、直さないと届かない）

## Consequences
- checkout・merge で mtime だけが変わった spec は OK を求め直さない
- lint を通さずに見せた B に OK をもらって A に戻すと、approve が通る（手順違反の場合）
- この repo で、門のコードに触れる直しは軽量フローで回らない（CLAUDE.md の 3 段目と同じ）
