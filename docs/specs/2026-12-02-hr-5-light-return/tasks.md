# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
<!-- メモ（相談役の指摘）: return.md の頭の 1 行に、本文の「上の「合意し直しの照合」」「上の「done の後に直しを頼まれたとき」」が references/stages/c-after-done.md にあることも書く（本文は変えない） -->
- [x] T1: `wc -l -c` で commands/autopilot.md と「## 中断・引き継ぎ・compaction の後の再開」「## L. 軽量フロー」「## 人に戻るとき」の節の、変える前の行数とバイト数を測り、コマンドと結果を記録する [R1]
  - メモ: 測定（base 5ada9be、plugins/spec-autopilot/）:
  - メモ: `wc -l -c commands/autopilot.md` → 82 行・17061 バイト
  - メモ: `sed -n 39,47p commands/autopilot.md | wc -l -c`（## 中断・引き継ぎ・compaction の後の再開）→ 9 行・2148 バイト
  - メモ: `sed -n 48,59p commands/autopilot.md | wc -l -c`（## L. 軽量フロー）→ 12 行・5679 バイト
  - メモ: `sed -n 60,82p commands/autopilot.md | wc -l -c`（## 人に戻るとき。ファイルの末尾まで）→ 23 行・6880 バイト
  - メモ: 前提との差: 前提の「132-175 行」は、前の子が 0・A・B・C の節を動かした後で 39-82 行に移った。3 節の合計は 44 行・14707 バイトで、作り方の 1 の約 17,500 より少ない。return.md は中断と人に戻るときの 2 節で約 9,100 バイト、light.md は約 5,800 バイトで、どちらも 24,000 バイト以下に収まる見込み
- [x] T2: 「## 中断・引き継ぎ・compaction の後の再開」と「## 人に戻るとき」を references/stages/return.md へ、「## L. 軽量フロー（人との spec 合意を省く）」を references/stages/light.md へ、文の中身を変えずに動かし、振り分け役に 3 つの見出しそれぞれと読む先の 1 行を残す。scripts/light.py:12 と README.md:20 の名指しを段のファイルに直し、test_advisor_approval.py の「## 人に戻るとき」の切り出しを return.md から、test_light.py の docstring を light.md の 5 に直し、親の対応表の行き先を書き換える [R1, R2]
  - メモ: 既存のテストを書き換えて通さない。段のファイルの頭の 1 行は prepare-a.md・b-agree.md・c-build.md と同じ形にする。return.md の頭の 1 行には、本文の「上の「合意し直しの照合」」「上の「done の後に直しを頼まれたとき」」が references/stages/c-after-done.md にあることも書く（本文は変えない）
- [x] T3: 変えた後の値を同じコマンドで測り、前の値と比べる [R1]
  - メモ: 測定（base 44722f9、plugins/spec-autopilot/）:
  - メモ: `wc -l -c commands/autopilot.md` → 49 行・2621 バイト（前 82 行・17061 バイト、差 -33 行・-14440 バイト）
  - メモ: `sed -n '39,$p' commands/autopilot.md | wc -l -c`（3 つの見出しと「読む」の行。末尾まで）→ 11 行・267 バイト（前の 3 節 44 行・14707 バイトから -33 行・-14440 バイト）
  - メモ: `wc -l -c references/stages/return.md` → 34 行・9366 バイト（前の 2 節 32 行・9028 バイトに、頭の 1 行と区切りの行と 338 バイトが増えた）
  - メモ: `wc -l -c references/stages/light.md` → 13 行・5798 バイト（前の節 12 行・5679 バイトに、頭の 1 行と 119 バイトが増えた）
  - メモ: return.md は 9366 バイト、light.md は 5798 バイトで、どちらも 24,000 バイト以下の基準を満たす
  - メモ: 実装役が見つけた commands/spec.md:27 の「`commands/autopilot.md` の「人に戻るとき」」「C の 6」の名指しは、この子の影響範囲の外で直さない。hr-7-names の R1 が commands/spec.md を受け持つ
