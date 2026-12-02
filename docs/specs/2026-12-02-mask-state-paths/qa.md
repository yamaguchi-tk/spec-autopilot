# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_mask_state_paths.py::test_block_masks_the_repo_and_home_paths_in_reason_and_evidence::test_block_masks_the_repo_and_home_paths_in_no_rollback と cmd: cmd_block の evidence の伏せを外す変異（.autopilot-qa/mut-R1-1.patch）で、テストが assert で落ちた（1 failed）。戻した後の git status は空 |
| R2 | pass | plugins/spec-autopilot/tests/test_mask_state_paths.py::test_qa_masks_the_evidence_path_and_a_second_run_is_already_recorded と cmd: cmd_qa の shown を str(f) に戻す変異（mut-R2-1）で、[repo]・[home] の 2 本とも assert で落ちた。戻した後の git status は空 |
| R3 | pass | plugins/spec-autopilot/tests/test_mask_state_paths.py::test_rolled_back_masks_evidence_and_reason_and_refuses_the_same_evidence_again と cmd: cmd_rolled_back の evidence の伏せを外す変異（mut-R3-1）で、[repo]・[home] の 2 本とも assert で落ちた。戻した後の git status は空 |
| R4 | pass | plugins/spec-autopilot/tests/test_mask_state_paths.py::test_wait_masks_the_repo_and_home_paths_in_reason::test_fail_masks_the_repo_and_home_paths_in_evidence と cmd: cmd_wait の reason の伏せを外す変異（mut-R4-1）で、テストが assert で落ちた。戻した後の git status は空 |
| R5 | pass | plugins/spec-autopilot/tests/test_mask_state_paths.py::test_park_masks_op_and_reason_and_a_second_park_of_the_same_op_is_already_recorded::test_merged_rollback_masks_the_repo_and_home_paths_in_reason と cmd: cmd_park の op の伏せを外す変異（mut-R5-1）で、テストが assert で落ちた。戻した後の git status は空 |
| R6 | pass | cmd: git grep -n "state.json は commit されるので" -- plugins/spec-autopilot は 0 件（rc=1）。test_lineup.py:687 は「利用する repo では、追ったままの state.json が commit されうる」になっている |
