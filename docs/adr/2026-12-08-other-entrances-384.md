# ADR: 外の原因の block からの resume は、ほかの spec が自走中なら断る

- 日付: 2026-12-08
- 状態: Accepted
- spec: docs/specs/2026-12-08-other-entrances-384

## Context
#382（PR 385）は、block の後の承認し直しを、同じセッションでほかの spec が自走中なら行列に入れる形にした。壁打ち中と done の後の承認は、人が別々に承認した spec を Stop hook が spec ごとに判定する形を既存のテストが前提にしているので、変えなかった（plugins/spec-autopilot/scripts/waits.py:40-44）。その独立レビューが、同じセッションで 2 本を building にする入口として light.py の approve・wait からの resume・外の原因の block からの resume・done の後の approve を挙げた（Issue #384）。外の原因の block からの resume は、手元で 2 本が building になることを再現した。

## 選択肢
1. 外の原因の block からの resume だけを、ほかの spec が自走中なら断る: #382 の境界（block の後に自走へ戻る入口）に合う。断った spec は、自走中の spec が終わった後に main が resume し直す
2. 外の原因の block からの resume を、ほかの spec が自走中なら行列に入れる: 着手は lineup.py next に任せられるが、着手の begin が承認の巡を始め直し、「外の原因の resume は承認の巡に 1 回だけ」の数え方を戻してしまう
3. 4 つの入口すべてに当てる: 2 本同時の自走を全部塞ぐが、壁打ち中・done の後・人の発言が要る入口を変えると、#382 で残すと決めた形（人が別々に承認した spec の同時の自走）を壊す

## Decision
1 を選ぶ。#382 の境界の残りの 1 つの入口を、行数を増やさずに塞ぐ。

- 直し方: 局所の継ぎ足し
- 退けた: 要らなくする（lineup.py next が外の原因の block の間に着手しないようにすると、夜の行列が外の原因の間ずっと止まる）
- 退けた: 入力の約束を変える（main に「resume の前に status を見る」と書く散文の規則は、守られないので増やさない〔CLAUDE.md の原則〕）
- 退けた: 設計を変える（building に入る入口を 1 か所に寄せる作り直しは、#382 の境界で残す入口まで変える）
- 価値観で退けた: 4 つの入口すべてに当てる（#382 の境界。waits.py:40-44 の docstring に書き、人がマージした PR 385 の形を壊す）

## Consequences
- 外の原因の block からの resume は、ほかの spec が自走中なら断られ、a は blocked のまま残る。`CLI status` と朝の報告に resume の案内が残る
- 断った spec を自動で戻す仕組みは無い。自走中の spec が終わった後に main が resume し直す
- light.py の approve・wait からの resume・done の後の approve は、今までどおりほかの spec が自走中かを見ない
- 断る条件は #382 と同じく phase（blocked）で決め、行列から来たかは見ない。行列の外で別々に承認した spec の外の原因の block も、ほかの spec が自走中なら resume が断る。境界を行列から来た印（queued_from）にするかの決め直しは別の Issue にする
