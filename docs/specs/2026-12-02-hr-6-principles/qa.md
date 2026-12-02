# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_asking_range_sentence_lives_only_in_asking_md_and_a2_and_return_point_to_it と cmd: `grep -c -F "(a) 答えを人しか持たない事実"` は references/stages の 6 本がどれも 0 件・asking.md が 1 件、旧版 5934010 の prepare-a.md:30 の文は asking.md に 1 字も違わずにあり、prepare-a.md:30 と return.md:24 は asking.md を指す（evidence/R1.txt） |
| R2 | pass | plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_no_confirmation_sentence_lives_only_in_no_waiting_md_and_c_build_points_to_it と cmd: `grep -c -F "ここからは人に確認しない"` は stages の 6 本がどれも 0 件・no-waiting.md が 1 件、c-build.md:5 は no-waiting.md を指し、段に固有の「人の返事を待たずに」「人の返事は待たない」の件数は旧版と同じ（evidence/R2.txt） |
| R3 | pass | plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_map_has_a_row_for_each_moved_hr6_sentence_with_an_existing_destination と cmd: map.md の hr-6 の 3 行は asking.md:5・no-waiting.md:5 を指し空の欄が無い、回帰テストで 654 passed（evidence/R3.txt） |
