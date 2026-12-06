# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [ ] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2]
  - メモ: await.json の started_at を起動より 5 秒後にした場合と、ps を遅らせた偽の ps で timer を数える場合を、hook のテストにする。base で落ちることを確かめてから commit する
- [ ] T2: 根本の原因を直す [R1, R2]
  - メモ: hooks/stop.py の awaiting は起動が started_at + WINDOW_SEC 以下なら合うとし、wait_state は ps を読んだ後の時刻を _sleeping に渡す。否定された仮説から足したコードは戻す
- [ ] T3: 時間に依るテストを、固定した時刻と CPU 時間で確かめる形に直す [R3, R4]
  - メモ: test_overnight の予算のテストは budget_view の時刻を monkeypatch で固定する。test_autopilot の timer のテストは sleep を起こした直後に timer の記録を作り直す。test_qa_evidence の時限は check の呼び出しにだけかけ、worst lines は子プロセスの CPU 時間で測る（手本は test_check_uses_under_one_cpu_second_on_the_worst_task_lines）
- [ ] T4: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R3]
  - メモ: WINDOW_SEC で時刻を前後で比べる箇所と、壁時計の小さな幅で比べるテストを探す。watch.py の alive・awaiting は spec の影響範囲のメモの理由で変えない
