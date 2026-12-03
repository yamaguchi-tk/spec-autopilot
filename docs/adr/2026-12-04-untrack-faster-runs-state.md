# ADR: main が追う実行の記録 2 件を git の追跡から外す

- 日付: 2026-12-04
- 状態: Accepted
- spec: docs/specs/2026-12-04-untrack-faster-runs-state

## Context
実行の記録は PR 238 から docs/specs/.gitignore で無視しているが、その後の commit が faster-runs の state.json（phase は discovery のまま）と cna-6 の awaits.jsonl を入れた。.gitignore は追われているファイルには効かないので、新しい worktree に faster-runs の古い記録が写り、SessionStart が「壁打ち中」として出し続ける。

## 選択肢
1. init の NOTE のコマンドで 2 件を index から外して commit する
2. faster-runs の state.json を done の中身に書き換えて commit する
3. init が追われている記録を自分で index から外す

## Decision
1 を選ぶ。仕組みを足さず、すでにある NOTE の手順を 1 回回すだけで直る。

- 直し方: 要らなくする
- 価値観で退けた: 2（実行の記録を git で持たない PR 238 の決定に反し、次の更新でまたずれる）
- 価値観で退けた: 3（init が index を変えないのは、人の commit に勝手に混ぜないため。観測した失敗は 2 件で、手で 1 回外せば足りる。YAGNI）

## Consequences
新しい worktree には 2 件が写らない。すでにある worktree は main を取り込むときに写しが消えるか、手元で直した写しがあれば取り込みが止まる。
