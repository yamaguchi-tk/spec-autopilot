# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [ ] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3, R4, R5]
  - メモ: base で落ちることを確かめてから commit する。R1 は hooks/stop.py に停止の入力を渡すテスト（test_lineup_missing_state.py の Stop hook のテストの形）、R2 は CLI の 5 つを 3 形で回すテスト
- [ ] T2: 根本の原因を直す [R1, R2, R3, R4, R5]
  - メモ: 否定された仮説から足したコードは戻す。load_state を直してから 4 か所の写しを外す（写しを外す commit は挙動を変えない別の commit にする）
- [ ] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R2, R3, R4, R5]
  - メモ: scripts・hooks で、load_state の結果に isinstance(…, dict) を当てている箇所をほかにも探し、load_state が確かめるので要らなくなるものを外す
