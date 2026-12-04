# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_stale_waiting.py::test_approving_a_blocked_dependency_again_clears_the_waiting_on_of_the_spec_waiting_for_it::test_approve_by_advisor_clears_the_waiting_on_of_the_spec_waiting_for_the_dependency::test_clearing_does_not_stop_the_approval_but_says_so_when_lineup_after_json_cannot_be_read::test_clearing_says_so_when_the_state_json_of_the_later_spec_cannot_be_read_and_goes_on_to_the_others（評価役の再実行のコマンドを回し直して R1 pass 2 件・15 passed。対の記録が読めないときは承認を止めずに NOTE で知らせる） |
| R2 | pass | plugins/spec-autopilot/tests/test_stale_waiting.py::test_resume_of_an_outside_block_clears_the_waiting_on_of_the_spec_waiting_for_the_dependency（clear_waits_on(d) を外す変異 mut-R1-1 で assert で落ちた） |
| R3 | pass | plugins/spec-autopilot/tests/test_stale_waiting.py::test_approving_a_blocked_dependency_again_clears_the_waiting_on_of_the_spec_waiting_for_it::test_resume_of_an_outside_block_clears_the_waiting_on_of_the_spec_waiting_for_the_dependency（`v == str(d.resolve())` の条件を外す変異 mut-R3-2 で 6 failed） |
| R4 | pass | cmd: wc -l と grep -l "pairs_file()" と .autopilot-qa/check.py の ast の計測で base と tip を比べた → autopilot.py 1511→1481、pairs_file() を呼ぶファイル 2→1（after.py だけ）、after.py 33→55、waits.py 35、移した 2 関数の分岐 6→6 |
| R5 | pass | cmd: python3 -m pytest plugins/spec-autopilot/tests/ -q -n auto を tip で回した → 3534 passed。リファクタの commit 9dd0e05b のテストの差分は test_import_layers.py の 4 行だけ（remember の置き場の 2 行と、ADR の人の決定による 23→24）。ほかの既存テストの差分は無い |
