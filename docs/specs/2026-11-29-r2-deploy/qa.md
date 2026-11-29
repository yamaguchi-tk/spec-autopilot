# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | cmd: <refactor-metrics の skill> の measure.py を tip で回した → production 51→9・scope_lint 39→2・scope_errors 25→6、deploy.py の関数はどれも 20 以下（最大は deploy_view の 17）、抜き出した関数は 10 以下・引数 5 以下（evidence/R1.txt） |
| R2 | pass | cmd: 同じ道具を --base d4dd700 で回した → 悪化 0、改善 3、「移しただけ」と出ない、deploy.py は LCOM4 5・fan-out 2・fan-in 9 で LCOM4 は変わらず、輪 0（evidence/R2.txt） |
| R3 | pass | plugins/spec-autopilot/tests/test_deploy_equivalence.py::test_scope_errors_raises_keyerror_at_for_a_smoke_without_at_in_every_deploy_branch::test_scope_errors_with_a_smoke_that_has_at_returns_the_pre_split_value::test_scope_errors_returns_what_it_returned_before_the_split::test_production_returns_what_it_returned_before_the_split::test_scope_lint_returns_what_it_returned_before_the_split と cmd: 回帰テストと test_deploy_equivalence.py が 1026 passed、テストの差分で消した行は 0。d4dd700 と tip の deploy.py を並べて import し、production 2339 件・scope_lint 1530 件・scope_errors 1641 件で戻り値と例外の型・文が全部一致した（1 巡目の high の at の無い smoke の 2 件を含む）（evidence/R3.txt。CI の全量はマージ前に確かめる） |
