# Stop hook が同じ turn で 2 回目は止めず、setup が追跡中の state.json を外す

- ADR: docs/adr/2026-12-12-stop-hook-valve.md

## 目的
0.2.0 へ更新した後、業務の repo の main に残っていた phase が building の state.json 5 本を Stop hook が未完了と読み、その repo のどの checkout でも turn を止め続けた（観測した失敗。人が state.json を git の追跡から外す PR で対処した）。0.1.56 の Stop hook には、同じ turn の 2 回目の停止（payload の stop_hook_active が true）では放す「人を閉じ込めないための弁」があり、0.2.0 で外れた。0.2.0 の `/spec-autopilot:setup` は `.git/info/exclude` に書くだけで、既に追跡している state.json には効かない。
人の発言:「弁を戻して」。旧版の state.json を読み分けて飛ばす後方互換は採らない。できあがると、Stop hook が止めるのは各 turn で 1 回だけになり、理由が何であれ人が閉じ込められない。

## 要件
- R1: payload の stop_hook_active が true のとき、check の記録が無い building の spec・qa の済んでいない merged の spec・読めない state.json があっても、Stop hook は block を返さず、block のときと同じ直すコマンドの一覧を systemMessage に入れて放す。
- R2: payload の stop_hook_active が false のとき、Stop hook は今と同じに block を返す。
- R3: 既に git が追跡している `docs/specs/*/state.json` と `docs/specs/*/.state.json.*` がある repo で `/spec-autopilot:setup` の手順 1 のコマンドを root で順に回すと、それらは追跡から外れ（作業ツリーのファイルは残り）、`git status --porcelain` に `??` として出ない。追跡していない repo でも、そのコマンドは失敗しない。
- R4: README.md と commands/autopilot.md の Stop hook の説明は、止めるのが各 turn で 1 回だけであることを書く。

## 物差し
- R1: `python3 -m pytest plugins/spec-autopilot/tests/test_stop_valve.py -q -k r1`
- R2: `python3 -m pytest plugins/spec-autopilot/tests/test_stop_valve.py -q -k r2`（前から通る）
- R3: `python3 -m pytest plugins/spec-autopilot/tests/test_stop_valve.py -q -k r3`
- R4: なし（文書の文で、語の有無を assert するテストは書かない規則）
- 守る: plugins/spec-autopilot/tests/test_stop_valve.py、.github/workflows/*
- 逃げ道の許可: なし

## 非目標
- 旧版（0.1.x）の state.json を読み分けて飛ばすこと
- 2 回目の停止で放した spec を記録すること・数えること
- 業務の repo に残る state.json を消すこと（setup を打つのは人）

## 影響範囲
- 変える: plugins/spec-autopilot/hooks/stop.py:56-57（main）
- 変える: plugins/spec-autopilot/commands/setup.md:7-11（手順 1）
- 変える: plugins/spec-autopilot/README.md:3
- 変える: plugins/spec-autopilot/commands/autopilot.md:12
- 新規: plugins/spec-autopilot/tests/test_stop_valve.py
- 手本: plugins/spec-autopilot/hooks/stop.py:33-37（undecided。続行中は systemMessage で放す）
- 手本: plugins/spec-autopilot/tests/test_min_fixtures.py:175-178（stop_hook）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_min_stop.py plugins/spec-autopilot/tests/test_hooks_entry.py plugins/spec-autopilot/tests/test_merged_phase.py plugins/spec-autopilot/tests/test_stop_valve.py plugins/spec-autopilot/tests/test_context_budget.py -q -n auto

## 制約
- 予算: 60 分
- 想定する脅威: 事故だけ（古い・壊れた記録で人が turn を終えられなくなること）。弁は自走の止めを 1 回に弱めるが、出口は check と merge のまま（green が無ければ merge は打てない）

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時の git repo
- QA の書き込み先:
