# ADR: 自走中に外の原因で止めた spec を、spec を変えていなければ resume で自走に戻す

- 日付: 2026-12-01
- 状態: Accepted
- spec: docs/specs/2026-12-01-cna-2-outside-resume

## Context

親の spec（docs/specs/2026-12-01-cut-needless-approvals）の R3 を受け持つ子。親の分析では、人が中身を変えていない spec を承認し直した例が 5 件以上あり、block の原因は spec の外（差分の外のテストの赤など）にあった。

- 今の `autopilot.py block`（scripts/autopilot.py:1151-1172）は、原因が spec の中か外かを区別しない。block の後に自走へ戻る道は `approve` だけで、block の時刻より後の人の発言か、相談役 2 段の記録を求める（scripts/autopilot.py:1040-1044、1090-1091）
- `autopilot.py resume`（scripts/autopilot.py:1191-1202）は wait の後だけを受け、人の発言を求める
- 承認のときに `begin`（scripts/building.py:31-57）が spec の hash（作り方の節を除く。scripts/building.py:22-28）を記録し、`approve` が `## 自走の範囲` の節の hash を記録する（scripts/autopilot.py:1095）

## 選択肢

1. block に `--outside` の印を足し、印つきの blocked は、承認のときの hash と節の hash が今と同じで、承認の巡の 1 回目なら、resume で人の発言なしに戻す。判定は新しい outside.py に置く
   - 得るもの: spec を変えない外の原因の block は、人も相談役も呼ばずに戻る。hash の比較は既存の記録をそのまま使う
   - 失うもの: block・resume・begin と手順書に手が入る。main が中の欠陥を外の原因と偽る余地が残る（巡に 1 回と hash で狭める）
2. 外の原因の block を作らず、wait で待たせる
   - 得るもの: 新しい印が要らない
   - 失うもの: wait からの resume は人の発言を求めるので、承認し直しの代わりに人の返事が要り、目的に届かない
3. block の後の approve の門を、hash が同じなら通す
   - 得るもの: block を変えない
   - 失うもの: 要件を満たせずに止めた block も、中身を変えずに自走へ戻せてしまう

## Decision

1 を選ぶ。外の原因と中の欠陥を、block を打つ main が印で分け、script が hash と回数で戻せる場合を限る（目的の「無駄な承認を減らす」）。

- 直し方: 設計を変える
- 退けた: 要らなくする（既存の相談役 2 段の承認し直し〔PR 85〕は、block の後に spec を直して相談役に聞く道で、直す所の無い外の原因の block を人なしに戻せない。既存の機能では目的に届かない）
- 退けた: 入力の約束を変える（自走中に main が打つ block は、理由をどう書いても、戻る道が approve の門だけなので人か相談役の承認が要る。理由の書き方の約束では承認し直しは減らない。印を script が読んで道を分ける必要がある）
- 価値観で退けた: approve の門を hash が同じなら通す（要件を満たせない block も素通しし、同じ block が繰り返される）
- 価値観で退けた: 本番が良くないまま `--no-rollback` で打った block も resume で戻す（本番の状態は spec の hash に出ないので、人の確認なしに自走へ戻すと、朝の報告の先頭に出す約束を飛ばせる）

## Consequences

- 外の原因で止めた spec は、spec を変えていなければ main が resume で戻せる。戻せるのは承認の巡に 1 回で、2 回目からは今のとおり承認し直す
- 印の無い block、`--no-rollback` の block、この版より前に承認した spec（節の hash の記録が無い）は、今のとおり承認し直しが要る
- 外の原因の block は history に残り、runs.jsonl の blocks に数えられる
- wait から外の原因で block した spec は、resume で wait に戻る。人の返事は今のとおり wait の resume が求める
- `--outside` の blocked では、block の出力と status の案内が resume を示す
