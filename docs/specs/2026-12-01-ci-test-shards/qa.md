# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_shard.py::test_shard_2_of_3_keeps_only_every_third_test_starting_at_index_1::test_no_shard_env_or_empty_env_collects_every_test と cmd: test_ci_workflow.py を 2/3 で収集すると無いときの 8 本のうち [1::3] の 3 本だけが残り、無いときと空のときは 8 本が残り、`-n 2` で実際に回すと 3 passed だった（evidence/R1.txt） |
| R2 | pass | plugins/spec-autopilot/tests/test_shard.py::test_malformed_shard_value_stops_with_usage_error_and_runs_no_test と cmd: abc・0/4・5/4・1/0・1/x・-1/4・1/4/2・2/-4・1.5/4 を `-n auto` で起動すると、どれも rc=4 で、値と `<i>/<n>` が出て、passed も INTERNALERROR も出なかった。変異（`1 <= i` を `0 <= i` にする）を当てると落ち、戻した（evidence/R2.txt） |
| R3 | pass | plugins/spec-autopilot/tests/test_shard.py::test_four_shards_together_collect_every_test_exactly_once と cmd: 全量の収集が 3011 本、1/4〜4/4 が 753・753・753・752 本で和 3011・重なり 0、4 本を `-n auto` で実際に回すと 753+753+753+752 passed・rc=0 で計 3011 だった。変異（最後の 1 本を黙って落とす）を当てると落ち、戻した（evidence/R3.txt） |
