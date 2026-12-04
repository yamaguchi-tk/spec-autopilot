# タスク

- [ ] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R3]
  - メモ: base で落ちることを確かめてから commit する
- [ ] T2: 根本の原因を直す [R1, R2, R3, R4]
  - メモ: 否定された仮説から足したコードは戻す
- [ ] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R3]
  - メモ: review_rules.dirty_code・autopilot.diff_size・light_rules.changed は止める側に働くので当てない（spec の非目標）
