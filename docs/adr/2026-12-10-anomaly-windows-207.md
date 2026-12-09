# ADR: 異常の数え方の窓を spec ごとにし、記録を別の session id からも読み、コマンドの位置の sleep だけを数える

- 日付: 2026-12-10
- 状態: Accepted
- spec: docs/specs/2026-12-10-anomaly-windows-207

## Context
`autopilot.py anomalies` の件数が、done の後・2 本目の spec の壁打ち・別の session id にある agent の記録・引用符の中の sleep で数えすぎ、改善の根拠に使えない（#207）。

## 選択肢
1. CLI の窓を approve の出力ごとに開き、done・block のコマンドで閉じる。記録は同じ project の別の id からも探す。poll は引用符の中を消して判定する。裏で走った agent は spec-autopilot の agent だけを数える
2. 窓を state.json の approved_at と done・block の時刻で決める（Issue の案）: CLI は transcript しか受けず、spec のディレクトリ（worktree）は消えていることがある
3. CLI の `anomalies` を外す: Issue の分析はこの CLI で行っており、runs.jsonl には件数が無いので、代わりが無くなる

## Decision
1 を選ぶ。区切りは、切られうる出力ではなく、必ず残るコマンドの行で取る。失敗した done の後に done を回し直すと控えが上書きされるので、最後の done・block で閉じる。since を渡す数え方（Stop hook・done・block）は、数える時点で窓が終わっているので変えない。裏で走った agent は、前景を手順が決めている spec-autopilot の agent だけを数える（ほかの plugin の agent の起動の仕方は、その skill の手順が決める。pre-pr-review は独立レビューを裏で起動させる）。

- 直し方: 設計を変える
- 退けた: 要らなくする（3。分析の道具の代わりが無い）
- 退けた: 入力の約束を変える（2。CLI に spec のディレクトリを渡す約束にすると、worktree が消えた後の transcript を数えられない）
- 価値観で退けた: 裏の起動を求める agent の名前を並べて外すこと（KISS。ほかの plugin が agent を足すたびに名前の表を直すことになる）

## Consequences
- 引用符の中で回す本物の待ち（`bash -c "while …"`）は数えなくなる
- Stop hook が待つ agent を決める判定は、別の session id の記録を読まないまま残る（別の Issue）
