# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_question_shape.py::test_stop_accepts_each_of_the_question_kinds と cmd: stop.py の QUESTION_KINDS に「足した種類」を足して集めて回した。base のテストは 3 件しか集まらず、足した値の件は無かった。tip のテストは足した値を含む 4 件が集まり、Stop hook の CLI を通して 4 passed になった。その後 stop.py を戻し、git diff --quiet HEAD が通った（evidence/R1.txt）。回帰テストは、state.json の regression（c0cf54bca49082feea26f245421f4f2ae20bcf5a）を tip と照合して回さなかった。exit 0・57 passed・failed 0・error 0 |
