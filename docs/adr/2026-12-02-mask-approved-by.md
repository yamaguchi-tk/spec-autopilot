# ADR: 承認の要約（approved_by）も、書く前に stages.masked を通す

- 日付: 2026-12-02
- 状態: Accepted
- spec: docs/specs/2026-12-02-mask-approved-by

## Context
#250 の直し（PR 253）で、state.json に CLI の引数の自由文を書く入口は `stages.masked` を通すようになった。承認の要約だけは残っている。`autopilot.py approve` の `--by` と `light.py approve` の `--source` は、渡した文を印（相談役・軽量フロー）の後ろにそのまま付けて `approved_by`（と `--goal` の `goal.by`）に書く（#254）。`state.approver_line` は `approved_by` の頭の印で承認者を見分ける。

## 選択肢
1. `autopilot.py` の cmd_approve と `light.py` の cmd_approve で、渡された要約（`a.by`・`a.source`）を `stages.masked(d, …)` で伏せてから、印を前に付けて `by` を作る
2. `building.begin`・`enqueue`・`goal.record` の書く側でそれぞれ伏せる: 書く口が 3 つに増え、`lineup.py next` が state.json から読んだ伏せ済みの `approved_by` をもう一度伏せる
- 価値観で退けた: 承認の要約にパスを書かないよう手順で頼む（機械で守れず、同じ漏れが残る）

## Decision
1 を選ぶ。印は伏せる文の外に置くので、`approver_line` の見分けは変わらない。

- 直し方: 局所の継ぎ足し
- 退けた: 要らなくする（印だけを残して要約の本文を書かなければ漏れないが、main は相談役の承認し直しと目的の spec の子の承認で、approved_by の本文を朝の報告に書き、人がそれを読んで承認を読み直す〔commands/autopilot.md の「人に戻るとき」の 5、A の 3 の目的の spec の (6)〕。本文が無いと、何を承認したかを人が読み直せない）
- 退けた: 入力の約束を変える（`--by` にパスを受けないと決めても、人の返事の要約に何が入るかは機械で決められない）
- 退けた: 設計を変える（state.save_state で全部の文字列を伏せる案は、PR 253 の ADR〔docs/adr/2026-12-02-mask-state-paths.md〕の選択肢 2 と同じ理由で退ける）

## Consequences
- 承認の要約の、repo の root・git の dir・ホームの下のパスは伏せられる。repo の外の /tmp などのパスは残る
- 前から state.json にある `approved_by` は書き直さない
