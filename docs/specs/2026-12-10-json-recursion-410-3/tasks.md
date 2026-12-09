# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [ ] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3, R4]
  - メモ: 関数を直に呼ぶテストに加え、入口（Stop hook・見回り・status・check・wait_state）から通すテストを足す。入口のテストは、同じ入口の壊れた入力の出力と比べる（既存の補助 test_batch_wait_readers.py の hook_reason・watch_reason、test_autopilot.py の load_stop・transcript・launched・timer・alive を使ってよい）。base で R1〜R3 が落ちることを確かめてから commit する（R4 は base でも通る）。深い入れ子は `'[' * 200000`。commit のメッセージに Issue を閉じる形（fix・closes の直後に #410）を書かない。`#410 の 3 本目` のように書く
- [ ] T2: 根本の原因を直す [R1, R2, R3, R4]
  - メモ: 3 か所の json.loads を stages.loads に替えるだけ。受け口は変えない
- [ ] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R2, R3, R4]
  - メモ: deploy.py に json.loads を直に呼ぶ箇所が残らないことを git grep で確かめる。stop.py の 373・683 行は `except Exception` で受けているので当てない
