# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_round_cap.py::test_review_names_the_cap_and_the_block_command_at_the_fourth_high_round_across_requirements::test_rounds_without_high_are_not_counted_toward_the_cap と cmd: base 423a9fc の写しでは 4 巡目に上限の文が無く落ち、tip 07402ec では通った（evidence/R1.txt） |
| R2 | pass | plugins/spec-autopilot/tests/test_round_cap.py::test_dispatch_and_check_refuse_at_the_cap_and_dispatch_passes_with_three_high_rounds と cmd: base では dispatch の rc が 0 で落ち、tip では通った。dispatch と check から round_cap_errors を外す変異でそれぞれ落ちた（evidence/R2.txt） |
| R3 | pass | plugins/spec-autopilot/tests/test_round_cap.py::test_approve_by_advisor_is_refused_at_the_cap_and_names_the_human_reply::test_human_approval_after_the_cap_returns_to_building_and_the_count_starts_from_zero と cmd: base では --by-advisor が通って落ち、tip では通った。human_errors の上限の判定を外す変異で落ちた（evidence/R3.txt） |
| R4 | pass | cmd: commands/autopilot.md:111 の C の 5 に、check --stage pr の後の PR 作成コマンドの直前に PRE_PR_REVIEW_SKIP=autopilot を置く文があり、C の 5 の PR と after-pr.md の 6（3 の後続の PR も 6 と同じ道）の両方を名指ししている（evidence/R4.txt） |
