# タスク

- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R3, R4, R5]
  - メモ: base で落ちることを確かめてから commit する。R1 は 3 形（別の側だけ・自分の側が古い・名前順の先頭が古い）を `wait_state` と Stop hook の入口（decide）の TIMER_HINT の block で書く。R3 は「agent を見つける かつ glob が 1 回」で書く。R4 は、自分の側が終わっていず別の側が finished の形と、起動より前の finished の写しの形、R5 は自分の側が古い jsonl の形を anomalies で書く
- [x] T2: 根本の原因を直す [R1, R2, R3, R4, R5]
  - メモ: 否定された仮説から足したコードは戻す。R2 の 6 形（meta.json が無いか読めないのに jsonl が新しい形を含む）の別の id の側の形は base でも同じ値のものがあるので、ここで自動テストにする。ALIVE_SEC は transcript.py の 1 つにする（挙動を変えない別 commit）
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R2]
  - メモ: watch.py:128 の quiet も同じ id の側だけを読むが、起こし直しを決める別の判定で観測した失敗が無いので当てない（非目標）。後続の Issue: #433（watch.py の quiet）。overnight.py の launches・advisor_approval.py は session id で探す別の用途なので当てない（非目標）
