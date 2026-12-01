# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1]
  - メモ: base で落ちることを確かめてから commit する。QA の方向性の 7 つの場合（数えない 2 つ・断る 5 つ）と、朝の報告の行、軽量フローの M が入口で断られることを、検証役の記録の fixture で置く
- [x] T2: 根本の原因を直す [R1]
  - メモ: 否定された仮説から足したコードは戻す。作り方 1〜5（reply_verdict・reply_errors(session, since, d) が (errors, excused) を返す・child_errors・cmd_approve の excused_unverified・morning.py の _head_lines・advisor_approval.py の冒頭の決め）
- [ ] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1]
