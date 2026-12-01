# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | cmd: python3 .autopilot-qa/check.py で commands/autopilot.md の C の 6 と done の後の節を読み、直前の文の種類で返事を分けること、推奨つきの問いへの「OK」「推奨で」を答えとして推奨で進むこと、報告への「OK」「推奨で」は相づちのままにすること、報告に頼まれていない作業の問いを付けないことの文がすべてあることを確かめた（evidence/R1.txt） |
| R2 | pass | plugins/spec-autopilot/tests/test_ladder.py::test_every_rung_has_an_agent_with_the_declared_model_and_the_same_body と cmd: python3 .autopilot-qa/check.py で評価役 3 本の変異の手順が「`git apply --check` → 印 → `git apply`」の順になっていることを確かめ、一時の repo で Issue 36 の形（見出し 5 行・本文 4 行）の patch が --check で rc=128（corrupt patch）になることを確かめた。直した後の手順では印が 0 個、直す前の手順では 1 個残った（evidence/R2.txt） |
| R3 | pass | cmd: python3 .autopilot-qa/check.py で C の 3 の文を確かめ、文のとおりの裁き方を一時の repo の 5 つの形に当てた。壊れた patch で差分なし→印を消して回し直し、差分のあるファイルの名指し→block、名指し 0 個→block、patch が無い→block、当たったまま→戻して回し直し、になった（evidence/R3.txt） |
