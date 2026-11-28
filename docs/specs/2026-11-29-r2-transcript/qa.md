# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | cmd: <refactor-metrics の skill> の measure.py を --base 419e6a7 で回した → tip の anomalies の ccn は 53→11、transcript.py の関数 15 本はどれも 20 以下（次に高いのは _human の 10）、抜き出した関数の引数は 4 以下（evidence/R1.txt） |
| R2 | pass | cmd: 同じ道具を --base 419e6a7 で回した → 悪化 0、改善 2（anomalies の ccn 53→11・nloc 67→19）、moved_only=false、transcript.py は LCOM4 2・fan-out 0・fan-in 2、輪 0（evidence/R2.txt） |
| R3 | pass | plugins/spec-autopilot/tests/test_anomalies.py::test_cli_counts_three_empty_blocks_in_a_row_once::test_stop_hook_notifies_a_new_anomaly_without_changing_the_block::test_anomalies_stops_at_done_and_returns_the_counts_so_far::test_anomalies_raises_overdue_once_the_deadline_has_passed・plugins/spec-autopilot/tests/test_stop_bounds.py::test_anomalies_raises_when_the_budget_has_passed と cmd: 回帰テスト 4 ファイルが 155 passed。テストの差分で消えた行は import の 1 行だけ。419e6a7 と tip の transcript.py を並べて import し、筋書き 30 件・乱数の 4000 件・手元の transcript 300 本（since 無しと有り）で戻り値と例外の型・文言が全部一致した。所要時間は前 52.50 秒・後 50.28 秒（600 回の合計）（evidence/R3.txt。CI の全量はマージ前に確かめる） |
