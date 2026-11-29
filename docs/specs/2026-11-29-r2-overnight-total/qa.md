# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | cmd: tip の overnight.py を lizard で測り、55 関数・合計 336（342 以下。着手の 53f422db は 54 関数・360、88b9997 は 38 関数・342）、最大は after_close_errors の 19 で 20 を超える関数は 0 本（evidence/R1.txt） |
| R2 | pass | cmd: 指標の道具を --base 53f422db で回し、悪化 0・改善 5（cmd_handoff 18→14、cmd_ready 14→13、cmd_merged 14→13、cmd_qa 17→14、impl_name 16→15）、「移しただけ」の出力は 0 件。--json では overnight.py が fan_out 10・fan_in 1・lcom4 3、cycles は []。plugins/ は 0011b9c と 53f422db で同じ（evidence/R2.txt） |
| R3 | pass | plugins/spec-autopilot/tests/test_overnight_equivalence.py::test_every_case_has_a_recorded_value・plugins/spec-autopilot/tests/test_overnight_got.py::test_got_returns_empty_when_key_missing_or_falsy と cmd: 回帰テスト 16 ファイルと test_overnight_got.py を回して 963 passed。テストの差分は test_overnight_got.py を足しただけで、既存のテストと同値テストの JSON には差分なし。53f422db と tip の overnight.py を並べて import し、high_reqs・rolled_back_already・fable_tried・deploy_target・got を、キーが無い・None・空・0・空文字・値ありの 101 件で突き合わせ、不一致は 0 件（evidence/R3.txt。全量は CI が回す） |
