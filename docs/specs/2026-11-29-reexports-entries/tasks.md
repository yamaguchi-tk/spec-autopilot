# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->

- [x] T1: light.py・lineup.py・overnight.py の `ap.<名前>`・`autopilot.<名前>` の <名前> が autopilot.py に定義のある名前だけで、autopilot.py が scripts のほかのモジュールから import した名前が無いことを確かめるテストを tests/test_import_layers.py に先に足して落ちることを確かめ、3 つのファイルの出し直しの呼び出しを `<持ち主のモジュール>.<名前>` に書き換えて、持ち主のモジュールを `import <モジュール>` で import する [R1, R2, R3]
  - メモ: 測る道具は利用者の skill の置き場の refactor-metrics にある。着手の commit を `--base` に渡して前後を比べる。overnight.py の out の report は `out.report` と書く（morning の report と重なるため）。モジュールの名前が関数の引数・局所変数と重なる箇所（lineup.py:128 の session など）は `from <モジュール> import <名前>` にし、R1 のテストで `<モジュール>.` を使う関数がその名前を束ねていないことも見る
