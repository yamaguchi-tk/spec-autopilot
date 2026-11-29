# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | cmd: 着手の commit f0c8ca4 と tip e9c87e5 で <refactor-metrics の skill> の measure.py を回し、ladder.py の cmd_setup が 28 → 6、report_lines が 25 → 9、ladder.py で 20 を超える関数が 2 → 0 本（最大は write_spec 14）、scripts 全体では 15 → 13 本になったことを確かめた（evidence/R1.txt） |
| R2 | pass | cmd: measure.py --base f0c8ca4 が終了コード 0・悪化（0）・改善 2（report_lines・cmd_setup）を出し、「移しただけ」の行が無く、ladder.py の fan_out 1→1・fan_in 4→4・lcom4 4→4・cycles []→[]・params の最大 4 であることを確かめた（evidence/R2.txt） |
| R3 | pass | plugins/spec-autopilot/tests/test_ladder_equivalence.py::test_report_lines_match_the_original・::test_cmd_setup_matches_the_original・::test_report_lines_pin_the_shape・::test_cmd_setup_pins_the_session_swap_lines・plugins/spec-autopilot/tests/test_ladder.py・plugins/spec-autopilot/tests/test_ladder_setup.py と cmd: テストの全量 2043 件が通り、ladder_before.py と f0c8ca4 の ladder.py の差が先頭のコメント 1 行だけで、テストの差分に `-` 行（削除・緩和）が無く、report_lines に乱数の入力 5000 件を渡して今の ladder.py と前の写しの戻り値・例外の型が全部一致した（evidence/R3.txt） |
