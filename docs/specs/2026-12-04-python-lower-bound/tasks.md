# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2]
  - メモ: base で落ちることを確かめてから commit する。tests/test_ci_workflow.py に、3.9 の job が scripts と hooks を compileall に渡すことと、README の下限がその job の python-version と同じことを確かめるテストを足す
- [x] T2: 根本の原因を直す [R1, R2]
  - メモ: 否定された仮説から足したコードは戻す。test.yml に 3.9 の compile の job を足し、README の前提と制限に下限を書く
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1]
  - メモ: Python の版を書いている文書（README・CLAUDE.md）を探し、下限と食い違う記述が無いかを見る
