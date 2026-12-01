# ADR: 待ち・デプロイ・Stop hook の読み手の 4 件を、各読み手の中だけで直す

- 日付: 2026-12-01
- 状態: Accepted
- spec: docs/specs/2026-12-01-batch-wait-readers
- 親: docs/adr/2026-12-01-open-issues-batch.md

## Context
目的の spec（2026-12-01-open-issues-batch）の R1〜R4（#199・#44・#42・#70）を受け持つ。どれも、夜の自走で待ち・デプロイ・Stop hook の読み手が、誤った件数・案内・失敗を返すもので、読み手は deploy.py・stages.py・overnight.py・hooks/stop.py の 1 関数ずつにある。

## 選択肢
1. 各読み手の中で直す。stage_failures は COMMENT_BLOCK で外してから行に割る。stage_errors が no_deploy を stages.check に渡し、_deployed_error が起点の種類で文を分ける。poll の ci は gh の `no checks reported` で空の一覧を返す。UnreadableAwaits にファイル名と行番号を持たせ、judge がそれで文を作る
2. UnreadableAwaits の文字列を judge の側で正規表現で割る: 文の形に judge が依り、deploy.py の文を変えると壊れる
- 価値観で退けた: await に「未報告」の新しい結果と exit を足す（exit の意味を変えないと Issue が求めている。KISS）

## Decision
1 を選ぶ。

- 直し方: 局所の継ぎ足し
- 退けた: 要らなくする（どの読み手も止める側の判定を持ち、外すと止める判定も消える）
- 退けた: 入力の約束を変える（gh の出力はこちらで変えられず、qa.md・awaits.jsonl の形を変えても、今ある spec のコメントの行や切れた行は残るので、誤りは消えない）
- 退けた: 設計を変える（読み手を 1 つに寄せても、誤りは各読み手の文と入力の扱いにあり、寄せただけでは消えない）

## Consequences
- 待ちの記録が読めないとき、人と見回り役は行を消さずに block で戻すよう案内される
- R3 は本物の「checks が未報告の PR」で確かめられず、Issue 42 の観測を偽の gh に返させて確かめる
