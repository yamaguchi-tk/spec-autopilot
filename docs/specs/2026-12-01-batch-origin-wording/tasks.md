# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1]
  - メモ: base で落ちることを確かめてから commit する
  - メモ: QA の方向性の 4 つの形（依る spec の着手・依る spec の無い lint・着手の前に block した依る spec の lint・新しく作る repo の依る spec の着手）を見る
- [x] T2: 根本の原因を直す [R1, R2]
  - メモ: 否定された仮説から足したコードは戻す
  - メモ: 起点の種類の語は keyword-only 引数で、既定値は「init の時点」（tests/test_import_layers.py が premises.check の位置引数の並びを固定している）
  - メモ: autopilot.py は 2 本目の子のマージの後で 1500 行ちょうど。行が増えるなら、挙動を変えない別の commit で先に関数を下の層（premises.py など）に移してから直す
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R2]
  - メモ: 当てた: references/existing-repo.md:18 の「init の時点の commit から今の作業ツリーまでの差分」（大きさの差分も start が起点で、依る spec の着手では依る spec の先端）
  - メモ: 当てない: agents/autopilot-spec-checker*.md の「新規: のパスが init の時点に無いか」（影響範囲に無く、同じ文が依る spec の場合を別に書いている役の説明）、commands/autopilot.md:87（R2 で変えない）・146・148 と README.md:20 と light.py（軽量フローの判定の起点で非目標）、autopilot.py:447・premises.py:82（照合の ERROR でない文）、docstring・コメント
