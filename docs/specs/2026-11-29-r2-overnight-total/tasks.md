# タスク

<!-- `- [x] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->

- [x] T1: 指標を測る道具のコマンドで、変える前の値を測り、コマンドと結果を記録する [R1, R2]
  - メモ: 前提に書いた値と合うことを確かめる。合わなければ、前提を測った値に直す
  - メモ: 前（53f422db）は 54 関数・合計 360・最大 19・fan-out 10・fan-in 1・LCOM4 3（`uv run -q --with lizard python <refactor-metrics の skill>/scripts/measure.py plugins/spec-autopilot/scripts --json` と lizard の合計。前提と合う）
- [x] T2: 構造を直す [R1, R3]
  - メモ: 既存のテストを書き換えて通さない。挙動を固定するテストを足すなら、先に足して通ることを確かめてから直す
  - メモ: `s.get(k) or []`・`or {}` の 24 か所を overnight.py の got(s, key, empty) 1 本にまとめた。tests/test_overnight_got.py を足した。回帰テストのコマンドは 963 件が通った
- [x] T3: 変えた後の値を同じコマンドで測り、前の値と比べる [R1, R2]
  - メモ: 指標ごとに前と後を並べて書く。悪化したもの、目標に届かないものは、そのまま報告に書く
  - メモ: 後は 55 関数・合計 336（342 以下）・最大 19・fan-out 10・fan-in 1・LCOM4 3・輪 0。`measure.py plugins/spec-autopilot/scripts --base 53f422db` は悪化 0・改善 5（cmd_handoff 18→14、cmd_qa 17→14、cmd_ready 14→13、cmd_merged 14→13、impl_name 16→15）で「移しただけ」は出ない
