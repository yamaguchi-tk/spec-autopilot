# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->

- [x] T1: import の輪が無いこと、autopilot.py が overnight を import しない（関数の中と `__import__` を含む）こと、morning.py が lineup・overnight・autopilot・light を import しないこと、report・task_rows・notify が morning.py に定義され overnight.py・autopilot.py に定義し直されていないことを確かめるテストを tests/test_import_layers.py に先に足し、輪の期待を空に直して落ちることを確かめ、overnight.py の report を呼ぶ順と行の文を変えずに ccn 10 以下の補助に分けて task_rows・notify と一緒に morning.py に移し、overnight.py と autopilot.py の呼ぶ先を向け直す [R1, R2, R3, R4]
  - メモ: 測る道具は利用者の skill の置き場の refactor-metrics にある。着手の commit を `--base` に渡して前後を比べる。autopilot.py は `import morning` にし、`from morning import report` は out.report とぶつかるので使わない。lineup.py:43 とテストの overnight.notify は変えない
- [ ] T2: 評価役の high（R4）を直す。morning.py の `_req_lines`（引数 7）と `_tail_lines`（引数 6）の引数を 5 つ以下にし（merged・rows・stage_parks などを補助の中で d・s から求める）、呼ぶ順（待ちの記録・parked_ops・本番の表示・qa.md・範囲・要件・待ちの数）と行の文を変えず、指標の前後の比べ方（着手の commit 17cac65 を前）で悪化を 0 にする。使っていない `from pathlib import Path`（morning.py:5）も消す [R3, R4]
  - メモ: 評価役の再実行は `python3 .autopilot-qa/check.py && python3 -m pytest plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_rollback.py -q -n auto`
