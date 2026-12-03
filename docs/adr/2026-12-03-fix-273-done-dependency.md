# ADR: 記録に無い依る spec は、同じ置き場の done の spec を引いて承認する

- 日付: 2026-12-03
- 状態: Accepted
- spec: docs/specs/2026-12-03-fix-273-done-dependency

## Context
`approve --queue` は依る spec をセッションの記録から名前で引き、無ければ ERROR にする。done はその spec を記録から外すので、先の子が done になった後に後の子を承認できない（Issue 273）。承認のときに引けた依る spec は対として記録され、記録から外れた後も `lineup.py next` が対から引ける。

## 選択肢
1. 記録に無ければ、後の spec と同じ置き場の同じ名前（`/` を含まず `.`・`..` でもない）の spec を見て、phase が done なら依る spec にする: 変更は queue_lint と enqueue の引き方だけ。別の worktree の done は引けない
2. done の spec を記録に残す: 記録は「自走させる spec」の並びで、Stop hook・見回り役・lineup が読む。意味が変わり影響が広い
3. 記録に無い依る spec の検査を外す: 対が記録されず、lineup が依る spec を引けずに後の spec が待ち続ける

## Decision
1 を選ぶ。直しが 2 つの関数に閉じ、対の記録と着手の仕組みを今のまま使える。別の worktree は非目標にした（state.json は git に載らず読めない）。

- 直し方: 局所の継ぎ足し
- 退けた: 要らなくする（今ある手順は session.record_spec で記録に手で戻すことで、目的の「手で戻さずに承認する」に届かない。検査だけを外すと enqueue が対を記録せず〔autopilot.py:1034-1036〕、lineup が依る spec を引けずに後の spec が待ち続ける）
- 退けた: 入力の約束を変える（記録は approve・resume・adopt で足し done・block で外す対〔session.py:58〕で、done を残すと外す時機が無くなり、done の spec がセッションの記録に際限なく積もる。block の後の承認し直しなど、外れることを前提にした流れも変わる）
- 退けた: 設計を変える（lineup 側で同じ置き場を引くように変えても、その前の approve --queue が queue_lint〔autopilot.py:1004〕で止まり、承認に届かない）

## Consequences
同じ worktree に子を置く目的の spec の流れでは、手で記録を戻さずに承認できる。別の worktree の done の依る spec は今のまま止まる。
