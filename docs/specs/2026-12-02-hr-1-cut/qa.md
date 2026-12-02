# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | cmd: `grep -c "計測では\|事例では" plugins/spec-autopilot/commands/autopilot.md` → 0。ADR の「## 経緯」は 12 項目で、文は旧版 c519a042 の手順書と一字一句同じ（evidence/R1.txt） |
| R2 | fail | cmd: map.md の T2 の 32 行の path:行 を全部 Read。30 行は判定のコード、map.md:56・:65 の 2 行は module の docstring だけを指す |
| R3 | pass | cmd: map.md の表は 46 行（見出し 2・T1 の 12・T2 の 32）、行き先の列が空の行は 0 件（evidence/R3.txt） |
