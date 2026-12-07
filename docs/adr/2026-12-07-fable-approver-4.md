# ADR: SessionStart の規則で、spec の承認を相談役 2 段に回す

- 日付: 2026-12-07
- 状態: Accepted
- spec: docs/specs/2026-12-07-fable-approver-4

## Context
親の spec（docs/specs/2026-12-06-fable-approver）の R4。子 1〜3 で approve と fable-advisor は、壁打ち中の spec の最初の承認と要件を緩める承認し直しを相談役 2 段で受けるようになった。SessionStart の規則（session_start.py の ADVISE）は、spec を承認するかの問いを (c) として人に問わせ、相談役を回す場面に最初の承認を挙げていない。規則は全セッションに毎回入るので、main はこの文に従って人に spec を示して待つ。

## 選択肢
1. ADVISE・advisor-rule.md・commands/spec.md・README の文を直し、段の文書は次の子で直す
2. 規則の文と段の文書を 1 本の子で直す: 変えるファイルが 7 本で大きさが L になり、1 本で合意できない
- 価値観で退けた: (c) という区分を外す（Stop hook の問いの種類の値〔stop.QUESTION_KINDS〕に「目的を変える決定」があり、門が人を求めたときの問いに使う。非目標）

## Decision
1 を選ぶ。

- 直し方: 要らなくする
- 退けた: 設計を変える（承認の門のコードは子 1〜3 で済んでいる。残る待ちは規則の文が人に問わせることだけで、新しい仕組みは要らない）
- 退けた: 入力の約束を変える（spec の書き方を変えても、規則の文が spec を承認するかの問いを人に問わせる）

## Consequences
- main は spec の承認を相談役 2 段で決め、門が人を求めたときだけ人に示す
- 段の文書は、次の子が直すまで人に示す手順を書いている
