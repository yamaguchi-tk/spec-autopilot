# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|

| R1 | pass | cmd: `grep -c "計測では\|事例では" plugins/spec-autopilot/commands/autopilot.md` → 0。ADR の「## 経緯」は 12 項目で、どれも頭に元の段と項の名前があり、文は旧版 c519a042 の手順書と一字一句同じ（evidence/R1.txt） |
| R2 | pass | plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_referenced_files_exist・::test_cli_messages_point_to_existing_command_sections・plugins/spec-autopilot/tests/test_goal_command.py::test_goal_procedure_invocations_parse_with_the_real_argparse と cmd: 旧版との差分で規則の文が消えた 21 行のどれにも map.md の行があり、行き先の path:行 を Read して判定のコードを指すことを確かめた。回帰テスト 639 passed（evidence/R2.txt。4 巡目で origin/main の merge 後に、行き先の path:行 86 件が merge 前と同じ文を指すことを確かめた） |
| R3 | pass | cmd: map.md の表は 46 行（見出し 2・T1 の 12・T2 の 32）、どの行も列は 4 つ、行き先の列が空の行は 0 件（evidence/R3.txt） |
