# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 窓・別の id の記録・引用符の中の sleep を、落ちるテストにして先に commit する [R1, R2, R3, R4, R5]
  - メモ: 入口（`autopilot.py anomalies` の CLI）から回す。道具は tests/test_anomalies.py の approve_rows・tool・result・say・agent_rows を使う。R2 は agent_rows で作った記録を、同じ project のディレクトリの別の session id の `subagents/` に移して作る。R1 の done・block は `python3 "$P/autopilot.py" done` と `python3 $A done $D` の両方の形で作る。R5 は Agent の input の subagent_type で作る。independent-reviewer が裏で走る間の人の発言を、承認後に人へ問いに数えないことも確かめる。R4 は since を渡す anomalies と Stop hook の件数が変わらないことを確かめる。commit のメッセージで fix・closes などの直後に Issue の番号を置かない
- [ ] T2: transcript.py の窓・記録の探し方・poll の判定・数える agent を直す [R1, R2, R3, R4, R5]
  - メモ: README.md:36 の `anomalies <transcript>...` の説明に、spec ごとの自走の間を数えて足すことと、裏で走った agent は spec-autopilot の agent だけを数えることを書く
  - メモ: 窓は since なしのときだけ作り、since があるときの道は変えない。transcript.py は 467 行で、1500 行の目安の中
