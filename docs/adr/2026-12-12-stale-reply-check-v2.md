# ADR: PR のスレッドで名指しした commit の直しが全部消えたら、0.2.0 の check を通さない

- 日付: 2026-12-12
- 状態: Accepted
- spec: docs/specs/2026-12-12-stale-reply-check-v2
- 前の決定: docs/adr/2026-12-12-stale-reply-check.md（0.1.x の ready と merged に入れた。0.2.0 への作り直しで消えた）

## Context
0.1.x では、gh を読む ready（マージの前）と merged（マージの記録）に検査を置いた。0.1.x の check は gh を呼ばない作りだったためである。0.2.0 では check が `gh pr checks` で CI を読み、merge は今の HEAD の check の green が無いと打たない。判定そのもの（名指しした commit の足した行が HEAD で全部減ったら止める。1 行でも減ったら止めると誤検知が数倍になる）は 0.1.x の測定のまま変えない。

## 選択肢
1. check に入れる: 得るもの: check 1 か所で、マージ（green が要る）と完了の両方が止まる。失うもの: check が gh を 2 回多く呼ぶ
2. merge に入れる: 失うもの: 範囲が「PR まで」の spec の完了が止まらず、check と merge の 2 か所に判定が分かれる
3. Stop hook に入れる: 失うもの: Stop hook は green の記録だけを読む作り（0.2.0 の R5）を崩す

## Decision
1 を選ぶ。

- 直し方: 設計を変える
- 理由: 0.2.0 では check が完了の唯一の出口で、gh も既に読むので、そこに置けば観測した失敗（main が手順を落とした）を機械で止められる
- 退けた: 要らなくする（実装役にスレッドを渡す手順だけにする。手順は落ちる）
- 価値観で退けた: 返信の文の意味を LLM で読む（KISS。commit の名指しと行の増減で足りる）
