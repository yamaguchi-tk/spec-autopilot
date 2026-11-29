# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->

- [ ] T1: autopilot.py に `sys.modules` の添字と変数の `__import__` が無いこと、premises.py・rootcause.py・consent.py が入口のモジュール（lineup・overnight・autopilot・light・goal）を import せず、premises.check・rootcause.consent がモジュールの引数を受けないこと、移した名前が premises.py・consent.py に定義され autopilot.py に定義し直されていないことを確かめるテストを tests/test_import_layers.py に先に足し、`sys.modules` の数の期待（156-159・254）を 0 に、変数の `__import__` の期待（207・250）を空に直して落ちることを確かめ、前提の節の文法・at_start・_RANGE（RANGE に改名）を premises.py に、adr_error を consent.py に中身を変えずに移し、premises.check・rootcause.consent のモジュールの引数を外して名前の持ち主から import し、autopilot.py の振り分けで goal を名指しし、light.py:41 の adr_error を consent から使い、tests/test_autopilot.py:3163・3170 の差し替え先を premises.at_start に向け直す [R1, R2, R3, R4]
  - メモ: 測る道具は利用者の skill の置き場の refactor-metrics にある。着手の commit を `--base` に渡して前後を比べる。light.py:41 の ap.adr_error は consent.adr_error に向け直し、light.py で `import consent` する
