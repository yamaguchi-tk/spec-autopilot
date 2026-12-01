# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_autopilot.py::test_session_start_points_to_the_ask_plainly_section_outside_any_spec・::test_session_start_points_to_the_ask_plainly_section_next_to_a_building_spec・::test_session_start_points_to_the_ask_plainly_section_when_the_hook_cannot_read_the_state と cmd: 本物の session_start.py を spec の無い場所（startup・clear）、自走中の spec のある worktree（resume・compact）、壊れた stdin、別の場所に写した plugin から起動し、6 回とも additionalContext に問いの書き方の 1 文があった（evidence/R1.txt） |
| R2 | pass | plugins/spec-autopilot/tests/test_autopilot.py::test_session_start_points_to_the_ask_plainly_section_outside_any_spec と cmd: hook の出力のパスと見出しでファイルを開き、「## 問いの書き方」の節に 1.〜5. の項があった。写しの hook は写しの中の commands/spec.md を指した（evidence/R2.txt） |
| R3 | pass | cmd: git diff dde8a22..ff46a38 -U0 -- commands/spec.md が - 1 行・+ 1 行で、前置きの末尾に 1 文を足しただけだった（evidence/R3.txt） |
