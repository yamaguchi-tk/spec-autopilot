# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_lineup.py::test_lint_queue_gives_the_night_notes_when_the_specs_ahead_push_the_end_past_an_hour::test_lint_without_queue_gives_no_night_notes_for_the_same_third_spec と cmd: commands/autopilot.md の B の 3（82 行）と 5（87 行）に、`CLI lint <dir> --queue` を付ける文があることを grep で確かめた |
| R2 | fail | cmd: 軽量フローの spec を block の後に大きさ L に直すと、approve --by-advisor は人の返事が要ると ERROR を返すのに、status は approve --by-advisor の承認し直しを案内する（reply_needed が reapproval_errors を見ない。.autopilot-qa/test_qa.py -k R2x が 1 failed） |
| R3 | pass | plugins/spec-autopilot/tests/test_autopilot.py::test_rework_output_says_which_section_may_be_fixed_and_which_not::test_check_error_after_spec_md_changed_says_which_section_may_be_fixed_and_which_not |
| R4 | pass | plugins/spec-autopilot/tests/test_rootcause.py::test_rework_with_a_missing_rejected_line_and_a_requirement_sentence_line_prints_both_and_records_nothing と cmd: 足りない行 1 つと、要件の文で退けた行 2 つ（R1・R2）を持つ ADR で rework を打ち、exit 1 で記録されず、park のコマンドが R1・R2 の 2 本出ることを確かめた。変異 mut-R4-3（足りない行の分岐から park を外す）では、証拠のテストが assert で落ちた |
