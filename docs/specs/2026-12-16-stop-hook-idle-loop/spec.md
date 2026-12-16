# 進展の無いまま同じ理由で止め続ける Stop hook を、2 回目から放す

- ADR: docs/adr/2026-12-16-stop-hook-idle-loop.md

## 要点
- できあがるもの: Stop hook が、同じセッションを同じ理由・同じ commit・同じ spec の状態で止めるのは 1 回だけになる。
- できないこと: 担当のセッションも、何も進めずに 2 回続けて終わろうとすると放される。spec の担当のセッションは見分けない。
- 例: 実装中の spec があるフォルダを別のセッションが共有していても、止まるのは 1 回で、次は終われる。commit か state.json が変わった後は、また 1 回止まる。

## 目的
観測した失敗（2026-12-16）: 元のセッションが spec を実装している間に、会話を分けたセッションが同じフォルダで質問に答えて終わろうとした。Stop hook は、その spec の check が通っていないことを理由に止め、commit も state.json も変わらないまま同じ文で 20 回以上止め続けた。止められたセッションは実装の担当ではないので、check も block も打てず、短い返事を作り続けた。人の発言:「hookが暴走している？」。直し方の案（1 回止めて、進展が無ければ次は放す。弱点を含む）を示し、人は「修正して」と答えた。

## 要件
用語: 止める理由 = 打つコマンドと spec の組・読めない state.json の一覧・HEAD・それらの spec の state.json の中身。
- R1: 同じセッション（payload の session_id）を前に止めたときと止める理由が同じとき、Stop hook は block を返さず、放す旨の systemMessage を返す。payload の stop_hook_active の値では変えない。
- R2: 前に止めた後に、HEAD・state.json の中身・対象の spec のどれかが変わったとき、Stop hook は今までどおり block を返す。
- R3: 別のセッションを止めた記録では放さない。セッションごとに 1 回は block を返す。
- R4: session_id が無いか形が正しくないとき、記録を読めないとき、記録を書けないとき、Stop hook は今までどおり block を返す。

## 物差し
- R1: `python3 -m pytest plugins/spec-autopilot/tests/test_stop_idle_loop.py -q -k r1_`
- R2: `python3 -m pytest plugins/spec-autopilot/tests/test_stop_idle_loop.py -q -k r2_`（前から通る）
- R3: `python3 -m pytest plugins/spec-autopilot/tests/test_stop_idle_loop.py -q -k r3_`（前から通る）
- R4: `python3 -m pytest plugins/spec-autopilot/tests/test_stop_idle_loop.py -q -k r4_`（前から通る）
- 守る: plugins/spec-autopilot/tests/test_stop_idle_loop.py、.github/workflows/*
- 逃げ道の許可: なし

## 非目標
- spec の担当のセッションを記録して見分けること（セッションを引き継ぐと id が変わる）
- 判定中の例外と stop.sh の扱いを変えること

## 影響範囲
- 変える: plugins/spec-autopilot/hooks/stop.py（main）
- 手本: plugins/spec-autopilot/scripts/core.py（prompt_file。セッションごとの記録の置き場）、plugins/spec-autopilot/tests/test_min_stop.py
- 新規: plugins/spec-autopilot/tests/test_stop_idle_loop.py
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_stop_idle_loop.py plugins/spec-autopilot/tests/test_min_stop.py plugins/spec-autopilot/tests/test_hooks_entry.py plugins/spec-autopilot/tests/test_merged_phase.py plugins/spec-autopilot/tests/test_stop_while_background.py plugins/spec-autopilot/tests/test_stop_background_status.py plugins/spec-autopilot/tests/test_skip_tracked_state.py plugins/spec-autopilot/tests/test_min_ci_wait.py plugins/spec-autopilot/tests/test_context_budget.py -q -n auto

## 制約
- 予算: 60 分
- 想定する脅威: 事故（担当でないセッションの空回り、担当のセッションのうっかりした終了）。放されるために agent がわざと 2 回終わろうとする手抜きは、1 回目の文で促すだけで防がない

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時の git repo
- QA の書き込み先: なし
