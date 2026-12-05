# タスク

- [x] T1: 問いの種類を 1 つずつ通すテストの parametrize を QUESTION_KINDS から組む [R1]
  - メモ: 作業ツリーに承認の前の試作（plugins/spec-autopilot/tests/test_question_shape.py の差分）がある。QUESTION_KINDS に値を 1 つ足した stop.py で、base では足した値のテストが集まらず、試作では集まることを確かめてから commit する。テストの名前は test_stop_accepts_each_of_the_question_kinds
- [x] T2: 押し返し側の parametrize の id から数 three を外す [R1]
  - メモ: 評価役の low（同じファイルの tests/test_question_shape.py:106 の id `kind_outside_the_three`）。id を `kind_outside_the_question_kinds` にする。回帰テストを回してから commit する
