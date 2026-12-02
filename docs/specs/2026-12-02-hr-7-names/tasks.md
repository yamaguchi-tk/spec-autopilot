# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 着手の時点の名指しの場所と、参照の実在のテストが集める先を記録する [R1, R2]
  - メモ: 測定（base 9fde256、plugins/spec-autopilot/）: `grep -n 'commands/autopilot.md'` → commands/spec.md:10・16・17・27・41・58・59・63・65、references/existing-repo.md:3・23・24、references/playbooks/feature.md:21、agents/autopilot-reviewer.md:11、agents/autopilot-reviewer-fable.md:11、tests/test_spec_command.py:1
  - メモ: tests/test_spec_command.py:37-45 の test_every_commands_md_reference_in_commands_exists は commands/*.md だけから `commands/<x>.md` を集める
- [x] T2: 5 本の名指しを段のファイル（references/stages/ の下。段をまたぐ手順全体は振り分け役）の path に書き換え、test_spec_command.py の docstring を直し、参照の実在のテストの集める先に references/stages/*.md と references/principles/*.md を足す（テストを先に直す）。親の対応表 map.md に行を書く [R1, R2]
  - メモ: 項の番号はそのまま。名指しの文のほかの中身を変えない。agents は本文の 11 行だけを直し、frontmatter と出力の節に触れない。map.md の節は hr-6 の節の前に置く（hr-6 の対応表のテストが hr-6 の見出しから末尾までを数えるため）
- [ ] T3: 変えた後に名指しを数えて記録する [R1, R2]
