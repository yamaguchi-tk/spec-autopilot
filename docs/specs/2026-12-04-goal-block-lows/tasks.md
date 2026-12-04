# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3, R5]
  - メモ: base で落ちることを確かめてから commit する
- [x] T2: 根本の原因を直す [R1, R2, R3]
  - メモ: 否定された仮説から足したコードは戻す。state.py に入口の共通の関数を置き、4 つの CLI の main から通す
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R2]
  - メモ: dir を取る CLI は autopilot.py・overnight.py・light.py・lineup.py の 4 つだけ（argparse を持つ scripts を grep で確かめた）。全部 state.enter を通した。hooks・watch.py などは spec のディレクトリを引数に取らないので当てない
- [x] T4: ADR の Consequences の文を直す [R4]
- [x] T5: 全量のテストを回す [R6]
