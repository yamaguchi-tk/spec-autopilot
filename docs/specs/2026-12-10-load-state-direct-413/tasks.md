# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3, R4, R5]
  - メモ: base で落ちることを確かめてから commit する（base で落ちるのは R1・R2・R3・R5 のテスト。R4 は base と tip で同じ挙動を求めるので base でも通る）。手本は tests/test_load_state_object_413.py の agent_gate のテスト。R2 には「名指しした 2 つの spec がどちらも読めないなら deny」のケースも足し、緩めすぎていないことを固定する。R5 のテストは「state.json を読む json.loads の行が 0」の形で書く（agent_gate.py は stdin の payload も json.loads で読むので、ファイルに json.loads が無いことは確かめない）。足す先は tests/test_load_state_object_413.py
- [x] T2: 根本の原因を直す [R1, R2, R3, R4, R5]
  - メモ: 否定された仮説から足したコードは戻す。problem と record の json.loads を load_state に替え、型名は why で出す
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R2, R3, R4, R5]
  - メモ: scripts・hooks で state.json を json.loads で直に読む箇所が、ほかに無いかを確かめる
