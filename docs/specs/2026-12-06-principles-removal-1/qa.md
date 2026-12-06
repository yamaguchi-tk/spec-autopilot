# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | cmd: base（638a1b28）の asking.md の「## (c) の例外: 守りの側に強めるだけの直し」の節と、references/c-exception.md の同じ節を取り出して文字列で比べ、一致した。本文の差分は 0（evidence/R1.txt） |
| R2 | pass | plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_session_start_points_to_c_exception_file_with_the_c_exception::test_c_build_and_readme_point_to_the_file_the_hook_points_to と cmd: SessionStart の hook を起動して出力の additionalContext から (c) の例外のパスを取り出した。c-build.md 5 行目と README 43 行目のパスとあわせて 3 か所とも references/c-exception.md を指し、ファイルは実在し、base と同じ節を持つ。state.json の regression（95356033f313e839e00fc5fc295b4145503b1aad）を tip と照合し、回帰テストは回さなかった（evidence/R2.txt） |
