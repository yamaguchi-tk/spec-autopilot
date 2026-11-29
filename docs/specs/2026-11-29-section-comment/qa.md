# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_stages.py::test_lint_reports_a_missing_method_section_when_a_comment_opened_in_the_how_section_wraps_it と cmd: 一時 repo で、作り方の中で開いたコメントが要件と作り方を包む spec に CLI lint を回し、base は lint: OK rc=0、tip は「## 要件と作り方」の節が無い ERROR で rc=1 だった（evidence/R1.txt） |
| R2 | pass | plugins/spec-autopilot/tests/test_stages.py::test_lint_reads_only_the_real_method_table_when_a_commented_copy_of_the_heading_comes_first と cmd: 一時 repo で、本物の節の前にコメントの写しを置いた spec に CLI lint を回し、base は「節が 2 つある」と R9 の ERROR で rc=1、tip は lint: OK rc=0 だった（evidence/R2.txt） |
| R3 | pass | plugins/spec-autopilot/tests/test_main_progress.py::test_a_commented_copy_of_the_how_heading_in_the_purpose_does_not_take_the_place_of_the_real_section_in_the_approval・::test_a_commented_copy_with_the_same_body_as_the_real_how_section_does_not_stay_in_the_approval_hash と cmd: 一時 repo で、目的にコメントの写しの `## 作り方` を置いた spec を承認し、本物の作り方だけを直して CLI check を回した。写しが別の本文のとき base は「承認の後に変わった」の ERROR で rc=1、tip は check: OK。写しの本文が承認のときの本物と同じときも tip は check: OK だった（evidence/R3.txt） |
