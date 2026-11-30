# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->

- [x] T1: 指標を測る道具のコマンドで、変える前の値を測り、コマンドと結果を記録する [R1, R2]
  - メモ: 前提に書いた値と合うことを確かめる。合わなければ、前提を測った値に直す
- [x] T2: 構造を直す [R1, R2, R3]
  - メモ: 既存のテストを書き換えて通さない。挙動を固定するテストを足すなら、先に足して通ることを確かめてから直す
  - メモ: 先に tests/test_ladder_moved_equivalence.py に、移した先の unrecorded_review・raise_reason・report_lines を tests/ladder_before.py と突き合わせる同値テストを足し、移す前に落ちることを確かめて commit し、それから 5 本を移す
- [x] T3: 変えた後の値を同じコマンドで測り、前の値と比べる [R1, R2]
  - メモ: 指標ごとに前と後を並べて書く。悪化したもの、目標に届かないものは、そのまま報告に書く
  - メモ: 結果（前 189c5a1・後 a9219d6）: `uv run -q --with lizard python <refactor-metrics の skill>/scripts/measure.py plugins/spec-autopilot/scripts --base 189c5a1` → 悪化 0・改善 1（ladder.py の lcom4 4 → 1）・「移しただけ」は出ない。`--json` の後の値: ladder.py fan_out 1（前 1）・fan_in 3（前 4）・lcom4 1（前 4）、morning.py fan_out 4（前 5）・lcom4 1（前 1）、overnight.py fan_out 10（前 10）・lcom4 3（前 3）、autopilot.py fan_out 20（前 20）・lcom4 9（前 9）、cycles 0、複雑度が 20 を超える関数 0 本、重複 blocks 2・rate 0.82（前と同じ）。R1・R2 の数値は全部満たす
