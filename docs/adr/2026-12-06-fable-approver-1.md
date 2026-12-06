# ADR: 壁打ち中の spec の最初の承認を、approve --by-advisor で受ける

- 日付: 2026-12-06
- 状態: Accepted
- spec: docs/specs/2026-12-06-fable-approver-1

## Context
親の spec（docs/specs/2026-12-06-fable-approver）の R1・R2。approve の --by-advisor は block の後の承認し直しと目的の spec の子だけを受け、壁打ち中の spec を人の返事が要ると断る（autopilot.py の human_errors）。--goal は --by-advisor と一緒に使えない（goal.refuse_mix）。軽量フローの M の入口は、相談役 2 段の記録を advisor_approval.reply_errors で確かめ、QA の書き込み先と未確認の前提で人に戻す（light_rules.size_errors）。

## 選択肢
1. cmd_approve の --by-advisor の分岐を discovery の spec にも開き、reply_errors で記録を確かめ、人に戻す条件は light_rules の判定を切り出して共用する
2. 新しいサブコマンド（approve とは別の入口）を足す: 承認の後の begin・goal の記録を写すことになり、入口が 2 つになる
- 価値観で退けた: 人に戻す判定を cmd_approve に写す（判定が 2 か所になる。DRY）
- 価値観で退けた: size_errors に iac と許可の形を足して共用する（軽量フローの入口の条件が変わる。非目標）

## Decision
1 を選ぶ。相談役 2 段の判定は reply_errors をそのまま使い、承認者は相談役の印で記録する。

- 直し方: 設計を変える
- 退けた: 要らなくする（既存の軽量フローの M の入口は S・M だけを受け、目的の spec と照合役の確かめが無いので、L の依頼と合意ありの spec の最初の承認の待ちに届かない。承認そのものを省くと、利用者が求めた裏取り〔docs/adr/2026-11-26-advisor-reapproval.md:8〕が無くなる）
- 退けた: 入力の約束を変える（spec の書き方を変えても、approve の門が人の発言を求める）

- 子の分け方: 親の作り方の子 1 のうち、fable-advisor の `承認:` の項の直しを、大きさを M に収めるために次の子 2026-12-06-fable-approver-2 に分けた

## Consequences
- 相談役 2 段が通した壁打ち中の spec は、人の返事を待たずに自走（目的の spec なら子の分割）に入る
- QA の書き込み先・未確認の前提・iac・許可の形の外のコマンドを含む spec は、今までどおり人に示す
