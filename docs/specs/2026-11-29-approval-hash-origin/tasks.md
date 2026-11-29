# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R3]
  - メモ: base で落ちることを確かめてから commit する。mtime だけ変えた spec・前の版の 4 つの欄の記録で approve が通るテスト。test_consent.py の mtime だけで断るテストと、lint を通さず見せた B から A に戻すと断るテストは、R1 と非目標に合わせて期待を変える
- [x] T2: 根本の原因を直す [R1, R2, R3]
  - メモ: consent.origin をハッシュだけで決め、record は sha256 と at だけを書き、valid は sha256 と at の形だけを見る。否定された仮説から足したコードは戻す
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R2]
  - メモ: 起点を mtime で決めるほかの箇所（advisor_approval.since_of・goal.child_errors）を確かめる
  - メモ: 結果: since_of・child_errors は引数で渡された consent.origin（autopilot.py:946）を使うだけで spec.md の mtime を自分では読まないので、直しは要らない（T2 で同じ直しが届いている）。`git grep mtime` の残りは相談役の記録ファイルの mtime（advisor_approval._written_since）・overnight・watch・stages・deploy の別の用途で、spec.md の起点ではない。子の承認の経路の再現テストだけ足した
- [x] T4: この repo の `.spec-autopilot/protected-paths` に承認の門のコードを載せ、その設定を起点の commit に写した一時 repo で軽量フローの check が止まるテストを足す [R4]
