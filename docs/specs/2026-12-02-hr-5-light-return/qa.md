# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_return_and_light_sections_are_stage_files_and_the_router_keeps_only_the_headings_and_the_read_lines と cmd: 旧版 5ada9be の 39-47 行と 60-82 行を return.md の 3 行目以降と、48-58 行を light.md の 3 行目以降と diff して一致し、return.md は 9366 バイト・light.md は 5798 バイトで 24,000 以下、振り分け役の 3 つの見出しの下は読む先の 1 行だけ、map.md の hr-5 の 30 行の行き先が旧版の同じ文を指す（evidence/R1.txt） |
| R2 | pass | plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_light_py_and_readme_name_the_stage_file_that_holds_l・plugins/spec-autopilot/tests/test_advisor_approval.py::test_commands_autopilot_gives_the_two_stage_night_procedure_with_flags_the_cli_accepts と cmd: 回帰テストで 744 passed、scripts/light.py:12 と README.md:20 が references/stages/light.md を指す（evidence/R2.txt） |
