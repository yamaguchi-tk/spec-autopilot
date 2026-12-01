# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: conftest.py で SPEC_AUTOPILOT_TEST_SHARD による振り分けと形の検査を足し、test_shard.py で確かめる [R1, R2, R3]
- [x] T2: workflow の job を matrix で 4 本に分け、test_ci_workflow.py で matrix と env を突き合わせる [R4]
- [x] T3: 振り分けの番号を nodeid で並べ替えた順から取る案を試し、取り下げる [R1, R3]
  - メモ: 実装した後、承認した QA の方向性の R1（無いときの一覧の 1・4・7…番目）と食い違い、ランナーごとに順が違う失敗も観測していないので、コードを T2 の形に戻した。理由は ADR の「価値観で退けた」の行
