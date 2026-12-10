# タスク

- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3, R4, R5]
  - メモ: base で落ちることを確かめてから commit する。マージを積んで CI の待ちの記録だけがある形と、マージを記録した形の両方を入れる
- [x] T2: 根本の原因を直す（merged と await --kind ci が PR の head のブランチを記録し、check は今のブランチが違うときだけ記録した PR の head で判定する。check は gh を呼ばない） [R1, R2, R3, R4, R5, R6]
  - メモ: 否定された仮説から足したコードは戻す
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R2]
  - メモ: 洗い出し（HEAD と記録を比べる箇所の grep）。check の 2 判定（review_rules.sha_errors・deploy._merge_confirmed）に当てた。ready（overnight.py:652）は元から PR の head と比べる。review_gate・handoff の after_close_errors・agent_gate は spec の非目標、building.py:48（タスクの tip の記録）は今の HEAD を記録するだけで比べない、のでそのまま
- [x] T4: CI で落ちた test_overnight_equivalence.py の await_ci の場面（gh の引数に headRefName を足したため、偽の gh の答えの鍵 `pr view 5 --json headRefOid` に当たらない）を直す [R6]
  - メモ: CI の run 48476258984 の shard 1・3・4。落ちたのは test_overnight_returns_what_it_returned_before_the_split の await_ci_* の場面
