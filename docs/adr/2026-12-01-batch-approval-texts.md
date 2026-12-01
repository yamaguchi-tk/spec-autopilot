# ADR: 承認・lint・作り直しの文と判定の 5 件を、各関数の中で直し、autopilot.py は先に行を減らす

- 日付: 2026-12-01
- 状態: Accepted
- spec: docs/specs/2026-12-01-batch-approval-texts
- 親: docs/adr/2026-12-01-open-issues-batch.md

## Context
目的の spec（2026-12-01-open-issues-batch）の R5・R7・R8・R9（#62・#154 の 2 と 4・#24）を受け持つ。直す関数は autopilot.py（cmd_lint・check・cmd_approve・cmd_block・status・cmd_rework）と rootcause.py にある。autopilot.py は 1493 行で、1500 行の目安まで 7 行しかない。 親の作り方は子を 3 本（子 1 = R1〜R4、子 2 = R5〜R9、子 3 = R10〜R12）とした。子 2 と子 3 は、lint が影響範囲から大きさ L（変える 8 と 6 以上）と数え、目的の spec の子は M 以下でないと承認できない（commands/autopilot.md の目的の spec の項）ので、子 2 を R5・R7・R8・R9（2026-12-01-batch-approval-texts）と R6（2026-12-01-batch-origin-wording）に、子 3 を R10（2026-12-01-batch-anomaly-counts）と R11・R12（2026-12-01-batch-after-done-docs）に分けた。親の要件はどれも 1 本の子が受け持ち、順は親の子 1 → 子 2 → 子 3 のまま、分けた子は並べた順に続ける。

## 選択肢
1. 各関数の中で直す。満たすかの列は、承認のとき（合意ありと軽量フロー）に scope_sha256 と同じく state.json に控え、控えと今の列を比べる関数を advisor_approval.py に新しく足して、approve --by-advisor と block・status の案内から呼ぶ。human_errors は変えない（同値のテストが前の写しと突き合わせ、置き場も固定している）。autopilot.py が 1500 行を超えるときは cmd_rework を rootcause.py に移す（挙動を変えない別の commit）
2. autopilot.py の中で直し、1500 行を超えたら後で分ける: 規則（新しい超過を作らない）に反する
- 価値観で退けた: 満たすかの列を承認のハッシュに含めて、変わったら一律に人に戻す（`一部` から `全部` に良くなる直しまで人に戻し、Issue が求めるより広い。YAGNI）

## Decision
1 を選ぶ。控えの無い state.json（この版より前の承認）は、scope_sha256 の無い spec と同じく人に戻す。

- 直し方: 局所の継ぎ足し
- 退けた: 要らなくする（lint・approve・rework の門と文は人と agent が使っており、外すと止める判定も消える）
- 退けた: 入力の約束を変える（spec.md と ADR の書式はほかの spec と人が使っている）
- 退けた: 設計を変える（承認の記録の形を作り替えても、誤りは各文と比べ方にあり、作り替えただけでは消えない）

## Consequences
- まとめて承認する spec では、承認の前の lint に `--queue` を付ければ夜通しの注意が先に見える
- 前の版で承認した spec は、相談役での承認し直しができず、人の返事が要る
