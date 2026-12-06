# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->

- [x] T1: 依る spec の着手の時点で数えた大きさ L を、size_errors が ERROR でなく SPLIT_PR の NOTE にし、lineup.py の start がその NOTE を `NOTE: ` を付けて出力に出す。ほかの ERROR は今までどおり block にする（テストは tests/test_lineup.py の dependent の隣に足す） [R1, R2]
  - メモ: 評価役の low（1 巡目）: R2 のテストは `- 変える:` のパスの誤りで size_errors が大きさを数える前に返るので、変更の前でも通る。前提の `  - path:` を依る spec の先端に無いパスにするケースを足し、base では理由に「大きさ L の spec は 1 本のまま合意しない」が入り、tip では入らないことを確かめる
