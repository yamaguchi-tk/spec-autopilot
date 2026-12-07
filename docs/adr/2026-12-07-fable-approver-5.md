# ADR: /autopilot の段の文書で、spec の最初の承認を相談役 2 段に回す

- 日付: 2026-12-07
- 状態: Accepted
- spec: docs/specs/2026-12-07-fable-approver-5

## Context
親の spec（docs/specs/2026-12-06-fable-approver）の R4 の残り。子 1〜3 で approve は、discovery の spec の最初の承認（`--goal` を含む）と、満たすかを `全部` から `一部` に動かす承認し直しを相談役 2 段の記録で受けるようになり、子 4 で SessionStart の規則と /spec の壁打ちの道がその形になった。/autopilot の段の文書（b-agree.md・prepare-a.md・return.md）は、spec を人に示して承認を待つ手順と、最初の承認と満たすかを下げる承認し直しを人に回す文を書いたまま。main は段の文書に従うので、/autopilot では今も人を待つ。

## 選択肢
1. b-agree.md の B の 4 を相談役 2 段と approve --by-advisor に替え、prepare-a.md・return.md をそれに寄せる。B の 3 の承認の前の相談（IaC の初回の apply・人の名指し）は B の 4 の相談にまとめる
2. 1 と同じだが、B の 3 の承認の前の相談を別に残す: IaC の初回の apply を含む spec では、同じ spec で 2 段の相談を 2 回回し、費用と待ちが倍になる
- 価値観で退けた: まとめて承認（`--queue`）も相談役に任せる（人が子を全部見てから承認したいと言ったときだけ選ぶ手順で、人の承認が目的。非目標）

## Decision
1 を選ぶ。

- 直し方: 要らなくする
- 退けた: 設計を変える（approve の門は子 1〜3 で済んでいる。残る待ちは段の文書が人に示させることだけで、新しい仕組みは要らない）
- 退けた: 入力の約束を変える（spec の書き方を変えても、段の文書が spec を人に示させる）

## Consequences
- /autopilot でも、spec の最初の承認（目的の spec を含む）と要件を緩める承認し直しは相談役 2 段で決まり、門が人を求めたときだけ人に示す
- IaC の初回の apply を含む spec は、相談役 2 段を回した後に approve の門（iac）が人の返事を求めるので、今どおり人に示す
