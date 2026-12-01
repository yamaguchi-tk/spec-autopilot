# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2]
  - メモ: base で落ちることを確かめてから commit する
- [x] T2: 根本の原因を直す [R1, R2]
  - メモ: 否定された仮説から足したコードは戻す
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R2]
  - メモ: 洗い出し。当てた先は T2 までの cmd_next・startable（demand 経由で Stop hook・watch.py）・status・morning の _waiting と notify・docstring・autopilot.md:87 で全部。当てない先: (1) 前の spec が待つ間の後ろの spec（C が B に、B が block の A に依る）は、B が queued で WAITING なので startable が false になり、既存の「依る spec が人を待つ間は飛ばす」で block にならない（理由は B にだけ出る）。(2) 着手の残りの block（承認の後の変更・lint・載せ替え・先端が読めない・記録が読めない・対の先が消えた）は spec が今のとおり block と決めた。(3) rebase は lineup.py の put_on にだけある（ほかの scripts・hooks に rebase・checkout は無い）。(4) 依る spec を再承認して building に戻ると、cmd_next が building の ERROR で先に返るため、後の spec の古い waiting_on は依る spec が終わって next が通るまで残る（status は「block」の理由を出し続ける。着手で消える）。表示だけで、着手と runs.jsonl には影響しないので直さない
