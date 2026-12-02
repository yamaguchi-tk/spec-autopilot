# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_ladder.py::test_every_rung_has_an_agent_with_the_declared_model_and_the_same_body と cmd: tip の評価役 3 本の本文を、一時の repo と state.json を入れて claude -p で回した。通る記録（autopilot-reviewer、opus）では回帰テストを回さず、証拠に「cmd: state.json の regression（<sha>）を tip と照合して回帰テストを省いた」と書いた。sha が違う記録（xhigh）と passed が 0 の記録（fable）では、自分で `pytest tests/test_calc.py -q` を回した。.autopilot-qa/check.py は、3 本の本文が同じであること、省く条件の 6 つの欄・足したテスト／旧い値のテスト／変異のテストを回す文・実装役の報告を使わない文があることを確かめて R1 pass。回帰テストは 58 passed（証拠: evidence/R1.txt） |
