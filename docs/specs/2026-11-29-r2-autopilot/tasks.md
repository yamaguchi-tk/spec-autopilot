# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->

- [x] T1: 指標を測る道具のコマンドで、変える前の値を測り、コマンドと結果を記録する [R1, R2]
  - メモ: 前提に書いた値と合うことを確かめる。合わなければ、前提を測った値に直す。測る道具は利用者の skill の置き場の refactor-metrics にある
  - メモ: 記録（着手の commit c9a21f7、autopilot.py・premises.py は 8b27541 から変わらない）: `uv run -q --with lizard python <refactor-metrics の skill>/scripts/measure.py plugins/spec-autopilot/scripts --json`
  - メモ: 複雑度: autopilot.py の lint 45・impact 28・check 27・evidence_problem 25、premises.py の check 28（5 本とも 20 超）。20 以下の近い値は diff_size 20・cmd_approve 20・cmd_review 20・status 19
  - メモ: LCOM4: autopilot.py 9、premises.py 1。fan-out: autopilot.py 20、premises.py 1。autopilot.py は 1,304 行。import の輪は 0
  - メモ: 前提の値と全部合う（前提は直さない）
- [x] T2: 構造を直す。lint・impact・check・evidence_problem・premises.check の戻り値と例外を、変える前の実装と突き合わせるテストを先に足して通ることを確かめ、中身・読む順・積む順を変えずに条件の塊を同じファイルの小さい関数に抜き出して、5 本の複雑度を 20 以下に下げる [R1, R2, R3]
  - メモ: 既存のテストを書き換えて通さない。抜き出した関数も複雑度 20 以下・引数 5 以下にする。lint の中の `__import__("goal")` は、トップレベルの import goal があるので goal.parent_lines に直してよい（文字列の定数の __import__ で、判定は変わらない）
- [x] T3: 変えた後の値を同じコマンドで測り、前の値と比べる [R1, R2]
  - メモ: 指標ごとに前と後を並べて書く。悪化したもの、目標に届かないものは、そのまま報告に書く
  - メモ: 記録（tip 0bfa3cb）: `uv run -q --with lizard python <refactor-metrics の skill>/scripts/measure.py plugins/spec-autopilot/scripts --json`（後）と、同じ道具に `--base c9a21f7`（前）を付けた比べ
  - メモ: 複雑度（前 → 後）: lint 45 → 14・impact 28 → 6・check 27 → 8・evidence_problem 25 → 16・premises.check 28 → 11。autopilot.py・premises.py に 20 を超える関数は 0 本（最大は diff_size・cmd_approve・cmd_review の 20）
  - メモ: LCOM4: autopilot.py 9 → 9・premises.py 1 → 1。fan-out: autopilot.py 20 → 20・premises.py 1 → 1。import の輪 0 → 0。autopilot.py 1,304 → 1,404 行
  - メモ: 比べの結果: 改善 8、「移しただけ」は出ない。悪化 2（抜き出した関数が目安 10 を超えた警告）: `_impact_gaps` の ccn 0 → 12、`_form_errors` の ccn 0 → 13。R2 の「悪化が無く」は満たせていない
- [x] T4: 評価の前に、measure.py の前後の比べ方が悪化と数えた、抜き出して新しくできた 2 本（autopilot.py の _impact_gaps 12・_form_errors 13）を、中身・読む順・積む順を変えずに、複雑度 10 以下の小さい関数にさらに分け、同じコマンドで測り直して悪化 0 を確かめる [R2, R3]
  - メモ: measure.py は新しい関数の複雑度が 10 を超えると悪化と数える。T2 で足した同値テストを変えずに回して通す
