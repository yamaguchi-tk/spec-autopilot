# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | cmd: tip 89999c62 の tree と index を、init の NOTE と同じ 3 つの glob（state.json・awaits.jsonl・handoff.md）で数えて 0 件だった（base c8e1dc7e では faster-runs の state.json と cna-6 の awaits.jsonl の 2 件）。cmd: state.json の regression（89999c62）を tip と照合して回帰テストを省いた（`-k "untrack"` で passed 3・failed 0。変えない挙動の test_init_notes_how_to_untrack_the_run_records_it_finds_tracked_and_leaves_the_index_alone と test_init_does_not_note_untracking_when_no_run_record_is_tracked もこの中に入る） |
| R2 | pass | cmd: 2 件のファイルが手元に残っていて、`git status --short` には出ず、`git status --short --ignored` では 2 件とも `!!` として出た |
| R3 | pass | cmd: tip から一時の worktree を作り（中の state.json は 0 件）、SessionStart の hook（session_start.py）を回すと、exit 0 で出力に faster-runs が 0 回だった。対照として base から作った worktree では「faster-runs: phase=discovery 壁打ち中」が出た。どちらの worktree も回した後に消した |
