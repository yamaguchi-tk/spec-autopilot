# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2]
  - メモ: base で落ちることを確かめてから commit する。test_lineup.py の test_queue_refuses_a_small_spec_that_depends_on_another の隣に、lint --queue の R1（S で rc 1・文が出る）と R2（M で文が出ない）のテストを足す
- [x] T2: 根本の原因を直す [R1, R2]
  - メモ: 依る spec の S の検査を queue_lint から lint へ移す（初回の合意の phase のときだけ）。否定された仮説から足したコードは戻す
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1]
  - メモ: 同じ検査（依る spec の S）を持つ箇所は queue_lint だけだった。lineup.py・light.py・approve は lint を呼ぶので、移した検査がそのまま当たる。--goal は consent.refusals が既に断る（今のまま）
