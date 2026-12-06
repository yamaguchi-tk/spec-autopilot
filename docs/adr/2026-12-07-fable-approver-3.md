# ADR: 要件を緩める承認し直しの門を外し、朝の報告に承認を並べる

- 日付: 2026-12-07
- 状態: Accepted
- spec: docs/specs/2026-12-07-fable-approver-3

## Context
親の spec（docs/specs/2026-12-06-fable-approver）の R3・R5。block の後の承認し直しは、満たすかの列が `全部` から `一部` に動くと、相談役 2 段の可があっても人の返事を求める（advisor_approval.fulfil_errors）。この門だけが state.json の fulfil の控えを読む。朝の報告は最後の承認の承認者だけを要約なしで出す（morning._head_lines と state.approver_line）。前の承認の approved_by は history に残る（building.begin）。

## 選択肢
1. fulfil_errors と fulfil の控えを外す。朝の報告は morning.py が history と今の approved_by から承認の行を作る
2. fulfil_errors を残し、`一部` に動いたときは相談役の返答に専用の行を求める: 相談役 2 段の可がすでに要件の緩みを見る（親の ADR の Decision）ので、同じ判断を 2 回求めることになる
- 価値観で退けた: 控えを残して朝の報告に「緩めた要件」を出す（控えを読むのが報告だけになり、親の R5 は承認の行だけを求めている。YAGNI）
- 価値観で退けた: state.approver_line を承認の行の一覧に替える（status の出力も変わる。親の R5 は朝の報告だけ。非目標の外を変える）

## Decision
1 を選ぶ。

- 直し方: 要らなくする
- 退けた: 設計を変える（選択肢 2。相談役が専用の行を書かない返答では、可・反証なしでも門が人の返事を求め、要件を緩める承認し直しの待ちが残る。書かせるには fable-advisor の定義を変える必要があり、それは非目標）
- 退けた: 入力の約束を変える（spec の書き方を変えても、門が人の返事を求める）

## Consequences
- 要件を緩める承認し直しは、相談役 2 段が可・反証なしを返せば人を待たない。範囲の節・巡の上限・軽量フローの大きさの条件は今までどおり人を待つ
- 人は、朝の報告と PR 本文の承認者の行で、相談役の承認し直しを後から読む
- 段の文書と README の承認し直しの説明は、後の子（親の R4）が直すまで、満たすかの条件を古いまま書いている
