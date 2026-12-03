# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3, R4]
  - メモ: base で落ちることを確かめてから commit する。tests/test_goal_block.py に、一時の git repo で親・子の spec.md の無いブランチへ切り替えた後の子の承認・Stop hook・`CLI goal` と、no_rollback の block・wait の spec の Stop hook を書く
- [x] T2: 根本の原因を直す [R1, R2, R3, R4]
  - メモ: 否定された仮説から足したコードは戻す。goal.record に reqs、cmd_approve の子の道で子の state.json に parent、parent_facts・cover・last_sibling_queued_at は spec.md が無いときだけ記録を使う、remaining の no_rollback、goal_demand の wait
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R2]
  - メモ: goal.parent_lines を spec.md から読むほかの箇所（autopilot.py:533、goal.py の handoff_lines）を確かめる
- [x] T4: 手順書の目的の spec の項の (4) と c-after-done.md の範囲の終点を直し、字数の上限を合わせる [R5, R6, R7]
  - メモ: (4) に足す文では resume・承認し直しを `CLI ...` の code span にしない（test_goal_command.py が番号で読む）
