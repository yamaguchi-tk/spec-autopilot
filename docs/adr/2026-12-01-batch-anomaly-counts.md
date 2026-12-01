# ADR: 「承認後に人へ問い」で agent が走っていたかを行の時刻と finished で決め、done が控えを判定し直す

- 日付: 2026-12-01
- 状態: Accepted
- spec: docs/specs/2026-12-01-batch-anomaly-counts
- 親: docs/adr/2026-12-01-open-issues-batch.md

## Context
目的の spec（2026-12-01-open-issues-batch）の R10（#187）を受け持つ。transcript._alive は、人の発言の時点で裏の agent が走っていたかを、数える時点の subagent の transcript の mtime で決める。Stop hook は件数が記録を超えたときだけ state.json に書き、done は記録と数え直しの大きいほうを出す。そのため、agent が 15 分を超えて書かない間の発言は Stop で数えられ、done で数え直すと 0 でも記録の 1 が残る。 親の作り方は子を 3 本（子 1 = R1〜R4、子 2 = R5〜R9、子 3 = R10〜R12）とした。子 2 と子 3 は、lint が影響範囲から大きさ L（変える 8 と 6 以上）と数え、目的の spec の子は M 以下でないと承認できない（commands/autopilot.md の目的の spec の項）ので、子 2 を R5・R7・R8・R9（2026-12-01-batch-approval-texts）と R6（2026-12-01-batch-origin-wording）に、子 3 を R10（2026-12-01-batch-anomaly-counts）と R11・R12（2026-12-01-batch-after-done-docs）に分けた。親の要件はどれも 1 本の子が受け持ち、順は親の子 1 → 子 2 → 子 3 のまま、分けた子は並べた順に続ける。

## 選択肢
1. 走っていたかを、subagent の transcript の行の時刻（発言の後に書いた行があるか、発言の ALIVE_SEC 前より後の行があるか）と meta.json の finished で決める。Stop hook は数えた発言の時刻を state.json に控え、done は読める transcript で控えた発言を判定し直し、走っていたと分かったものを外す。控えの無い前の版の state.json は今までどおり大きいほう
2. done は数え直しだけを出し、Stop hook の記録を使わない: セッションを引き継いだ後は done が前のセッションの transcript を読めず、件数が消える
3. Stop hook は、走っているかが決まらない発言を数えずに持ち越す: 知らせも finished も残さずに消えた agent の間の発言が、永久に決まらない
- 価値観で退けた: 発言ごとの判定の過程を全部 state.json に残す（done が要るのは数えた発言の時刻だけ。YAGNI）

## Decision
1 を選ぶ。

- 直し方: 局所の継ぎ足し
- 退けた: 要らなくする（件数は朝の報告で人が読む自走の異常で、外すと数え漏れも見えなくなる）
- 退けた: 入力の約束を変える（transcript と meta.json の形は Claude Code が書くもので、変えられない）
- 退けた: 設計を変える（選択肢 2・3。数え方を done か Stop hook の片方に寄せると、引き継ぎの後の数え漏れか、決まらない発言が残る）

## Consequences
- 同じ transcript なら、Stop hook と done で走っていたかの判定が同じになる
- 知らせも finished も残さずに消えた agent の間の発言は、行の時刻で決める（数え違いは残りうる）
