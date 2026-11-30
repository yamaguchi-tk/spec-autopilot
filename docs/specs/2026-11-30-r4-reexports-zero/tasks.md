# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->

- [x] T1: 指標を測る道具のコマンドで、変える前の値を測り、コマンドと結果を記録する [R3]
  - メモ: 前提に書いた値と合うことを確かめる。合わなければ、前提を測った値に直す。測る道具は利用者の skill の置き場の refactor-metrics にある
  - メモ: 結果（着手の commit 037b2ef）: `uv run -q --with lizard python <refactor-metrics の skill>/scripts/measure.py plugins/spec-autopilot/scripts --json` → cycles 0、said.py は fan_out 2・lcom4 1、autopilot.py は fan_out 20・lcom4 9、duplicates blocks 2・rate 0.82。前提の値と合う（前提は直さない）
- [ ] T2: 構造を直す [R1, R2, R4]
  - メモ: 既存のテストを書き換えて通さない。挙動を固定するテストを足すなら、先に足して通ることを確かめてから直す。R1・R2 のテストを先に足し、落ちることを確かめてから said.py と autopilot.py を直す
- [ ] T3: 変えた後の値を同じコマンドで測り、前の値と比べる [R3]
  - メモ: 指標ごとに前と後を並べて書く。悪化したもの、目標に届かないものは、そのまま報告に書く
