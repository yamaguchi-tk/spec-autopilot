# Stop hook と anomalies が、agent の記録の写しを 1 つの規則で読む（#421）

## Status
Accepted

## Context
Stop hook の `wait_state`（plugins/spec-autopilot/hooks/stop.py）は、裏で走る agent の記録（`agent-<id>.meta.json`・`agent-<id>.jsonl`）を、今の transcript と同じ session id のディレクトリだけで探す。host は同じ agent の記録を、複数の session id のディレクトリに写す。記録が別の側にだけあると `_running` は False を返し、agent が走っているのに「待ち中なし」になる。#207 で anomalies に足した `transcript._agent_file` は、自分の側を先に読み、無ければ名前順の先頭を読むので、古い写しを読みうる。手元では、自分の側に写しがあるのに別の側のほうが新しい起動が 2,982 件、自分の側に無く名前順の先頭が古い起動が 30 件あった（後から数えた件数）。meta.json も写され、写しの mtime は写した時刻になりうる。

## Decision
- 直し方: 設計を変える
- 記録の探し方と終わりの判定を transcript.py の 1 か所にまとめ、Stop hook と anomalies が同じ規則で読む。規則は 2 つ: jsonl は同じ名前の写しのうちいちばん大きいもの（大きさが同じなら更新が新しいもの、それも同じなら path が後のもの）を読む。jsonl は追記だけで、写しは写した時点の中身なので、いちばん大きい写しが中身もいちばん新しい（手元の 1,953 組のうち 1 組で、古い中身を後から写した写しの更新がいちばん新しかった）。meta.json も同じ規則で選ぶ（finished と終わっていない写しが混ざる手元の 3 組は、どれも大きい側が finished）。終わった時刻は、選んだ meta.json が finished なら、中身が同じ写しのうち更新がいちばん古いものの mtime にする（写した時刻でずらさない）
- 写しは、同じ project の `*/subagents/agent-*` を st ごとに 1 回だけ glob した索引から引く（agent が多い transcript でも予算の中に収める）
- 退けた: 要らなくする（待ちの判定は、走っている agent の間に turn を止めないために要る）
- 退けた: 入力の約束を変える（記録を書く場所は host が決め、この repo からは変えられない）
- 退けた: 局所の継ぎ足し（Issue の案。Stop hook も `_agent_file` の今の選び方で読む。古い写しを読み、目的の「どの側にあっても」に届かない。相談役が 3 回、写しの形ごとに否とした）
- 価値観で退けた: Stop hook だけの探し方と判定を stop.py に書く（DRY。#207 と #421 が分かれたのは、同じ入力を 2 か所で読んでいたため）
- 価値観で退けた: 1 つずつ glob し、ループの中で deadline を見て止める（走っている agent を探し切れずに「待ち中なし」に倒れうる）

## Consequences
- 記録が自分の側だけにあるときの判定と件数は変わらない
- 中身が同じ finished の meta.json が再開の前後で書かれた形は、終わった時刻が起動より前になり、Stop hook は待つ側に倒れる。jsonl が ALIVE_SEC を過ぎれば解ける
- meta.json が無いか読めないときは、今と同じく Stop hook は走っていないとする
- meta.json と jsonl を別々に選ぶので、別のディレクトリの組になりうる。どちらも中身のいちばん新しい側なので、そのまま使う
- 索引は 1 回の呼び出しの間だけ使い回すので、その間に別の側に書かれた新しいファイルは見えない。次の停止で読む
- 同じ project の別の session に同じ agentId の記録があれば、それを読む。agentId は起動ごとに host が振り、再開は同じ agent の記録を続ける
