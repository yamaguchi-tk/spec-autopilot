# ADR: tasks.md を読む handoff・dispatch・朝の報告は、コメントを外してからタスクの行を読む

- 日付: 2026-11-30
- 状態: Accepted
- spec: docs/specs/2026-11-30-tasks-comment-rows

## Context
overnight.checked_tasks と morning.task_rows は、複数行のコメントの中の行もタスクとして数える（Issue 182）。check は複数行のコメントの `<!--` の行を形の誤りにして止める。複数行のコメントの中の `[x]` の例の行で、handoff の [x] の検査が通りうる。

## 選択肢
1. checked_tasks と task_rows が、コメントを外してから行を読む。外すのは行の頭から始まり行の終わりで閉じるコメントだけ（stages.OWN_LINE_COMMENT）。COMMENT_BLOCK は行の途中の 1 行のコメントも外し、check が形の誤りにする行を当ててしまう（評価役の指摘）
2. stages.comment_spans の位置を行ごとに突き合わせて飛ばす: 位置の計算が増え、COMMENT_BLOCK と同じ範囲を別の形で読むことになる
- 価値観で退けた: 書き方の例のコメントを雛形から消す（例は書式の案内として残す、と前の事例で決めた〔test_overnight.py:624〕）

## Decision
1 を選ぶ。stages に OWN_LINE_COMMENT を 1 つ置き、checked_tasks・task_rows・朝の報告の qa.md の読みの 3 か所が使い、読み方を 1 つにそろえる（KISS）。example_hint は例の行を探す別の用途なので COMMENT_BLOCK のまま。

- 直し方: 局所の継ぎ足し
- 退けた: 要らなくする（handoff の [x] の検査は、実装役の「[x] にした」を信じないために要る。消せない）
- 退けた: 入力の約束を変える（tasks.md にコメントを書かせない約束にすると、雛形の書式の案内が無くなり、check の書式の検査の文と食い違う）
- 退けた: 設計を変える（読み手を 1 つの関数にまとめると、check の書式の検査〔誤りの行を挙げる〕と戻り値の形が違い、2 つの関数の書き換えより変更が大きい）

## Consequences
- handoff・dispatch・朝の報告は、コメントの外のタスクの行だけを読む
