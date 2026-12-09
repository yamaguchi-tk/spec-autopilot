# ADR: #410 の 3 本目も stages.loads で JSON を読む

- 日付: 2026-12-10
- 状態: Accepted
- spec: docs/specs/2026-12-10-json-recursion-410-3

## Context
#410 の 1 本目（PR 417、docs/adr/2026-12-10-json-recursion-410.md）と 2 本目（PR 418、docs/adr/2026-12-10-json-recursion-410-2.md）は、scripts/stages.py の loads で 18 か所を直した。残りは deploy._awaits・deploy.await_record・stop.scan の 3 か所で、どれも ValueError だけを受ける。

## 選択肢
1. 3 か所の json.loads を stages.loads に替える: 読み手の今の ValueError の受け口がそのまま受ける。1 本目・2 本目と同じ約束
2. 3 か所の受け口にそれぞれ RecursionError を足す: 次の読み手でまた漏れる

## Decision
1 を選ぶ。1 本目の ADR の決定（読む源で包み、読み手の受け口を変えない）をそのまま当てる。deploy.py は先頭で stages を import 済み。stop.py は scripts を sys.path に足して関数の中で import する形を使っているので、scan の中で stages を import する。

- 直し方: 入力の約束を変える
- 入力の約束: JSON の文字列は stages.loads で読み、読めない形は ValueError で上げる（1 本目と同じ）
- 退けた: 要らなくする（json.loads のままでは深い入れ子の記録 1 つで、待ちの記録を読む門が人に戻す文を出せず、Stop hook が transcript 全体を待ちなしと扱う）
- 価値観で退けた: 2（DRY。1 本目と同じ理由）

## Consequences
- 3 本目のマージで、#410 が挙げた読み手はすべて深い入れ子を壊れた JSON と同じ扱いにする。Issue #410 は 3 本目の PR の `Closes #410` で閉じる
