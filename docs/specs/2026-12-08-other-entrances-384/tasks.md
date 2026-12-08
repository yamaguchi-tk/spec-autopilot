# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1]
  - メモ: base で落ちることを確かめてから commit する
- [x] T2: 根本の原因を直す [R1, R2]
  - メモ: 否定された仮説から足したコードは戻す
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1]
  - メモ: light.py の approve・wait からの resume・done の後の approve は非目標（ADR の選択肢 3）。return.md:16 の resume が断ったときの案内に、ほかの spec が自走中の断りは承認し直さず、その spec が done か block になってから lineup.py next より先に resume し直すと足す（context-budget.json の return.md の上限を足した字数だけ上げる）
