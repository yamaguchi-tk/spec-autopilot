# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->

- [x] T1: lineup が輪に入らず輪が autopilot・overnight の 2 つであること、autopilot.py と hooks/agent_gate.py が review_errors・review_gate を overnight から呼ばないこと、overnight.py が lineup を import しないこと、review_rules.py が lineup・overnight・autopilot・light を import しないこと、移した名前が review_rules・stages に定義され autopilot.py に定義し直されていないことを確かめるテストを tests/test_import_layers.py に先に足し、輪と import 先の数の期待を直して落ちることを確かめ、overnight.py:55-195 を中身を変えずに review_rules.py に移し、autopilot.py の SPEC_FILES・TASK を stages.py に移し、autopilot.py・hooks/agent_gate.py・overnight.py の呼ぶ先を向け直し、overnight.py:325 を after.after_name にする [R1, R2, R3, R4]
  - メモ: 測る道具は利用者の skill の置き場の refactor-metrics にある。着手の commit を `--base` に渡して前後を比べる。tests/test_input_kinds.py:140-141 は呼ぶ先を review_rules.input_fail_errors に向け直す（期待は変えない）。hooks/agent_gate.py の `import overnight` は prototype_ok・ladder のために残す
