# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | cmd: 評価役の検査（.autopilot-qa/check.py）と、main から入った test_lineup.py の 2 本を含む 9 ファイルの pytest を回し直した。rc=0、R1 pass の行があり fail は無く、822 passed |
| R2 | pass | plugins/spec-autopilot/tests/test_autopilot.py::test_init_notes_how_to_untrack_the_run_records_it_finds_tracked_and_leaves_the_index_alone::test_init_untracking_note_counts_only_records_directly_under_a_spec_directory::test_init_does_not_note_untracking_when_no_run_record_is_tracked と cmd: 記録を 3 本追う一時の repo で init を回した。rc=0 で、rm --cached の NOTE は「3」を含む 1 行だけ、git ls-files は前後で同じ |
| R3 | pass | plugins/spec-autopilot/tests/test_autopilot.py::test_done_says_to_commit_qa_and_tasks_but_not_the_run_records_in_a_repo_that_tracks_specs::test_done_says_not_to_commit_the_state_when_specs_are_kept_out |
| R4 | pass | plugins/spec-autopilot/tests/test_goal_done.py::test_goal_does_not_read_a_child_done_only_on_its_own_branch_and_never_calls_gh と cmd: `git grep -n merged_child -- plugins/spec-autopilot` は lineup.py のコメントの 2 件だけ。merged_child.py は無く、goal.py に "show" も無い |
| R5 | pass | cmd: commands/・references/ で `git grep -n -e "state.json を commit" -e merged_child` は 0 件。autopilot.md の 0 の 1 に `*/state.json`・`*/awaits.jsonl`・git rm --cached が、0 の 5 に「ほかのブランチの refs/remotes を消さないため」と `--no-prune` が、C の 4 に「qa.md・tasks.md を commit する」があり、after-pr.md にも `--no-prune` が残ることを確かめた |
| R6 | pass | cmd: `git ls-files docs/specs` の state.json・awaits.jsonl は 0 本で、作業ツリーには 111 本と 83 本ある。ff2c0b0 で外した 13 本も base の 180 本も全部作業ツリーに残り、作業ツリーの記録は全部 `git check-ignore` で docs/specs/.gitignore の 1・2 行目に当たって外れた |
