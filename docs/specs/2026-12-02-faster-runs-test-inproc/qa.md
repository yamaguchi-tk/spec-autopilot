# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_lineup.py::test_entry_next_starts_the_first_queued_spec_as_a_command・::test_entry_next_reads_the_session_from_CLAUDE_CODE_SESSION_ID・::test_entry_next_exits_with_1_while_a_spec_is_building_as_a_command・::test_entry_hold_sets_a_review_wait_aside_as_a_command・::test_entry_hold_without_pr_exits_with_2_and_names_the_option_on_stderr・::test_line_in_process_returns_the_same_code_and_output_as_the_command・::test_line_in_process_leaves_cwd_and_environment_as_they_were と cmd: line_subprocess で next を呼ぶテスト 4 本・hold を呼ぶテスト 2 本を確かめ、base の 77 本のテスト関数は本文が変わらず残る。回帰の 6 ファイルを -n 0 で続けて回して 216 passed（evidence/R1.txt） |
| R2 | pass | cmd: base の写しと tip で test_lineup.py を -n auto で続けて回し、104 件 39.17s が 115 件 20.78s に減った。実装役の測りは 69.94s→25.01s、全量 419.29s→396.86s（evidence/R2.txt） |
