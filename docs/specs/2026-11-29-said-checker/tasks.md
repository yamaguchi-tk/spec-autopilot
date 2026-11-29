# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: scripts/said.py を足し、このセッションの人の発言の原文を SPEC_AUTOPILOT_HOME の下の said/<dir 名>.md に書いてパスを出す。読めないときは理由を出して rc=0 [R1]
  - メモ: 評価役の high（R1）: origin が human で message が dict でない行で said.py:36 が AttributeError で落ちる。_human_row と同じく dict のときだけ content を読む
  - メモ: 評価役の high（R1）: origin を含む壊れた行を黙って捨てる。読み飛ばした行の数を出力の行に足し（例: `said: <path>（壊れた行 N 本を読み飛ばした）`）、origin を含む壊れた行のテストを足す
  - メモ: 同じ巡の low（同じファイルなので一緒に直す）: queued_command の prompt が list でも _text で読む。書き先の名前に session id を足し、別のセッションの同じ名前の spec と上書きし合わないようにする
- [x] T2: 照合役の 2 つの agent（autopilot-spec-checker.md と -opus.md）に、同じ本文で項目 13（人の発言の照合）を足す [R2]
- [x] T3: commands/autopilot.md の B の 3 と commands/spec.md の 5 の 4 に、照合役の起動の前に said.py を実行し出力を渡すと書く [R3]
