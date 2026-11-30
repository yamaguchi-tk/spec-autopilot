# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: light.py approve が、申告の大きさ M の spec を、承認の起点の後の相談役 2 段の記録（advisor_approval.reply_errors）と、QA の書き込み先が空・未確認の前提が無いことで通し、承認者を相談役の印で記録する。S は今のまま、S・M 以外は ERROR。どちらの大きさでも scope_sha256 を残し、block の後に `approve --by-advisor` で承認し直せて light の印を保つ [R1, R2, R3, R4]
  - メモ: 門と記録はどれも cmd_approve の 1 か所にまとまるので、タスクを分けない
- [ ] T2: SessionStart の相談役の規則の (3) の場面に軽量フローの M の承認を足して 5 つにし、fable-advisor とその段（-high・-opus）の `承認:` の欄と fable-advisor の description に同じ場面と `可` の条件を足す [R5, R6]
