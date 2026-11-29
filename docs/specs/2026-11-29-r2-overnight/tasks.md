# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->

- [x] T1: 指標を測る道具のコマンドで、変える前の値を測り、コマンドと結果を記録する [R1, R2]
  - メモ: 前提に書いた値と合うことを確かめる。合わなければ、前提を測った値に直す
  - メモ: 結果: `uv run -q --with lizard python <refactor-metrics の skill>/scripts/measure.py plugins/spec-autopilot/scripts --json`（着手の commit）。cmd_await 41・launch_errors 25・cmd_handoff 25・impl_name 24・cmd_rolled_back 22、overnight.py は fan_out 10・fan_in 1・lcom4 3・輪 0、scripts 全体で 20 超が 15 本。前提と合う
- [x] T2: 構造を直す [R1, R3]
  - メモ: 既存のテストを書き換えて通さない。挙動を固定するテストを足すなら、先に足して通ることを確かめてから直す
- [x] T3: 変えた後の値を同じコマンドで測り、前の値と比べる [R1, R2]
  - メモ: 指標ごとに前と後を並べて書く。悪化したもの、目標に届かないものは、そのまま報告に書く
  - メモ: 結果（`--base <着手の commit>`）: cmd_await 41→6・launch_errors 25→16・cmd_handoff 25→18・impl_name 24→16・cmd_rolled_back 22→2。overnight.py の最大は after_close_errors 19（変えていない）で、20 超は 0 本。fan_out 10・fan_in 1・lcom4 3・輪 0 のまま。悪化 0、「移しただけ」は出ない。scripts 全体の 20 超は 15 本→10 本
