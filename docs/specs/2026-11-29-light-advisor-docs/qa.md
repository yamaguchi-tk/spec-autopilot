# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_light.py::test_m_approve_passes_with_both_advisor_records_and_records_the_advisor_mark::test_m_approve_refuses_when_the_checker_ran_before_the_advisor::test_m_approve_refuses_a_qa_write_target_and_shows_the_row::test_m_approve_refuses_an_unconfirmed_premise_and_shows_the_row と cmd: commands/autopilot.md の冒頭・L の冒頭・L の 2・L の 5 を読み、S と相談役 2 段が通した M を受ける文、照合役 → fable-advisor → advice-checker → approve の順、断る 2 つの条件と B の 4 で人に示す文が light.py の m_errors と大きさの判定に合った（evidence/R1.txt） |
| R2 | pass | plugins/spec-autopilot/tests/test_autopilot.py::test_session_start_advisor_rule_runs_the_first_stage_advisor_in_the_five_scenes_only と cmd: hooks/session_start.py を SessionStart の payload で動かし、場面の数 5 が B の 3 の「5 つの場面」と一致した（evidence/R2.txt） |
| R3 | pass | plugins/spec-autopilot/tests/test_light.py::test_block_and_status_of_a_light_approved_spec_show_the_advisor_reapproval::test_light_block_reapproved_by_advisor_keeps_the_light_mark と cmd: block の後の承認し直しの段落から、軽量フローの spec を外す文が消えていた（evidence/R3.txt） |
| R4 | pass | cmd: plugin の README の軽量フローの節に M を相談役 2 段で受ける文があり、相談役の節は「5 つだけ」で hook の出力の 5 つと一致し、表の fable-advisor の行にも軽量フローの M の承認があった（evidence/R4.txt） |
| R5 | pass | cmd: opus-advisor.md と fable-advisor.md の description の場面の括弧を取り出し、文字列が一致した（evidence/R5.txt） |
