# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_import_layers.py::test_watch_uses_no_name_autopilot_imported_from_the_lower_modules_and_imports_them_from_their_owners と cmd: tip の watch.py を grep し、ap./autopilot. の属性参照が 0 件で、session・stages・state から recorded_specs・session_file・repo_root・load_state をトップレベルで名前 import していることを確かめた（evidence/R1.txt） |
| R2 | pass | cmd: <refactor-metrics の skill> の measure.py を --base 64fbcb6 で回し、base の写しも同じ道具で測った → 輪 0→0、watch.py の fan-out 2→5（10 以下）、LCOM4 1→1、悪化 0、moved_only=false（evidence/R2.txt） |
| R3 | pass | cmd: 回帰テスト 4 ファイルが 218 passed。base（64fbcb6 の写し）と tip の watch.py を、tick の 8 筋書き（起こす 2・報告する 3・起こさない 1・受理集合の外の id の stderr・壊れた記録の stderr）と plist について、一時の SPEC_AUTOPILOT_HOME と PATH 先頭の偽の claude・osascript で回し、終了コード・stdout・stderr・偽 claude/osascript の引数と cwd・watch-report.md・watch と host の記録が、時刻・パス・sha・pid を除いて全部一致した。悪化 0、moved_only=false。autopilot.py は fan-out 20→20・LCOM4 8→8（evidence/R3.txt。CI の全量はマージ前に確かめる） |
