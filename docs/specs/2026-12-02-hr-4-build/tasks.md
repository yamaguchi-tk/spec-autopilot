# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: `wc -l -c` で commands/autopilot.md と「## C. 自走」の節（done の後と行き詰まりを含む）の、変える前の行数とバイト数を測り、コマンドと結果を記録する [R1]
  - メモ: 測定（base 0754470、plugins/spec-autopilot/）:
  - メモ: `wc -l -c commands/autopilot.md` → 118 行・44122 バイト
  - メモ: `sed -n 35,74p commands/autopilot.md | wc -l -c`（## C. 自走、35 行目の見出しから ## 中断 の前の 74 行目まで）→ 40 行・27203 バイト
  - メモ: `sed -n 35,57p commands/autopilot.md | wc -l -c`（C の本体。### done の後 の前まで）→ 23 行・23302 バイト
  - メモ: `sed -n 58,74p commands/autopilot.md | wc -l -c`（### done の後に直しを頼まれたとき と ### 行き詰まり）→ 17 行・3901 バイト
  - メモ: 前提との差: 前提の「92-131 行」は、前の子が 0・A・B の節を動かした後で 35-74 行に移った。バイトは 27203 で、作り方の 1 の 26996 より 207 多い（main に入った評価役の巡の上限の文の分）。c-build.md は頭の 1 行を足して約 23,400 バイトで、24,000 バイト以下に収まる見込み
- [x] T2: C の本体を references/stages/c-build.md へ、「### done の後に直しを頼まれたとき」「### 行き詰まり」を references/stages/c-after-done.md へ、文の中身を変えずに動かし、振り分け役に見出しと「references/stages/c-build.md を読む（done の後の直しと行き詰まりは references/stages/c-after-done.md）」の 1 行を残す。references/after-pr.md:3・25 と references/dead-end.md:9 の名指しを段のファイルに直し、test_cli_messages_point_to_existing_command_sections が見出しを振り分け役と references/stages/*.md の両方から読むよう直し、親の対応表の行き先を書き換える [R1, R2]
  - メモ: 既存のテストを書き換えて通さない。段のファイルの頭の 1 行は prepare-a.md・b-agree.md と同じ形にする
- [x] T3: 変えた後の値を同じコマンドで測り、前の値と比べる [R1]
  - メモ: 測定（base 605c18d、plugins/spec-autopilot/）:
  - メモ: `wc -l -c commands/autopilot.md` → 82 行・17061 バイト（前 118 行・44122 バイト、差 -36 行・-27061 バイト）
  - メモ: `sed -n 35,38p commands/autopilot.md | wc -l -c`（## C. 自走 に残した見出しと「読む」の行。## 中断 の前の 38 行目まで）→ 4 行・142 バイト（前の節 40 行・27203 バイトから -36 行・-27061 バイト）
  - メモ: `wc -l -c references/stages/c-build.md` → 24 行・23412 バイト（前の C の本体 23 行・23302 バイトに、頭の 1 行と 110 バイトが増えた）
  - メモ: `wc -l -c references/stages/c-after-done.md` → 18 行・4053 バイト（前の 2 節 17 行・3901 バイトに、頭の 1 行と 152 バイトが増えた）
  - メモ: c-build.md は 23412 バイト（余り 588）、c-after-done.md は 4053 バイトで、どちらも 24,000 バイト以下の基準を満たす
  - メモ: 実装役が見つけた、`commands/autopilot.md` を名前で名指しして C の項を書く 3 か所（references/existing-repo.md:24、references/playbooks/feature.md:21、scripts/light.py:315）は、この子の影響範囲の外で直さない。前の 2 か所は hr-7-names の R1 が受け持ち、light.py:315 はどの子も受け持たない
