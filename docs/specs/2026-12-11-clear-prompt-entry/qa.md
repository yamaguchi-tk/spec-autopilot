# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_heard.py::test_approve_by_advisor_counts_a_grant_quoted_from_this_sessions_human_prompt・::test_approve_by_advisor_counts_a_grant_quoted_from_the_named_parent_session・::test_quote_is_in_sentences_when_both_ends_fall_on_sentence_breaks |
| R2 | pass | plugins/spec-autopilot/tests/test_heard.py::test_approve_by_advisor_still_asks_the_human_when_the_quote_is_not_in_a_human_prompt・::test_approve_by_advisor_asks_the_human_when_the_quote_is_not_a_whole_sentence_of_a_human_prompt |
| R3 | pass | plugins/spec-autopilot/tests/test_heard.py::test_approve_by_advisor_counts_a_grant_quoted_from_this_sessions_human_prompt・::test_approve_by_advisor_counts_a_grant_quoted_from_the_named_parent_session・::test_first_errors_does_not_call_heard_for_a_kind_that_has_no_error |
| R4 | pass | plugins/spec-autopilot/tests/test_heard.py::test_heard_cli_writes_the_named_parents_human_prompts_outside_the_repo・::test_heard_cli_reports_the_broken_rows_it_skipped・::test_heard_cli_reports_the_error_type_when_the_transcript_cannot_be_read |
