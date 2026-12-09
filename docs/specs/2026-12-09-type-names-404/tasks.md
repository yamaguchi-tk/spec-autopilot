# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3, R4, R5, R6]
  - メモ: base で落ちることを確かめてから commit する
  - メモ: R1 は、依る spec がこのセッションの記録にある形（依る spec が queued のまま、後の spec を approve --queue）で組み、NOTE まで届くことを base で先に確かめる（依る spec が done で記録から外れた形では approve --queue が断る。tests/test_lineup_missing_state.py:269-281）。R4・R5 は関数を直に呼ぶ（相談役の注意 2）
- [x] T2: 根本の原因を直す [R1, R2, R3, R4, R5, R6]
  - メモ: 否定された仮説から足したコードは戻す
  - メモ: agent_gate.py は関数の中で why を局所変数に使うので、`from state import why` ではなく `import state` と `state.why(e)` で書く（相談役の注意 1。spec の影響範囲のメモと違う形を選んだ）
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R2, R3, R4, R5, R6]
  - メモ: 変えるファイルの中の候補は agent_gate.py:128（review_gate の例外）と advisor_approval.py:181。consent.py・stats.py の json.loads の直読みは #410 の側
- [x] T4: R4・R5 を入口から通すテストを足す（評価役の high 2・3） [R4, R5]
  - メモ: R4 は advisor_approval.reply_verdict か launches を monkeypatch して、その中で state.json を深い入れ子に書き換え、autopilot.main に approve --by-advisor を渡して stdout の ERROR を確かめる。R5 は agent_gate.review_gate_of を monkeypatch して (None,) を返した直後に state.json を深い入れ子に書き換え、agent_gate.decide に評価役の payload を渡して、通すこと（None）と stderr の 1 行を確かめる。直す前の版（origin/main）の scripts で落ちることを確かめてから commit する
