# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->

- [x] T1: 指標を測る道具のコマンドで、変える前の値を測り、コマンドと結果を記録する [R1, R2]
  - メモ: 前提に書いた値と合うことを確かめる。合わなければ、前提を測った値に直す
  - メモ: 測った値（着手の commit f0c8ca4 と ladder.py が同じ tip で測った）: `uv run -q --with lizard python <refactor-metrics の skill>/scripts/measure.py plugins/spec-autopilot/scripts --json`
  - メモ: ladder.py: fan_out 1・fan_in 4・lcom4 4・import の輪 0（cycles は空）
  - メモ: ladder.py の複雑度: cmd_setup 28・report_lines 25。ほかの関数は 14 以下（write_spec 14・impl_agent 12・cmd_show 12・lint 10）で、20 を超えるのはこの 2 本だけ
  - メモ: scripts 全体で複雑度が 20 を超える関数は 15 本（前提と合う。前提の値は直さない）
- [ ] T2: 構造を直す [R1, R3]
  - メモ: 既存のテストを書き換えて通さない。挙動を固定するテストを足すなら、先に足して通ることを確かめてから直す
  - メモ: 着手の commit の ladder.py を写しとして並べて import し、report_lines の戻り値と cmd_setup の標準出力・終わりの値・SystemExit の文・書いた設定のファイルを突き合わせる同値テストを先に足す。抜き出した関数も複雑度 20 以下・引数 5 以下にする。触らないファイルは spec の制約のとおり
- [ ] T3: 変えた後の値を同じコマンドで測り、前の値と比べる [R1, R2]
  - メモ: 指標ごとに前と後を並べて書く。悪化したもの、目標に届かないものは、そのまま報告に書く
