# ADR: 問いの種類の数を文字で書かない

- 日付: 2026-12-05
- 状態: Accepted
- spec: docs/specs/2026-12-05-kinds-count

## Context
PR #336 で、Stop hook の押し返しの文の値を QUESTION_KINDS から組むようにしたが、値の数「3 つの種類」は文字のまま残った。同じ数の写しが stop.py の docstring、session_start.py の ADVISE、commands/spec.md の問いの書き方の 7 にもある。QUESTION_KINDS を 4 つにすると、数と値が食い違う。人が「lowを修正して」と頼んだ。

## 選択肢
1. 4 か所から値の数を外し、挙げた値を指す言い方にする
2. 押し返しの文の数を len(QUESTION_KINDS) で組み、文書の写しの数は QUESTION_KINDS と突き合わせるテストで守る

## Decision
1 を選ぶ。数は挙げた値から読めるので、書かなければ写しが無くなり、合わせる仕組みも要らない。

- 直し方: 要らなくする
- 価値観で退けた: 2（数の写しを残したまま、合わせる仕組みを足す。外せば要らなくなる仕組みを足すことになり、repo の CLAUDE.md の「止めても結果が変わらない仕組みを外す案を先に検討する」に反する）

## Consequences
押し返しの文と 3 つの写しは、値の数を書かない。QUESTION_KINDS の値の数を変えても、数の食い違いは起きない。値の写しの食い違いは、今までどおり R6 のテストが見る。
