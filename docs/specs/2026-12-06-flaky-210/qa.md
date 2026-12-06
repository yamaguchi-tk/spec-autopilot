# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_stop_bounds.py::test_host_skips_the_wrapper_shell・plugins/spec-autopilot/tests/test_autopilot.py::test_stop_reads_this_process_from_ps と cmd: PATH の先頭に 6 秒 sleep する偽の ps を置き、base（c801d371 の git archive の写し）では 2 つとも落ち（test_host は block の JSON で assert 失敗、test_stop_reads は TypeError）、tip では 3 回とも「2 passed」になった（evidence/R1.txt。state.json の regression（4702fd29）を tip と照合して回帰テストを省いた） |
| R2 | pass | cmd: PATH の先頭に 40 秒 sleep する偽の ps を置いて tip の test_host_skips_the_wrapper_shell を回し、失敗の文 `AssertionError: Traceback ...` に偽の stop.py の標準エラー（stop.py line 335 `_host` の `TypeError: argument of type 'NoneType' is not a container or iterable`）が出た（evidence/R2.txt） |
