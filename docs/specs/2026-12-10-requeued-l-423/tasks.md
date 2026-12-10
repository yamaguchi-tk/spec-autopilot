# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: autopilot.py:601 の first_agreement を、phase が discovery か、phase が queued で `queued_from`（無ければ discovery）が discovery のときだけ真にする（1 行のまま。行末のコメントも新しい判定に合わせ、`queued_from` は queue に入れる前の phase と一言書く）。TDD で、test_goal.py:95-103 を手本に (a) phase=queued・queued_from=blocked・申告 L で SPLIT_L が出ない、(b) queued_from=discovery で出る、と、test_lineup.py に (c) block の後に `approve --queue` で承認し直した申告 L の spec が `lineup.py next` で building になる、(d) 壁打ちから `approve --queue` で入れた申告 L の spec は next で blocked になる、のテストを足す [R1, R2]
  - メモ: 相談役の推奨。`queued_from` に入るのは approve が受ける phase（discovery・blocked・done。consent.py:31）だけで、"queued" にはならない（advice-checker が確かめた）
