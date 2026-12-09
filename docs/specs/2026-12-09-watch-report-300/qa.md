# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_autopilot.py::test_init_keeps_watch_report_out_of_git_add_all・::test_init_adds_the_run_record_lines_once_and_keeps_other_lines_in_a_repo_that_tracks_specs・::test_init_ignores_run_records_in_a_new_repo と cmd: docs/specs を追う一時の repo で init を回し、base は watch-report.md 2 件が git add -A で staged に入り、tip は 0 件で .gitignore に `*/watch-report.md` が 1 行だけ（evidence/R1.txt） |
| R2 | pass | plugins/spec-autopilot/tests/test_autopilot.py::test_init_untracking_note_counts_a_tracked_watch_report_and_names_it_in_the_pathspec と cmd: watch-report.md を 1 件 commit した一時の repo で init を回し、base は NOTE なし、tip は「を git がまだ 1 件追っている」と `:(glob)docs/specs/*/watch-report.md` を含む NOTE を 1 行出し、init の前後で git ls-files は同じ。NOTE のコマンドで index から外れ、手元のファイルは残った（evidence/R2.txt） |
| R3 | pass | cmd: tip で `git ls-files 'docs/specs/*/watch-report.md'` は 0 件、`git check-ignore docs/specs/2026-12-01-batch-approval-texts/watch-report.md` は exit 0（evidence/R3.txt） |
