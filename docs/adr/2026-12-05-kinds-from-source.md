# ADR: 問いの種類を通すテストの値を QUESTION_KINDS から読む

- 日付: 2026-12-05
- 状態: Accepted
- spec: docs/specs/2026-12-05-kinds-from-source

## Context
tests/test_question_shape.py の、問いの種類の値を 1 つずつ Stop hook に通すテストは、3 つの値を parametrize に文字で写している。QUESTION_KINDS に値を足しても、足した値を確かめない。PR #338 の評価役が low として残し、人が「lowを修正して」と頼んだ。

## 選択肢
1. parametrize を QUESTION_KINDS から組む
2. 写しを残し、写しと QUESTION_KINDS が同じことを見るテストを足す

## Decision
1 を選ぶ。写しを無くせば、写しを合わせる仕組みが要らない。

- 直し方: 要らなくする
- 価値観で退けた: 2（外せば要らなくなる写しを残し、合わせる仕組みを足す。repo の CLAUDE.md の「止めても結果が変わらない仕組みを外す案を先に検討する」に反する）

## Consequences
テストは QUESTION_KINDS の値をすべて確かめる。値の写しは無くなる。
