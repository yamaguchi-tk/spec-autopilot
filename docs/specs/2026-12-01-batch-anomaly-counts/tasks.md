# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3, R4]
  - メモ: base で落ちることを確かめてから commit する
  - メモ: R1 は、同じ transcript と meta.json で、subagent の transcript（jsonl）の mtime だけを変えても件数が変わらないことを見る（meta.json の mtime ではなく jsonl の mtime を動かす）
- [x] T2: 根本の原因を直す [R1, R2, R3, R4]
  - メモ: 否定された仮説から足したコードは戻す
  - メモ: autopilot.py は 3 本目の子のマージの後で 1500 行ちょうど（spec の影響範囲の 1493 行は古い）。行が増えるなら、挙動を変えない別の commit で先に done_anomalies を transcript.py に移してから直す
- [ ] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R2, R3, R4]
