# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3, R4]
  - メモ: base で落ちることを確かめてから commit する
  - メモ: R1 は、同じ transcript と meta.json で、subagent の transcript（jsonl）の mtime だけを変えても件数が変わらないことを見る（meta.json の mtime ではなく jsonl の mtime を動かす）
- [x] T2: 根本の原因を直す [R1, R2, R3, R4]
  - メモ: 否定された仮説から足したコードは戻す
  - メモ: autopilot.py は 3 本目の子のマージの後で 1500 行ちょうど（spec の影響範囲の 1493 行は古い）。行が増えるなら、挙動を変えない別の commit で先に done_anomalies を transcript.py に移してから直す
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R2, R3, R4]
  - メモ: 洗い出し: subagent の transcript の mtime で走っているかを決める箇所は stop.py の _running（待ちの release・timer の判定）だけ。当てない。理由: 現在時刻に対する今生きているかの判定で、過去の発言の時点を問う数え方と違い、数える時点で結果が変わってよい。止める・放すの判定を変えるのは spec の非目標（stop.py の判定は変えない）
  - メモ: 洗い出し: overnight.py の launch の fallback（transcript が無いとき meta.json の mtime）と deploy.py の deploy_floor（awaits.jsonl の mtime）は、走っていたかの判定ではなく起動・待ちの時刻の下限なので当てない
  - メモ: 洗い出し: anomalies を読む側は morning.py（done の後の state.json を読むだけ）と building.py（anomaly_asks を anomalies と同じく history に移して消す。T2 で済み）で、ほかに anomaly_asks を持ち回す箇所は無い
- [ ] T4: block の経路でも、Stop hook が控えた発言を判定し直してから朝の報告に出す [R2]
  - メモ: 評価役の high。cmd_block（autopilot.py:1172-1182）は morning.notify(d) の前に anomalies を done_anomalies(s, session_transcript()) で判定し直していない。done と同じく判定し直してから save_state する
  - メモ: 再現は .autopilot-qa/test_block_probe.py（Stop で 2 件を控える → agent が発言の後に行を書く → block → morning.report が「承認後に人へ問い 2」を出す）。同じ形のテストを tests/ に足し、先に落ちることを確かめてから直す
  - メモ: .autopilot-qa/ の中は変えない（評価役の再実行に使う）
