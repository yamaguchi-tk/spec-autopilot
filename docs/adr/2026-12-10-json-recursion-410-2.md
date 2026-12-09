# ADR: #410 の 2 本目も stages.loads で JSON を読む

- 日付: 2026-12-10
- 状態: Accepted
- spec: docs/specs/2026-12-10-json-recursion-410-2

## Context
#410 の 1 本目（PR 417、docs/adr/2026-12-10-json-recursion-410.md）は、scripts/stages.py に loads（JSON を読み、ValueError でない例外を元の型名を書いた ValueError に包む）を置き、transcript・runlog・watch の 6 か所をそれで読むようにした。残りのうち 2 本目の塊は autopilot.py・said.py・overnight.py・advisor_approval.py・preflight.py の 12 か所（try が直に囲む 10 か所と、try の外の overnight.read_launch の 2 か所）で、どれも RecursionError を受けない。

## 選択肢
1. 12 か所の json.loads を stages.loads に替える: 読み手の今の ValueError の受け口がそのまま受ける。1 本目と同じ約束
2. 12 か所の受け口にそれぞれ RecursionError を足す: 次の読み手でまた漏れる

## Decision
1 を選ぶ。1 本目の ADR の決定（読む源で包み、読み手の受け口を変えない）をそのまま当てる。5 つのファイルはどれも stages を import してよい（autopilot・overnight・advisor_approval は先頭で import 済み、preflight は関数の中で stages・deploy を import する形を使っている。said は先頭に足す。stages は carry だけを import するので輪はできない）。

- 直し方: 入力の約束を変える
- 入力の約束: JSON の文字列は stages.loads で読み、読めない形は ValueError で上げる（1 本目と同じ）
- 退けた: 要らなくする（json.loads のままでは深い入れ子の記録 1 つで読み手が RecursionError で止まる）
- 価値観で退けた: 2（DRY。1 本目と同じ理由）

## Consequences
- 2 本目のマージの後は、hooks/stop.py と deploy.py の 3 か所（3 本目）が残る。Issue #410 は 3 本目のマージの後に閉じる
