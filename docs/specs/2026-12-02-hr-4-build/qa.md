# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_build_section_is_two_stage_files_and_the_router_keeps_only_the_heading_and_the_read_line・::test_cli_messages_point_to_existing_command_sections・::test_referenced_files_exist と cmd: 旧版 0754470 の commands/autopilot.md の 35-57 行・58-74 行を c-build.md・c-after-done.md の 3 行目以降と diff し、違いは節の末尾の区切りの空行だけ、c-build.md は 23412 バイト・c-after-done.md は 4053 バイトで 24,000 以下、振り分け役の C の見出しの下は「読む」の 1 行だけ、map.md の hr-4 の 38 行の行き先が旧版の同じ文を指す（evidence/R1.txt） |
| R2 | pass | plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_after_pr_and_dead_end_name_the_stage_file_that_holds_c と cmd: 回帰テストで 679 passed（test_rootcause.py・test_playbooks.py を足した）、after-pr.md:3・25 と dead-end.md:9 が references/stages/c-build.md の C の 5・C の 3 を指す（evidence/R2.txt） |
