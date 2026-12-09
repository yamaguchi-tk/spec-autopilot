# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2]
  - メモ: base で落ちることを確かめてから commit する
- [x] T2: 根本の原因を直す [R1, R2]
  - メモ: 否定された仮説から足したコードは戻す
  - メモ: 包み方は session.recorded_specs と同じ（OSError・ValueError〔JSONDecodeError・UnicodeDecodeError を含む〕はそのまま上げ、ほかを `ValueError(...) from e`）。今の UnicodeDecodeError の包みは、この形に入るので消してよい（Stop hook の文は why で元の型名を出す）。NOTE の型名は session.type_name を import して使う
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R2]
  - メモ: goals.json の読み手は goal.recorded_goals だけ（scripts と hooks を grep。呼ぶのは add_goal と stop.goal_demand）なので、同じ直しを当てる別の箇所は無い。ほかのファイルの json.loads を (OSError, ValueError) だけで受ける読み手（別の記録）は #407 の範囲の外
