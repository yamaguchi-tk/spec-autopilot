# ADR: done・block が回ったかを、その文と autopilot.py 自身の使い方の行だけで決める

- 日付: 2026-12-10
- 状態: Accepted
- spec: docs/specs/2026-12-10-anomaly-windows-207
- 置き換える: docs/adr/2026-12-10-anomaly-windows-207.md の Decision のうち、窓を閉じる印の決め方（窓・記録・poll・数える agent の決定は残る）

## Context
R1 の評価で high が 3 巡続いた（help の done・block で窓を閉じる → 後ろの文の `-h` と出力のどこかの `usage:` で閉じない → 切れた done の後ろの文の `usage:` で控えが取り消される）。行き詰まりを生んだ前提は「コマンドの全体と出力の全体から、done・block が回ったかを推し量れる」だった。1 つの Bash に文が複数あると、help の引数も `usage:` の行も、done・block と別の文から来る。

## 選択肢
1. done・block が回ったかを、done・block の文（次の `;`・`&&`・`||`・`|`・改行まで）に `-h`・`--help` が無いことで決め、取り消しは、出力に autopilot.py の done・block の subcommand の使い方の行（`usage: autopilot.py done …`・`usage: autopilot.py block …`）があり、かつ `done: 承認から`・`blocked: R` が無いときだけにする。ほかの道具の usage と、トップレベルの `usage: autopilot.py [-h]` は見ない
2. 出力による取り消しをやめ、help の無い done・block の文があれば控えを取る: 使い方を誤った done（argparse が断り、done は回っていない）で窓を閉じ、後に本物の done が無いと、R1 の「done も block も無い自走は終わりまで数える」に反する

## Decision
1 を選ぶ。done・block が回らなかったと分かるのは、autopilot.py 自身がその subcommand の使い方を出したときだけで、その行は同じ Bash のほかの文からは出ない。

- 直し方: 入力の約束を変える
- 入力の約束: 窓を閉じる印は「help の無い done・block の文」で、それを打ち消すのは「autopilot.py の done・block の subcommand の使い方の行」だけ
- 退けた: 要らなくする（2。出力による取り消しを外すと、使い方を誤った done で窓が閉じ、R1 に反する）
- 価値観で退けた: 出力のどこかの `usage:` を見る今の形を、条件を足して続けること（KISS。同じ形の継ぎ足しで high が 3 巡続いた）

## 4 巡目の後の直し（2026-12-10、人の承認し直し）
評価役の 4 巡目は、同じ Bash の `done --help` の文が出した `usage: autopilot.py done` の行で、本物の done の控えが取り消されると示した（手元の 519 本でこの並びは 1 件で、その 1 件は help の後の block が使い方を誤り、使い方の行が 2 本あって取り消してよい形だった）。help の文は必ず自分の subcommand の使い方の行を 1 本出すので、取り消すのは、done・block の subcommand の使い方の行が、同じ Bash の help の付いた done・block の文の数より多いときだけにする。

- 入力の約束: 窓を閉じる印を打ち消すのは「help の文の数を超える、autopilot.py の done・block の subcommand の使い方の行」だけ

## Consequences
- 使い方を誤った done が `| tail` で切られて使い方の行が残らないと、窓はそこで閉じる（後に本物の done があれば上書きされる）
