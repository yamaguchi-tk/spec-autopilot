# タスク

- [ ] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1]
  - メモ: base で落ちることを確かめてから commit する。plugins/spec-autopilot/tests/test_goal_carried_lows.py に、QUESTION_KINDS を 4 つの値に差し替えて問いの形が足りない返事を question_demand に通し、押し返しの文に「3 つの種類」が無く、4 つの値が出ることを見るテストを足す。押し返しの文の「問わずに進」は test_question_shape.py:100 が要るので残す。文書の語を見るテストは足さない
- [ ] T2: 値の数を外す [R1, R2]
  - メモ: hooks/stop.py:530 の押し返しの文を「問いの種類（…）のどれにも当たらない問いなら、問わずに進める。」に、stop.py:13 の docstring の「（3 つのどれか）」を「（QUESTION_KINDS のどれか）」に、hooks/session_start.py:55 と commands/spec.md:37 の「3 つの種類に当たらない問いは」を「どの種類にも当たらない問いは」にする
- [ ] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R2]
