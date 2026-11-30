# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_import_layers.py::test_no_script_uses_a_name_autopilot_imported_from_the_lower_modules と cmd: このテストを着手の commit（037b2ef）の scripts に当てると said.py の transcript_lines で落ち、tip（1710cbe）では通る。`grep -rnE '\b(ap|autopilot)\.(transcript_lines|BUDGET|COMMENT|REQ|SESSION_ID)\b' plugins/spec-autopilot/scripts` は 0 件（evidence/R1.txt） |
| R2 | pass | plugins/spec-autopilot/tests/test_import_layers.py::test_every_name_autopilot_imports_from_scripts_modules_is_used_in_autopilot と cmd: 同じテストを 037b2ef の autopilot.py に当てると BUDGET・COMMENT・REQ・SESSION_ID の 4 つで落ち、tip では通る（evidence/R2.txt） |
| R3 | pass | cmd: measure.py を `--base 037b2ef` で回し、悪化 0・改善 0、「移しただけ」と出ない。cycles は []、said.py は fan_out 2・lcom4 1、autopilot.py は fan_out 20・lcom4 9（前と同じ）（evidence/R3.txt） |
| R4 | pass | plugins/spec-autopilot/tests/test_said.py::test_writes_only_origin_human_prompts_verbatim_in_order_outside_the_repo::test_prints_reason_and_rc0_for_a_transcript_without_origin_such_as_headless と cmd: テストの全量が 2696 passed（b9fc6d2。1710cbe はコメントだけの差で回帰テスト 677 passed）。テストの差分は COMMENT の取り先 1 行で期待は変えていない。037b2ef と tip の said.py を 8 つの筋書きに一時の SPEC_AUTOPILOT_HOME で回し、rc・stdout・stderr・書いたファイルが同じ（evidence/R4.txt。CI の全量はマージ前に確かめる） |
