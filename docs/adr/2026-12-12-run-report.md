# runs.jsonl の数え方をコマンドにする

- 状態: 採用
- 日付: 2026-12-12

## 背景
PR #468 で CLAUDE.md に runs.jsonl の数え方を文章で書いたが、独立レビューが 7 巡にわたり端の場合の指摘を出し続けた。runs.jsonl の行に承認の時刻が無く、同じ spec の承認し直しを行から分けられないことが根。

## 決定
- core.log の行に state.json の approved_at を足す
- `autopilot.py runs` を足し、spec ごと・承認ごとに最初の done か block の行の分数を取って足す（承認の後の待ちを足さない）
- 予算は repo の docs/specs/<spec>/spec.md の `- 予算:` の行から読み、読めないものは判定から外して数を出す
- approved_at の無い行は数えない。最初の 5 本は、この直しを手元の plugin に入れた後から数え直す
- 予算を判定できない spec は並べるが、5 本に数えない（PR #468 の「予算の行の無い spec は 5 本に数えない」を引き継ぐ）。spec.md は行の repo 欄（worktree）を先に、無ければ本体の root を読む
- 中央値は、判定できた spec の分数（done と block の分の和）で出し、最小版の spec の「承認から done の分の中央値」もこれで読む
- scripts は 3 本のままにする（test_min_layout）ので、新しいファイルでなく autopilot.py のサブコマンドにする

## 退けた案
- CLAUDE.md の文章で数え方を詰め続ける（端の場合が巡ごとに出る）
- 承認の時刻を at − active_min で逆算する（丸めで数秒ずれ、同じ承認を 2 つに割る）
