# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2]
  - メモ: await.json の started_at を起動より 5 秒後にした場合と、ps を遅らせた偽の ps で timer を数える場合を、hook のテストにする。base で落ちることを確かめてから commit する
- [x] T2: 根本の原因を直す [R1, R2]
  - メモ: hooks/stop.py の awaiting は起動が started_at + WINDOW_SEC 以下なら合うとし、wait_state は ps を読んだ後の時刻を _sleeping に渡す。否定された仮説から足したコードは戻す
- [x] T3: 時間に依るテストを、固定した時刻と CPU 時間で確かめる形に直す [R3, R4]
  - メモ: test_overnight の予算のテストは budget_view の時刻を monkeypatch で固定する。test_autopilot の timer のテストは sleep を起こした直後に timer の記録を作り直す。test_qa_evidence の時限は check の呼び出しにだけかけ、worst lines は子プロセスの CPU 時間で測る（手本は test_check_uses_under_one_cpu_second_on_the_worst_task_lines）
- [x] T4: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R3]
  - メモ: WINDOW_SEC で時刻を前後で比べる箇所と、壁時計の小さな幅で比べるテストを探す。watch.py の alive・awaiting は spec の影響範囲のメモの理由で変えない
  - メモ: 結果: WINDOW_SEC の前後の比べは stop.py の awaiting と _sleeping だけで、直した。壁時計の小さな幅のテストは、同じ型（in-process の処理時間・子プロセスの hook の時間）の test_anomalies・test_stages・test_stop_bounds・test_agent_gate を CPU 時間（process_time・子プロセスの rusage）に替えた。test_after_done・test_runlog の差は固定した時刻から求める値の丸めの幅で、負荷で伸びないので変えない。test_overnight の handoff の 15 秒・20 秒は上限 2〜3 秒に対して余裕が大きいので変えない
- [x] T5: awaiting の起動の時刻を、ps を読んだ後に取った時刻で求める（評価役の high） [R1]
  - メモ: hooks/stop.py の awaiting は now を ps を読む前に取るので、ps が遅れた秒数だけ起動が早く見え、記録より 5 秒後に起動したプロセス（pid の再利用）を数えてしまう。wait_state と同じく、now を渡されていないときは ps を読んだ後の time.time() で起動を求める（期限の比べは今の now のまま）。processes が時刻を進めるテストを、test_wait_state_counts_a_live_sleep_when_reading_ps_takes_4_seconds と同じ形で足し、先に落ちることを確かめる
