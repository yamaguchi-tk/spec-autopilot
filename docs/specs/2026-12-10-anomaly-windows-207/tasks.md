# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [ ] T1: 窓・別の id の記録・引用符の中の sleep を、落ちるテストにして先に commit する [R1, R2, R3, R4]
  - メモ: 入口（`autopilot.py anomalies` の CLI）から回す。道具は tests/test_anomalies.py の approve_rows・tool・result・say・agent_rows を使う。R2 は agent_rows で作った記録を、同じ project のディレクトリの別の session id の `subagents/` に移して作る。R4 は since を渡す anomalies と Stop hook の件数が変わらないことを確かめる。commit のメッセージで fix・closes などの直後に Issue の番号を置かない
- [ ] T2: transcript.py の窓・記録の探し方・poll の判定を直す [R1, R2, R3, R4]
  - メモ: 窓は since なしのときだけ作り、since があるときの道は変えない。transcript.py は 467 行で、1500 行の目安の中
