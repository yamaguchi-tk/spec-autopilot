# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [ ] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3, R4, R5, R6]
  - メモ: base で落ちることを確かめてから commit する。load_state の単体テスト（3 形で ValueError、文に「state.json が object でない」）を test_lineup_missing_state.py の並びに足す。R1 は hooks/stop.py に停止の入力を渡すテスト（test_lineup_missing_state.py の Stop hook のテストの形）、R2 は CLI の 5 つを 3 形で回すテスト、R6 は hook 3 つを 3 形で回すテスト
- [ ] T2: 根本の原因を直す [R1, R2, R3, R4, R5, R6]
  - メモ: 否定された仮説から足したコードは戻す。commit の順: (a) load_state に確かめを足す、(b) 写し 4 か所と load_object を外し goal.py の 7 か所を load_state に戻す（挙動を変えない）。load_state と read_specs の docstring も直す
- [ ] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R2, R3, R4, R5, R6]
  - メモ: scripts・hooks で、load_state の結果に isinstance(…, dict) を当てている箇所をほかにも探して外す。state.json を json.loads で直に読む箇所は、stats.line・agent_gate.problem・consent.record のほかにもあれば、2 本目の spec の材料としてファイルと行を最後の報告に並べる
