# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_agree_section_is_a_stage_file_and_the_router_keeps_only_the_heading_and_the_read_line と cmd: 604addf の commands/autopilot.md の 31-50 行と b-agree.md の 3 行目以降を diff して差が無く、b-agree.md は 19236 バイトで 24,000 以下、振り分け役の「## B. 合意」の下は「`references/stages/b-agree.md` を読む。」の 1 行だけ、map.md の hr-3 の 17 行の行き先が旧版の同じ行と一致する（evidence/R1.txt） |
| R2 | pass | plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_watch_py_names_the_stage_file_that_holds_the_overnight_premise・plugins/spec-autopilot/tests/test_autopilot.py::test_session_start_names_the_advisor_procedure_doc_that_autopilot_md_points_at と cmd: 回帰テストで 643 passed、watch.py:5 が references/stages/b-agree.md の夜通しの前提を名指しし、b-agree.md:20 にその項目がある（evidence/R2.txt） |
