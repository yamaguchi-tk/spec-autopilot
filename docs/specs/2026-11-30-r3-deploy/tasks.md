# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->

- [x] T1: 指標を測る道具のコマンドで、変える前の値を測り、コマンドと結果を記録する [R1, R2]
  - メモ: 前提に書いた値と合うことを確かめる。合わなければ、前提を測った値に直す
  - メモ: 測った値（着手の commit f5e5dd7、`uv run -q --with lizard python <refactor-metrics の skill>/scripts/measure.py plugins/spec-autopilot/scripts --json`）: LCOM4 は deploy.py 5・stages.py 2、fan-out は deploy.py 2・stages.py 1・preflight.py 1、import の輪 0、複雑度が 20 を超える関数 0 本。前提と一致
- [x] T2: 構造を直す [R1, R3]
  - メモ: 既存のテストを書き換えて通さない。挙動を固定するテストを足すなら、先に足して通ることを確かめてから直す
- [x] T3: 変えた後の値を同じコマンドで測り、前の値と比べる [R1, R2]
  - メモ: 指標ごとに前と後を並べて書く。悪化したもの、目標に届かないものは、そのまま報告に書く
  - メモ: 前 → 後（`--base f5e5dd7` の比べ方で、悪化 0）: LCOM4 deploy.py 5 → 2・stages.py 2 → 2、fan-out deploy.py 2 → 2・stages.py 1 → 1・preflight.py 1 → 2（目安の内）、import の輪 0 → 0、複雑度が 20 を超える関数 0 → 0、関数 438 → 438、CC の平均 6.00 → 6.00、重複の塊 2 → 2。「移しただけ」の表示なし。回帰テスト 972 件が通った
