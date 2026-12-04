# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | fail | 入力: spec のブランチが起点の後に既定のブランチ（x.js を変えた commit）を merge --no-ff で取り込んで done になり、x.js だけを変えた別の PR で merged を打つと、tip では rc 0 で unreviewed 付きで記録した（git log --no-merges が取り込みの第 2 親の側も辿る）。ほかの入力（別の spec の PR・マージや squash と fetch の後のこの spec の PR）は pass |
| R2 | pass | plugins/spec-autopilot/tests/test_after_done.py::test_merged_after_done_refuses_a_pr_that_shares_no_file_with_the_spec と cmd: files=[other.test.js] を返させて merged を回し、base は rc 0 で記録、tip は rc 1「この spec が変えたファイルが 1 つも無い」で merges=None |
| R3 | pass | plugins/spec-autopilot/tests/test_after_done.py::test_merged_after_done_accepts_the_first_pr_of_a_stack と cmd: core.js だけを評価役と同じ中身で持つ親の無い commit を head と files にして回し、base は rc 1、tip は rc 0 で unreviewed が無かった |
| R4 | pass | plugins/spec-autopilot/tests/test_after_done.py::test_merged_after_done_marks_a_head_whose_code_changed_after_the_review・::test_merged_after_done_does_not_mark_a_head_that_only_merged_the_default_branch と cmd: gh pr view 278 --json files（Update branch を含むマージ済みの PR）と git diff --name-only base...head が 14 件で一致 |
| R5 | pass | plugins/spec-autopilot/tests/test_after_done.py::test_merged_after_done_refuses_a_pr_whose_files_gh_did_not_return_in_full と cmd: 実物の gh pr view 238 --json files,changedFiles で files 100・changedFiles 219・files[0] に path。偽の gh で files 2・changedFiles 3 は rc 1 |
| R6 | pass | plugins/spec-autopilot/tests/test_after_done.py::test_merged_after_done_refuses_a_head_that_is_not_in_the_repo と cmd: headRefOid に 0×40 と `--output=x` を返させ、どちらも rc 1「手元で読めない…git fetch origin pull/N/head」で merges=None |
