# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->

- [x] T1: watch.py の `ap.<名前>`・`autopilot.<名前>` に autopilot.py がほかのモジュールから import した名前が無いことを確かめるテストを tests/test_import_layers.py に先に足して落ちることを確かめ、watch.py の recorded_specs・session_file を session、load_state を state、repo_root を stages から `from <モジュール> import <名前>` で import して名前で使う形に書き換える [R1, R2, R3]
  - メモ: 測る道具は利用者の skill の置き場の refactor-metrics にある。着手の commit を `--base` に渡して前後を比べる。import は sys.path に置き場を足した行の後のトップレベルに置く。host_file の関数の中の `import autopilot` は消す。stop.py の関数に `ap` を渡す呼び出しは変えない
