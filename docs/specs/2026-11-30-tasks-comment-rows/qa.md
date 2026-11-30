# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | fail | 入力: tasks.md が `<!--`・`- [x] T1: 例 [R1, R2]`・`--> 例の終わり`・`- [ ] T1: 規則 [R1, R2]` の 4 行で handoff --task T1。期待: rc 1 で止まる。実際: rc 0 で通る（行の途中で開くか閉じる複数行のコメントを外さない） |
| R2 | fail | 入力: tasks.md・qa.md で、行の途中で開くか閉じる複数行のコメントの中に T9 や結果の行がある。期待: task_rows に T9 が無く、_qa_rows は {R1: fail}。実際: T9 を数え、_qa_rows は {R1: pass, R2: pass} |
| R3 | pass | plugins/spec-autopilot/tests/test_tasks_comment_rows.py::test_tasks_md_comment_rows_are_read_as_before::test_qa_md_row_with_a_trailing_one_line_comment_is_not_a_result_row::test_handoff_stops_when_a_one_line_comment_is_glued_to_a_checked_example_before_the_task・plugins/spec-autopilot/tests/test_overnight.py::test_the_morning_report_still_reads_a_row_after_a_one_line_comment_in_qa_md::test_the_morning_report_reads_a_fail_row_in_qa_md_without_a_comment と cmd: base の overnight.py・morning.py を差し込んだ木と tip の両方で通った。コメントの無いものと 1 行のコメントだけのもの（tasks.md 98 本・qa.md 96 本）で checked_tasks・task_rows・_qa_rows を base と tip で比べ、違いは 0 本。回帰テストは 215 passed（evidence/R3.txt） |
