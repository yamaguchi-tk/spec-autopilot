# ADR: dispatch の記録に agent の定義の model と effort を残す

- 日付: 2026-12-10
- 状態: Accepted
- spec: docs/specs/2026-12-10-dispatch-effort-33

## Context
既定の実装役の effort を low から high に変えた（#31）が、dispatch の記録には agent の名前しか残らず、名前は変える前と同じなので、前と後を state.json で分けられない（#33）。

## 選択肢
1. dispatch の行に、defined(name) が返す定義の model と effort を足す: handoff が照らし合わせる値と同じものが残る
2. 既定を変えるたびに agent の名前を変える: 名前を名指しする文書・hook・テストを全部直すことになり、変えるたびに費用がかかる
3. handoff で、実際に動いた model と effort（transcript から読む）を記録する: 起動しなかった dispatch や、handoff の前に止まった dispatch には残らない

## Decision
1 を選ぶ。dispatch の時点で、渡した agent の定義の値がそのまま残る。defined は読めなければ (None, None) を返すので、記録は null にして dispatch は断らない（記録を足すだけで、判定は変えない）。defined は UTF-8 として読めない定義で UnicodeDecodeError を上げるので、受ける例外に ValueError を足して (None, None) にそろえる（dispatch が新しく traceback で落ちる道を作らない。handoff は同じ定義で、traceback の代わりに「定義は None」で断る）。

- 直し方: 入力の約束を変える
- 入力の約束: dispatch の行は、渡した agent の定義の model と effort を持つ（読めなければ null）
- 退けた: 要らなくする（記録しないままでは、transcript と reflog が期限で消えた後に前と後を分けられない）
- 価値観で退けた: 2（KISS。名前を変えるたびに、名指しする側をすべて直すことになる）、3（YAGNI。実際に動いた値は handoff が照らし合わせて断るので、記録しなくても違いは残らない）

## Consequences
- 直した後の dispatch は、state.json だけで model と effort を分けられる。直す前の行は今までどおり #33 のコメントの手順で分ける
