# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_heard.py::test_approve_by_advisor_counts_a_grant_quoted_from_this_sessions_human_prompt・::test_approve_by_advisor_counts_a_grant_quoted_from_the_named_parent_session・::test_first_errors_takes_a_function_and_drops_only_the_kinds_it_passes |
| R2 | fail | 入力: このセッションの origin が human の行で、原文が bash-stdout の中にだけある（人が `!cat spec.md` で spec を表示した形）。期待: 人の返事を求める ERROR。実際: approved |
| R3 | pass | plugins/spec-autopilot/tests/test_heard.py::test_approve_by_advisor_counts_a_grant_quoted_from_this_sessions_human_prompt・::test_approve_by_advisor_counts_a_grant_quoted_from_the_named_parent_session |
| R4 | fail | 入力: 名指しした親の transcript に origin を含む壊れた行 1 本。期待: said.py と同じく読み飛ばした数を出す。実際: パスだけを出し、数を捨てた |
