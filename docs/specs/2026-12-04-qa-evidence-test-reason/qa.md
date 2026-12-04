# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_overnight.py::test_qa_refuses_evidence_from_before_the_deploy と cmd: state.json の regression（611037bbb979e4e0bca3a40daadb521f75fa5ad4）を tip と照合して回帰テストを省いた。このテストと test_merge_qa.py を回して 12 passed。テストは終了コードの 1 と、stderr の「最後に終わったデプロイの待ち」をそのまま期待値にしている（証拠は evidence/R1.txt） |
| R2 | pass | plugins/spec-autopilot/tests/test_overnight.py::test_qa_refuses_evidence_from_before_the_deploy と cmd: overnight.py:737 の時刻の比べを外す変異（.autopilot-qa/mut-R2-1.patch）を当てた。変異の前は 1 passed で、変異の後は qa が returncode=0 で受けて assert (0 == 1) で落ちた。変異は git apply -R で戻し、git status は空だった（証拠は evidence/R2.txt） |
