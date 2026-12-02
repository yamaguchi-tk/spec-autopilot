# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_referenced_files_exist と cmd: 旧版（1c3c40a）の autopilot.md 23-69 行と prepare-a.md 3-49 行を diff して差が無く、prepare-a.md は 20157 バイト、振り分け役の 23-30 行は 2 つの見出しと「`references/stages/prepare-a.md` を読む。」の行だけ、map.md の hr-2 の 23 行の行き先が旧版の同じ行と一致する（evidence/R1.txt） |
| R2 | pass | plugins/spec-autopilot/tests/test_goal_command.py::test_goal_procedure_invocations_parse_with_the_real_argparse・plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_referenced_files_exist と cmd: 回帰テストで 640 passed、templates/spec.md:56 と references/small-prototype.md:3 が references/stages/prepare-a.md を名指しし、commands/autopilot.md を含まない（evidence/R2.txt） |
