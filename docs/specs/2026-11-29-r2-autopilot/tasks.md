# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->

- [x] T1: 指標を測る道具のコマンドで、変える前の値を測り、コマンドと結果を記録する [R1, R2]
  - メモ: 前提に書いた値と合うことを確かめる。合わなければ、前提を測った値に直す。測る道具は利用者の skill の置き場の refactor-metrics にある
  - 記録（着手の commit c9a21f7、autopilot.py・premises.py は 8b27541 から変わらない）: `uv run -q --with lizard python <refactor-metrics の skill>/scripts/measure.py plugins/spec-autopilot/scripts --json`
    - 複雑度: autopilot.py の lint 45・impact 28・check 27・evidence_problem 25、premises.py の check 28（5 本とも 20 超）。20 以下の近い値は diff_size 20・cmd_approve 20・cmd_review 20・status 19
    - LCOM4: autopilot.py 9、premises.py 1。fan-out: autopilot.py 20、premises.py 1。autopilot.py は 1,304 行。import の輪は 0
    - 前提の値と全部合う（前提は直さない）
- [ ] T2: 構造を直す。lint・impact・check・evidence_problem・premises.check の戻り値と例外を、変える前の実装と突き合わせるテストを先に足して通ることを確かめ、中身・読む順・積む順を変えずに条件の塊を同じファイルの小さい関数に抜き出して、5 本の複雑度を 20 以下に下げる [R1, R2, R3]
  - メモ: 既存のテストを書き換えて通さない。抜き出した関数も複雑度 20 以下・引数 5 以下にする。lint の中の `__import__("goal")` は、トップレベルの import goal があるので goal.parent_lines に直してよい（文字列の定数の __import__ で、判定は変わらない）
- [ ] T3: 変えた後の値を同じコマンドで測り、前の値と比べる [R1, R2]
  - メモ: 指標ごとに前と後を並べて書く。悪化したもの、目標に届かないものは、そのまま報告に書く
