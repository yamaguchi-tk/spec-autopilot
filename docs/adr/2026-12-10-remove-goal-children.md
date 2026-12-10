# 目的の spec と子の spec の仕組みを外す

- 状態: 提案
- spec: docs/specs/2026-12-10-remove-goal-children/spec.md

## 背景
人の方針は「人が出す要件には最終の形しかなく、途中で細かく刻むのはエージェントの都合」で、人が承認するのは要件を書いた spec 1 本、分けるのは PR の単位だけにする。12/04 以降の runs.jsonl の done の行の blocks のうち約 10 件が、目的の spec と子の spec の仕組み（依る spec の連鎖、名前で決められない依る spec、子を同じ worktree で順に回した HEAD・記録のずれ、子のブランチでの承認し直し）から来ている。

## 決定
- `approve --goal`・`lint --goal`・state.json の `goal`・`goal` サブコマンド・`goal.py` の全体・子の承認（`approve --queue --by-advisor` の子の経路）・Stop hook の目的の spec の求め・`- 親 spec:`・`- 親の要件:` を外す。
- `- 依る spec:` と `--queue`（まとめて承認・自走中の承認し直しの行列）は残す。goal.py を import せず、子と関係なく使われるため。
- 互換の仕組み（古い state.json の `goal` を読む・子の承認を残す）は足さない。
- 直し方: 要らなくする

## 退けた案
- 退けた: 依る spec も一緒に外す（まとめて承認の経路と自走中の承認し直しが使い、1 PR 1 課題を超える。外すかは別に測って決める）
- 価値観で退けた: 古い goal の記録を読む互換の層を残す（CLAUDE.md の互換レイヤーを足さない）
- 退けた: 目的の spec を残し子の運び方だけを直す（block の約 10 件の元の、子を分ける手順そのものが残る）
