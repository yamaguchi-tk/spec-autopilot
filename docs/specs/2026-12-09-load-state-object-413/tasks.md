# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3, R4, R5, R6]
  - メモ: base で落ちることを確かめてから commit する（R1 の「building の spec」は、`[1]` では phase を読めないので「このセッションの記録に載っている spec」の意味。base で落ちるのは R1・R2・R5 のテスト。R3・R4・R6 は base と tip で同じ挙動を求めるので base でも通る）。先に stats が state を import して tests/test_import_layers.py が通るかを確かめる。load_state の単体テスト（3 形で ValueError、文に「state.json が object でない」）を test_lineup_missing_state.py の並びに足す。R1 は hooks/stop.py に停止の入力を渡すテスト（test_lineup_missing_state.py の Stop hook のテストの形）、R2 は CLI の 5 つを 3 形で回すテスト、R6 は hook 3 つを 3 形で回すテスト
- [x] T2: 根本の原因を直す [R1, R2, R3, R4, R5, R6]
  - メモ: 否定された仮説から足したコードは戻す。commit の順: (a) load_state に確かめを足す、(b) 写し 4 か所と load_object を外し goal.py の 7 か所を load_state に戻す（挙動を変えない）、(c) stats.line を load_state に寄せる（深い入れ子の出力が 1 行になるので (b) とは別の commit）。load_state と read_specs の docstring、lineup.py の「dict でない」のコメント（released と 195 行目あたり）も load_state の文にそろえる。`[1]` で AttributeError を期待している既存のテストを tests で洗い、ValueError に変わるものは直す（直したテストの名前を報告に並べる）
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R2, R3, R4, R5, R6]
  - メモ: scripts・hooks で、load_state の結果に isinstance(…, dict) を当てている箇所をほかにも探して外す。state.json を json.loads で直に読む箇所は、agent_gate.problem・consent.record のほかにもあれば、2 本目の spec の材料としてファイルと行を最後の報告に並べる。R6 の agent_gate の base の結果（problem の s.get が try の外で AttributeError を出すときの門の挙動）も 2 本目の再現として報告に残す。session_start の `[1]` の文の型名が AttributeError から ValueError に変わることも報告に 1 行残す
