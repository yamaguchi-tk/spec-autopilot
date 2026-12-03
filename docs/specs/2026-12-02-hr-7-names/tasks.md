# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 着手の時点の名指しの場所と、参照の実在のテストが集める先を記録する [R1, R2]
  - メモ: 測定（base 9fde256、plugins/spec-autopilot/）: `grep -n 'commands/autopilot.md'` → commands/spec.md:10・16・17・27・41・58・59・63・65、references/existing-repo.md:3・23・24、references/playbooks/feature.md:21、agents/autopilot-reviewer.md:11、agents/autopilot-reviewer-fable.md:11、tests/test_spec_command.py:1
  - メモ: tests/test_spec_command.py:37-45 の test_every_commands_md_reference_in_commands_exists は commands/*.md だけから `commands/<x>.md` を集める
- [x] T2: 5 本の名指しを段のファイル（references/stages/ の下。段をまたぐ手順全体は振り分け役）の path に書き換え、test_spec_command.py の docstring を直し、参照の実在のテストの集める先に references/stages/*.md と references/principles/*.md を足す（テストを先に直す）。親の対応表 map.md に行を書く [R1, R2]
  - メモ: 項の番号はそのまま。名指しの文のほかの中身を変えない。agents は本文の 11 行だけを直し、frontmatter と出力の節に触れない。map.md の節は hr-6 の節の前に置く（hr-6 の対応表のテストが hr-6 の見出しから末尾までを数えるため）
- [x] T3: 変えた後に名指しを数えて記録する [R1, R2]
  - メモ: 測定（base 8018c29、plugins/spec-autopilot/）: `grep -c 'commands/autopilot.md'` → commands/spec.md・references/existing-repo.md・references/playbooks/feature.md・agents/autopilot-reviewer.md・autopilot-reviewer-fable.md・autopilot-reviewer-xhigh.md の 6 本とも 0 件。tests/test_spec_command.py の docstring は references/stages/prepare-a.md を指す
  - メモ: agents/autopilot-reviewer-xhigh.md:11 も直した。spec の影響範囲には無いが、tests/test_ladder.py::test_every_rung_has_an_agent_with_the_declared_model_and_the_same_body が梯子の段の本文の一致を求め、直さないと落ちる（一度戻して落ちるのを確かめた）。hr-8-status の影響範囲の xhigh:11 は、着手の時点で直す名指しが無くなる
  - メモ: scripts/advisor_approval.py:37 と scripts/transcript.py:8 の名指しは hr-8-status の R2 が受け持つ
