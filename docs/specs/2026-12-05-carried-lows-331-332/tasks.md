# タスク

- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R4, R5, R6]
  - メモ: base で落ちることを確かめてから commit する。テストは plugins/spec-autopilot/tests/test_goal_carried_lows.py に置く（R5 は test_spec_autopilot_wiring.py:126 の探す文を「それ以外の迷いは、SessionStart の相談役の規則で決める。」に合わせ、「人に問わず」が無いことも見る。R4 は test_goal_satisfied.py の門のテストで ERROR の文を見る）
- [x] T2: 根本の原因を直す [R1, R2, R4, R5]
  - メモ: 否定された仮説から足したコードは戻す。R1 は goal.remaining の at を goal_at(g) or 0.0 にする。R2 は goal.record を goal.cmd と同じく spec のディレクトリの flock の中で読み・書きする。R4 は門の ERROR を、門で読んだ goal.at と今の goal.at が違う（門の後に approve --goal が書き換えたか、門の時点で読めなかった）の形の文にする。R5 は return.md:24 の「人に問わず、」を外す（字数の上限は変えない）
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R2]
- [x] T4: goal.at が読めない親の子の否を child_errors が 0 時から数えて断ることと、goal が親を done にしたときの runs.jsonl の done の行の active_min を goal.at から数えることを、直接確かめるテストを足す [R3]
- [x] T5: stop.QUESTION_KINDS と、return.md・commands/spec.md の問いの書き方の 7・hooks/session_start.py の相談役の規則に写した問いの種類の値が、同じ値・同じ順であることを突き合わせるテストを足す（値は stop.py から読み、文書に値を書き写さない） [R6]
