# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2]
  - メモ: base で落ちることを確かめてから commit する。watch-report.md のファイルを置いて staged に入らないことを見るテストと、watch-report.md だけを commit した repo で NOTE が「を git がまだ 1 件追っている」と pathspec `:(glob)docs/specs/*/watch-report.md` を出すテストの 2 本。手本は tests/test_autopilot.py:3684-3720
- [x] T2: 根本の原因を直す [R1, R2]
  - メモ: keep_run_records_out の ignore の組に `*/watch-report.md` を足し、NOTE の文の名前の並びは手で書かず ignore の組から作る（名前の正本を 1 つにする。相談役の推奨）。autopilot.py の行数を増やさない。references/stages/prepare-a.md:5 の「`*/state.json` と `*/awaits.jsonl` の 2 行を足し」も、名前と行の数を書かず「実行の記録の `*/<名前>` の行を足し」と直す（字数を増やさない）
- [x] T3: この repo の docs/specs/.gitignore に行を足し、追われている 2 件を index から外す [R3]
  - メモ: `git rm --cached -q -- docs/specs/2026-12-01-batch-approval-texts/watch-report.md docs/specs/2026-12-01-batch-wait-readers/watch-report.md`。手元のファイルは残す
  - メモ: 結果は、9380ee42 で ls-files が 0 件、check-ignore が exit 0（docs/specs/.gitignore:4）、手元の 2 件は残る
