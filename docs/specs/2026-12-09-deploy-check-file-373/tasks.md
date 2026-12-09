# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3, R4]
  - メモ: base で落ちることを確かめてから commit する。手本は tests/test_overnight.py:171-195
- [x] T2: 根本の原因を直す [R1, R2, R3, R4]
  - メモ: 否定された仮説から足したコードは戻す。tests/test_deploy_equivalence.py の EXPECTED の期待値も新しい判定に直す。判定は 2 段に保つ: (1) `.yml`/`.yaml` で終わる名前はファイル名・パスの集合だけで決める（overnight.py:142 の WORKFLOW_FILE と同じ正規表現）、(2) それ以外は表示名の当たるファイルの数 0・1・2 以上で決める。幹の案内は幹→ファイルの一覧にし、同じ幹のファイルが 2 つあれば全部挙げる。lint の glob（`*.y*ml`）は `.yml`/`.yaml` だけにそろえる
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1]
  - メモ: await（overnight.py）の照合は非目標。workflow の名前を読むほかの箇所を探す
  - メモ: 結果は、workflow の名前を読む箇所は deploy.py の workflow_names だけ（grep で scripts・references・templates を探した。references・templates に表示名の照合の記述は無い）。同じ直しを当てる先は無い
- [x] T4: 評価役の low 2 件を直す（変えたファイルの中の書き方） [R2, R3]
  - メモ: (1) WORKFLOW_FILE の定義が deploy.py:87 と overnight.py:143 に 2 つある。overnight.py は deploy から import しているので、overnight.py の定義を消し、deploy の WORKFLOW_FILE を import する（照合の挙動は変えない）。(2) deploy.py:107・115 の誤りの文が「.github/workflows の2 つのファイル」と表示される。「の」と「2」の間に空白を入れる
