# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_lineup.py::test_lint_queue_errors_for_a_small_spec_that_depends_on_another・::test_approve_queue_gives_the_dependent_small_error_once・::test_queue_refuses_a_small_spec_that_depends_on_another と cmd: 一時の git repo（.autopilot-qa/work）で a を approve --queue し、b を依る spec: a・大きさ S で作って本物の autopilot.py を回した。base は lint --queue が rc 0「lint: OK」、tip は rc 1 で R1 の文を出した。approve --queue は base・tip とも rc 1 で、文は 1 回だけだった（evidence/R1.txt。cmd: state.json の regression（2cec4695）を tip と照合して回帰テストを省いた） |
| R2 | pass | plugins/spec-autopilot/tests/test_lineup.py::test_lint_queue_does_not_give_the_dependent_small_error_for_a_medium_spec と cmd: 同じ repo で b を大きさ M・依る spec: a に書き換えて lint --queue を回した。base・tip とも rc 0「lint: OK」で、R1 の文は出なかった（evidence/R2.txt。cmd: state.json の regression（2cec4695）を tip と照合して回帰テストを省いた） |
