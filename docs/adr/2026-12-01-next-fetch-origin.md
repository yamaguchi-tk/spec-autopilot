# ADR: lineup.py next は着手の前に origin を fetch し、失敗しても手元の ref で続ける

- 日付: 2026-12-01
- 状態: Accepted
- spec: docs/specs/2026-12-01-next-fetch-origin

## Context
#227。`lineup.py next` の着手の lint は、手元の `refs/remotes/origin/HEAD` を統合先として大きさを数える（autopilot.py の main_only）。`next` は依る spec の先端が手元に無いときしか fetch しないので、前の spec の PR を GitHub でマージした直後は統合先が古く、前の spec のファイルまで差分に数えて L とし、次の spec を block にする。2026-12-01 の目的の spec の子 4 本がこれで止まった。

## 選択肢
1. `cmd_next` が queued の spec の `start` を呼ぶ前に、その repo で `git fetch --quiet --no-prune origin` を 1 回打つ。失敗は 1 行を出して手元の ref で続ける
2. `start` の中で fetch し、失敗を block の理由に足す: `start` は名前がほかのファイルにも多く当たり、変える範囲が広がる。block の理由に足しても、L の block は人が承認し直す点で同じ
3. fetch に失敗したら着手せずに block にする: オフラインの夜に、統合先が古くても大きさが変わらない spec まで止める
- 価値観で退けた: 大きさの数えを remote の API（gh）に問う形に変える（KISS に反し、gh の無い環境で数えられなくなる）

## Decision
1 を選ぶ。

- 直し方: 局所の継ぎ足し
- 退けた: 要らなくする（人が手で fetch する手順にしても、夜の自走では人がいないので目的に届かない）
- 退けた: 入力の約束を変える（main_only に統合先の commit を渡す形にしても、その commit を手元に持ってくるには fetch が要る）
- 退けた: 設計を変える（大きさの数えを着手の lint から外すと、承認の後に育った spec を着手で止められなくなる）

## Consequences
- マージ直後の `next` で、次の spec が承認のときの大きさのまま着手する
- 1 回の `next` で repo ごとに fetch が 1 回増える（timeout は put_on と同じ 120 秒）
- origin に届かない夜は今までどおり古い ref で数える。L で block になったら、`next` の出力の fetch の失敗の行で見分ける
