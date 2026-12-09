# ADR: デプロイの確かめの lint は、workflow のファイル名を受け、2 つ以上のファイルに当たる表示名を止める

- 日付: 2026-12-09
- 状態: Accepted
- spec: docs/specs/2026-12-09-deploy-check-file-373

## Context
PR 390 で、`overnight.py await --kind deploy` は、`- デプロイの確かめ:` に `.yml`/`.yaml` で終わる名前（ファイル名かパス）を書くと、その workflow の ID で run を照らすようになった。表示名（`name:` の値）で書くと gh の workflowName で照らすので、表示名の同じ別のファイルの run も成功に数える（Issue #373）。一方、承認の lint（deploy.py の deploy_check_lint）は、名前を表示名の集合とだけ比べ、ファイル名を ERROR にして表示名へ誘導する（Issue #374）。そのため、1 つの workflow に決まるファイル名の照合に届かず、lint が勧める表示名は #373 の形に当たる。

## 選択肢
1. lint で、`.github/workflows` のファイル名（とそのパス）を受け、2 つ以上のファイルに当たる表示名を ERROR にする。案内はファイル名を勧める: 承認の前に 1 か所で止まり、await は今の照合のまま
2. 1 に加えて、await でも表示名が 2 つ以上のファイルに当たるとき待たずに止める: 承認の後に workflow が増えた場合も止まるが、await に gh workflow list の読み直しと分岐が増える
3. 表示名を禁じ、ファイル名だけを受ける: 1 つに決まる表示名で書いた今の spec が lint で止まる

## Decision
1 を選ぶ。

- 直し方: 入力の約束を変える
- 退けた: 要らなくする（lint の名前の検査を外すと、2 つ以上のファイルに当たる表示名を承認の前に止められず、2026-11-26 の事例〔合わない名前で承認し、記録できなかった〕にも戻る）
- 価値観で退けた: 2（CLAUDE.md の原則「観測した失敗があるときだけ足す」。承認の後に workflow が増えて表示名が重なった事例は無い）
- 価値観で退けた: 3（1 つに決まる表示名の spec を止める理由が無く、承認し直しを人に増やす）

## Consequences
- `- デプロイの確かめ: apply.yaml` や `.github/workflows/apply.yaml` は lint を通り、await は ID で 1 つの workflow を照らす
- 表示名が 2 つ以上のファイルに当たる spec は承認の前に止まり、ファイル名で書き直す
- 承認の後に workflow のファイルが増えて表示名が重なった場合は、今までどおり await が両方の run を数える
- lint の誤りの文が変わるので、前の実装の出力を固定した tests/test_deploy_equivalence.py の期待値を直す
