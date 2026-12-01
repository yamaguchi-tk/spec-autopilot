# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1]
  - メモ: base で落ちることを確かめてから commit する
- [x] T2: 根本の原因を直す [R1]
  - メモ: 否定された仮説から足したコードは戻す
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1]
  - メモ: 同じ種類の箇所を洗い出した。直した: lint --goal --queue は approve --goal --queue が goal.refuse_mix で断るのに通っていた（lint も refuse_mix を呼ぶ）。当てない: light.py の approve（--goal の無い別の門で、phase・ADR・依る spec の検査を持つ）・lineup.py の着手の lint・check の ADR（承認の後の門で、--goal の承認に関わらない）
