# タスク

- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3]
  - メモ: base で落ちることを確かめてから commit する
- [x] T2: 根本の原因を直す [R1, R2, R3]
  - メモ: 否定された仮説から足したコードは戻す
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1]
  - メモ: 洗い出し（scripts・hooks・agents・commands・references を `tests?`・`__tests__`・`tests/` で grep）。ファイルの置き場でテストを決める箇所は stages.py の TEST_PATH だけで、ほかは文書の文言か別の用途の変数名。当てない箇所は無い（light_rules は非目標）
