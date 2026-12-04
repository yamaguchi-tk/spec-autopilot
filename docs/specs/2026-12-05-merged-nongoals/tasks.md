# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: changed_files に、origin が無い repo と、origin/HEAD がこの spec のブランチを指し spec の commit を含む repo の RuntimeError を足す [R1, R2]
  - メモ: R1 は今のブランチの upstream と比べず、origin/HEAD の指す先と今のブランチの名前だけを比べる（origin/main から切ったブランチは origin/main を追うので、upstream を比べると、起点の無い repo で既定のブランチを取り込んだ形が止まる）
- [x] T2: handoff の行に main_head を残し、merged が main_head の欄の無い古い記録を断る。test_overnight_equivalence の期待値を作り直す [R3]
