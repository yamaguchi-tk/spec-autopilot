# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->

- [x] T1: 指標を測る道具のコマンドで、変える前の値を測り、コマンドと結果を記録する [R1, R2]
  - メモ: 前提に書いた値と合うことを確かめる。合わなければ、前提を測った値に直す。測る道具は利用者の skill の置き場の refactor-metrics にある
  - メモ: 測った値（着手の commit 2c4887d、bb40406 と scripts は同じ。5dbbf4c でも測り直して同じ値）: `uv run -q --with lizard python ~/.claude/skills/refactor-metrics/scripts/measure.py plugins/spec-autopilot/scripts --json` → autopilot.py の LCOM4 9・fan-out 20・1,426 行、advisor_approval.py の LCOM4 4・fan-out 1、light.py の fan-out 9、cycles []。前提の値と合った（前提の直しは無し）
- [x] T2: 構造を直す [R1, R2, R3]
  - メモ: 既存のテストを書き換えて通さない。挙動を固定するテストを足すなら、先に足して通ることを確かめてから直す。変える前の関数と main の写しを tests に置き、同じ入力を渡して突き合わせるテストを先に足す
- [x] T3: 変えた後の値を同じコマンドで測り、前の値と比べる [R1, R2]
  - メモ: 指標ごとに前と後を並べて書く。悪化したもの、目標に届かないものは、そのまま報告に書く
  - メモ: 測った値（tip 708c931）: `uv run -q --with lizard python ~/.claude/skills/refactor-metrics/scripts/measure.py plugins/spec-autopilot/scripts --json` → autopilot.py の LCOM4 9→1・fan-out 20→20・1,426→1,468 行、advisor_approval.py の LCOM4 4→1・fan-out 1→1、light.py の fan-out 9→9、cycles [] のまま。deploy.py 2・ladder.py 1。比べ方 `... measure.py plugins/spec-autopilot/scripts --base 2c4887d` → 悪化 0、改善 2（上の 2 つの LCOM4）、「移しただけ」無し、終了コード 0。全部の目標に届いた
