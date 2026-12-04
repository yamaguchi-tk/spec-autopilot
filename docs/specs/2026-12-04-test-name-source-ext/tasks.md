# タスク

- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3]
  - メモ: base で落ちることを確かめてから commit する
- [x] T2: 根本の原因を直す [R1, R2, R3]
  - メモ: 否定された仮説から足したコードは戻す
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1]
  - メモ: 当てる先は無い。テストの形を決める正規表現は stages.py の TEST_PATH だけで、読むのは is_code（stages.py:207 only_tests_and_docs・autopilot.py:262・overnight.py:651・657）だけ。scripts・hooks・agents・references・README を `TEST_PATH`・`tftest`・`_test`・`.spec.`・`テストの形` で探し、ほかに同じ判定を持つ箇所は無かった。test_*.sh など一覧に無いものはコードに数える側に倒れ、非目標どおり
