# ADR: 同じ worktree で後の spec に進んだ後の check を、前の spec の PR の head で判定する

- 日付: 2026-12-10
- 状態: Accepted
- spec: docs/specs/2026-12-10-stacked-spec-check-208

## Context
check のレビューの判定とマージの確認は、worktree の今の HEAD を見る。目的の spec の子を同じ worktree で順に回すと、HEAD が後の spec のブランチに進み、前の spec の check が後の spec の commit を数えて落ちる。12/05〜12/07 に 6 本が「記録の上のずれ」で block になり、どれも PR のコードはレビューの後に変わっていなかった（Issue #208 の 1）。人は、検査を harness の記録ではなく git・PR・CI の実際の状態から判定する方針を選んだ。

## 選択肢
1. 今のブランチが spec の PR の head のブランチと違うときだけ、HEAD の代わりに記録した PR の head で判定する。ブランチの名前は、もう gh を呼んでいる merged と await --kind ci の記録の時点で残す: 得るもの: 後の spec に進んでも、前の spec の check は PR に載ったコードで判定する。ブランチが同じときは今の守りのまま。check は gh を呼ばないので Stop hook の予算に響かない。失うもの: この直しの前に書いた記録にはブランチが無く、その spec は今の判定のまま
2. 子ごとに worktree を分けるよう手順と lineup.py で決める: 得るもの: HEAD がずれない。失うもの: 手順の文は守られないので lineup.py が worktree を作る仕組みが要り、変える部品が増える。目的の spec の子を同じ worktree で回す今の手順（prepare-a.md）と、載せ替えの仕組みを作り直す
3. spec のブランチの起点から先の commit だけを数える: 失うもの: 後の spec は前の spec のブランチから切るので、起点から先に前の spec の commit が入り、どれが誰の commit かを記録から推し量ることになる（記録と現実のずれが残る）
4. 1 と同じ条件で、check の中で gh に PR の head を問い合わせる: 失うもの: check は Stop hook から 20 秒の予算で呼ばれ、gh の遅れや失敗で判定が出ないと止める側に落ちる（止まらないための直しが、止まる道を足す）。review_rules の import の層（stages・deploy だけ）も崩れる

## Decision
1 を選ぶ。PR の head と比べる形は ready（overnight.py:652）にすでにあり、マージされるのは PR の head だけなので、判定する相手として現実に一番近い。条件をブランチの違いに絞るので、同じブランチでの未レビューの変更は今までどおり止まる。

- 直し方: 入力の約束を変える
- 退けた: 要らなくする（check のレビューの判定を外すと、範囲が「PR まで」の spec では ready が回らないので、PR に載ったコードがレビューの後に変わっても止める仕組みが無くなる〔ready は agent がマージする前にだけ回る。overnight.py:640-656〕）
- 価値観で退けた: 手順の文に「子ごとに worktree を分ける」と書くだけ（repo の CLAUDE.md: 散文の規則は守られないので増やさない）
