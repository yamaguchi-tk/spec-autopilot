# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | cmd: base（387ecf22）の return.md の「人に戻るとき」だけを読んで書いた 1 通は question_demand に押し返された（問いの種類・背景・推奨の 3 行が欠ける）。tip の節だけを読んで書いた 1 通は None になり、その 3 行を箇条（`- 問いの種類:`）にしたものは押し返された（evidence/R1.txt） |
| R2 | pass | plugins/spec-autopilot/tests/test_context_budget.py::test_every_document_is_within_its_limit と cmd: 回帰テストのコマンドを回して 116 passed（tip 12197716。evidence/R2.txt） |
