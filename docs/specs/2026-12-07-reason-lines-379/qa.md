# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | cmd: 一時の git repo（.autopilot-qa/r1-repo）で本物の `autopilot.py init qa-r1` を回し、できた spec.md の QA の方向性の注釈に `unverified の承認` と `（相談役が読む）` があり、`承認で人に示す` が 0 件だった（evidence/R1.txt） |
| R2 | pass | plugins/spec-autopilot/tests/test_context_budget.py::test_every_document_is_within_its_limit・plugins/spec-autopilot/tests/test_ladder_equivalence.py::test_report_lines_match_the_original と cmd: state.json の regression（9868e58b3ca05c831ec76c1661835bac223ba4fa）を tip と照合して回帰テストを省いた（exit 0・passed 242）。3 本の agent の `承認:` の行は sort -u で 1 種類になり、どれも `` `- unverified の承認:`・`- 代役の理由:` の理由を確かめられないとき…`否` `` を含んだ。字数は 7771/7771・7020/7020・7018/7018 で、context-budget.json は base から変わっていない（evidence/R2.txt） |
| R3 | pass | cmd: `git grep -n "承認のときは先頭に示す" -- plugins/` は 0 件（exit 1）、`grep -c "人に示すなら先頭に置く" iac.md` は 1、字数は 2599/2599 で上限のまま（evidence/R3.txt） |
