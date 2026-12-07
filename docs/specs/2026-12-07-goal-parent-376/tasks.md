# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現テストを足す（人の approve --queue の子が block・done の後に spec.md を失う形、断られた子の要件を直して人が承認する形、light.py approve の子、block の後に要件を直して --by と --by-advisor で承認し直す形）。直す前に落ちることを確かめて commit する [R1, R2, R3, R4, R5]
- [x] T2: 根本の直し。goal.py の parent_record と remember_parent を 1 つの関数（spec.md の親の行が読めれば state.json の parent を書き直し、読めなければ消す）にまとめ、autopilot.py の cmd_approve のすべての承認の道（断った子の道を含み、--queue の分かれ道より前）と light.py の cmd_approve から呼ぶ [R1, R2, R3, R4, R5]
- [x] T3: 同じ種類の箇所を探す（state.json に spec.md の写しを残す・読む箇所で、承認の道によって書かない道が残っていないか）。見つけたら直すかメモに残す [R1, R2, R3, R4, R5]
