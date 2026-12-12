# Stop hook は、背景のタスクが走っている間は turn を止めない

## 状況
0.2 系の Stop hook は、check の記録が無い spec があると、何回目の停止でも block する。背景の agent やコマンドを待つ間も block が積み上がった（transcript 14 本で 537 回中 409 回）。

## 選択肢
1. Stop hook の入力の `background_tasks` に走っているタスクがあれば block しない（採用）。Claude Code が渡す事実だけで決まり、main の申告に頼らない。タスクが終わると main が起き、次の停止で今と同じに止める。
2. main が `autopilot.py wait` で agent の待ちを記録する。記録は main の申告で、いつでも止めを外せる。散文の手順が増える。
3. 続行中（stop_hook_active）は放す弁を戻す。待ち以外の停止でも止めが弱まる（前の spec で人が退けた）。

## 決定
選択肢 1。`background_tasks` が無い・読めないときは今と同じに止める。
