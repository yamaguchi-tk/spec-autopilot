# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: `wc -l -c` で commands/autopilot.md と「## B. 合意」の節の、変える前の行数とバイト数を測り、コマンドと結果を記録する [R1]
  - メモ: 測定（base 604addf、plugins/spec-autopilot/）:
  - メモ: `wc -l -c commands/autopilot.md` → 135 行・63189 バイト
  - メモ: `sed -n 31,51p commands/autopilot.md | wc -l -c`（## B. 合意、31 行目の見出しから ## C の前の 51 行目まで）→ 21 行・19126 バイト
  - メモ: 前提との差: 前提の「71-91 行」は、前の子が 0・A の節を動かした後で 31-51 行に移った。バイトは 19126 で、作り方の 1 の 24002 より 4876 少ない。段のファイルは 24,000 バイト以下の基準に収まる見込み
  - メモ: `advisor-rule.md` の「2 段の相談」の名指しは 44・127・131 行の 3 か所で、44 行は B の節の中にある
- [x] T2: 「## B. 合意」を references/stages/b-agree.md へ文の中身を変えずに動かし、振り分け役に見出しと「`references/stages/b-agree.md` を読む。」の 1 行を残す。scripts/watch.py:5 の名指しを段のファイルに直し、test_autopilot.py の advisor-rule.md の名指しの数え方を振り分け役と references/stages/*.md を合わせた数に直し、親の対応表の行き先を書き換える [R1, R2]
  - メモ: 既存のテストを書き換えて通さない。段のファイルの頭の 1 行は prepare-a.md と同じ形にする
- [x] T3: 変えた後の値を同じコマンドで測り、前の値と比べる [R1]
  - メモ: 測定（base 49d12dc、plugins/spec-autopilot/）:
  - メモ: `wc -l -c commands/autopilot.md` → 118 行・44122 バイト（前 135 行・63189 バイト、差 -17 行・-19067 バイト）
  - メモ: `sed -n 31,34p commands/autopilot.md | wc -l -c`（## B. 合意 に残した見出しと「読む」の行。## C の前の 34 行目まで）→ 4 行・59 バイト（前の節 21 行・19126 バイトから -17 行・-19067 バイト）
  - メモ: `wc -l -c references/stages/b-agree.md` → 22 行・19236 バイト（前の節 21 行・19126 バイトに、頭の 1 行と 110 バイトが増えた）
  - メモ: b-agree.md は 19236 バイトで、24,000 バイト以下の基準を満たす（余り 4764 バイト）
