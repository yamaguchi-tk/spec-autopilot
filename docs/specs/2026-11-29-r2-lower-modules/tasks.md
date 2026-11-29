# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->

- [x] T1: 指標を測る道具のコマンドで、変える前の値を測り、コマンドと結果を記録する [R1, R2]
  - メモ: 前提に書いた値と合うことを確かめる。合わなければ、前提を測った値に直す
  - メモ: 3 本の値・3 ファイルの fan-out・fan-in・LCOM4・輪は前提と一致した。scripts の 20 を超える関数は前提の 16 本ではなく 15 本（数え違い）で、直した後に残るのは 12 本。spec は承認の後なので本文を直さずここに残す
- [x] T2: 構造を直す [R1, R2, R3]
  - メモ: 既存のテストを書き換えて通さない。挙動を固定するテストを足すなら、先に足して通ることを確かめてから直す
  - メモ: 先に tests/test_lower_modules_equivalence.py に、変える前の値で固定した同値テストを足して commit し、それから 3 本を分ける
- [x] T3: 変えた後の値を同じコマンドで測り、前の値と比べる [R1, R2]
  - メモ: 指標ごとに前と後を並べて書く。悪化したもの、目標に届かないものは、そのまま報告に書く
  - メモ: 測ったコマンドは `uv run -q --with lizard python <refactor-metrics の skill>/scripts/measure.py plugins/spec-autopilot/scripts --base f0c8ca4`（前後の比べ方）と、同じ引数に `--json`（値の読み取り）。前は f0c8ca4、後は T2 の tip
  - メモ: 前後の比べ方は「悪化 0・改善 3」で、「移しただけ」は出なかった。改善は input_kinds 36 → 7、check 22 → 13、tick_one 23 → 13。ほかの関数の変化は無い
  - メモ: 複雑度が 20 を超える関数は、3 つのファイルで 3 本 → 0 本（最大は review_rules.py 36 → 11、stages.py 22 → 18、watch.py 23 → 13）。scripts 全体では 15 本 → 12 本（T1 のメモの見込みどおり）
  - メモ: 3 ファイルの fan-out・fan-in・LCOM4 は前後で同じ。review_rules.py は fan-out 2・fan-in 2・LCOM4 2、stages.py は fan-out 1・fan-in 15・LCOM4 2、watch.py は fan-out 5・fan-in 0・LCOM4 1。import の輪は前後とも 0。引数の数の最大（stages.py の check 8）も前後で同じ
  - メモ: 悪化したもの・目標に届かないものは無い。全体の関数の数は 375 → 388、CC の平均は 6.85 → 6.66
- [x] T4: tests/test_lower_modules_equivalence.py の EXPECTED を、値を変えずに 1 ケース 1 行の形に詰め、PR の追加を +1,000 行の内に収める [R3]
  - メモ: 差分の追加が +1,484 行で、CLAUDE.md の +1,000 行の目安を超えた。大半は EXPECTED の整形（約 700 行）なので、値と比べ方は変えず、行の形だけを変える
