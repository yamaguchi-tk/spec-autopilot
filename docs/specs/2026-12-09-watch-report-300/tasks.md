# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [ ] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2]
  - メモ: base で落ちることを確かめてから commit する。手本は tests/test_autopilot.py:3684-3720
- [ ] T2: 根本の原因を直す [R1, R2]
  - メモ: keep_run_records_out の ignore の組に `*/watch-report.md` を足し、NOTE の文にも足す。autopilot.py の行数を増やさない。references/stages/prepare-a.md:5 の「`*/state.json` と `*/awaits.jsonl` の 2 行を足し」も、行の数を書かずに 4 つの名前の組を足すと直す
- [ ] T3: この repo の docs/specs/.gitignore に行を足し、追われている 2 件を index から外す [R3]
  - メモ: `git rm --cached -q -- docs/specs/2026-12-01-batch-approval-texts/watch-report.md docs/specs/2026-12-01-batch-wait-readers/watch-report.md`。手元のファイルは残す
