# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->

- [x] T1: 指標を測る道具のコマンドで、変える前の値を測り、コマンドと結果を記録する [R3]
  - メモ: 前提に書いた値と合うことを確かめる。合わなければ、前提を測った値に直す。測る道具は利用者の skill の置き場の refactor-metrics にある
  - メモ: 結果（着手の commit 037b2ef）: `uv run -q --with lizard python <refactor-metrics の skill>/scripts/measure.py plugins/spec-autopilot/scripts --json` → cycles 0、said.py は fan_out 2・lcom4 1、autopilot.py は fan_out 20・lcom4 9、duplicates blocks 2・rate 0.82。前提の値と合う（前提は直さない）
- [x] T2: 構造を直す [R1, R2, R4]
  - メモ: 既存のテストを書き換えて通さない。挙動を固定するテストを足すなら、先に足して通ることを確かめてから直す。R1・R2 のテストを先に足し、落ちることを確かめてから said.py と autopilot.py を直す
- [x] T3: 変えた後の値を同じコマンドで測り、前の値と比べる [R3]
  - メモ: 指標ごとに前と後を並べて書く。悪化したもの、目標に届かないものは、そのまま報告に書く
  - メモ: 結果（後 e316df9、前 037b2ef）: `measure.py plugins/spec-autopilot/scripts --base 037b2ef` → 悪化 0・改善 0（「移しただけ」と出ない）、終了コード 0。循環の組 前 0・後 0、重複の塊 前 2（0.82%）・後 2（0.82%）、目安を超えた関数 ccn 前 63・後 63。said.py は fan_out 前 2・後 2、lcom4 前 1・後 1（目標の 2 以下・1 以下に届く）。autopilot.py は fan_out 前 20・後 20、lcom4 前 9・後 9（この spec の目標ではなく、変わらない）
