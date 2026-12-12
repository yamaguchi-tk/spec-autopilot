# Stop hook と SessionStart は、git が追跡している state.json を読まない

- ADR: docs/adr/2026-12-12-skip-tracked-state.md

## 目的
0.2.0 へ更新した後、業務の repo の main に追跡されて残っていた旧版の state.json（phase が building の 5 本）を Stop hook が未完了と読み、その repo のどの checkout でも turn を止め続けた（観測した失敗。人が state.json を git の追跡から外す PR で対処した）。0.2.0 では state.json は git に入れない約束で、追跡されている state.json は、どの checkout も今進めていない spec の記録である。
人は、続行中は放す弁を戻す案と比べて、自走の止めを弱めず、setup も変えずに済むこの案を選んだ（「案 B で」）。旧版の形を読み分ける後方互換は採らない。できあがると、追跡された古い記録が残る repo でも、Stop hook は止めず、SessionStart も表示しない。

## 要件
- R1: `docs/specs/<x>/state.json` を git が追跡している（index にある）とき、その spec は phase が building か merged でも、中身が読めなくても、Stop hook の block の理由と SessionStart の表示に出ない（その spec だけなら Stop hook は block を返さない）。
- R2: 追跡していない state.json の building の spec に今の HEAD の check の記録が無いとき、Stop hook は今と同じに block を返す。
- R3: root が git の repo でない、または `git ls-files` が失敗したとき、Stop hook と SessionStart は今と同じ判定（どの state.json も追跡していないものとして読む）をする。

## 物差し
- R1: `python3 -m pytest plugins/spec-autopilot/tests/test_skip_tracked_state.py -q -k r1`
- R2: `python3 -m pytest plugins/spec-autopilot/tests/test_skip_tracked_state.py -q -k r2`（前から通る）
- R3: `python3 -m pytest plugins/spec-autopilot/tests/test_skip_tracked_state.py -q -k r3`（前から通る）
- 守る: plugins/spec-autopilot/tests/test_skip_tracked_state.py、.github/workflows/*
- 逃げ道の許可: なし

## 非目標
- 旧版（0.1.x）の state.json の形を読み分けること
- Stop hook に続行中は放す弁を戻すこと（人が退けた）
- setup を変えること・業務の repo の state.json を消すこと
- 中身の壊れた追跡していない state.json での閉じ込め（観測していない）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/core.py:161-172（scan_specs）
- 呼び出し元: plugins/spec-autopilot/hooks/stop.py:45、plugins/spec-autopilot/hooks/session_start.py:38、plugins/spec-autopilot/scripts/core.py:181（active_specs）
- 新規: plugins/spec-autopilot/tests/test_skip_tracked_state.py
- 手本: plugins/spec-autopilot/scripts/core.py:36-37（git）
- 手本: plugins/spec-autopilot/tests/test_min_stop.py、plugins/spec-autopilot/tests/test_min_fixtures.py:175-178（stop_hook）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_min_stop.py plugins/spec-autopilot/tests/test_hooks_entry.py plugins/spec-autopilot/tests/test_merged_phase.py plugins/spec-autopilot/tests/test_session_start_errors.py plugins/spec-autopilot/tests/test_min_concurrent.py plugins/spec-autopilot/tests/test_skip_tracked_state.py -q -n auto

## 制約
- 予算: 60 分
- 想定する脅威: 事故だけ（古い記録で人が turn を終えられなくなること）。0.2.0 の記録を誤って commit すると hook はその spec を見なくなるが、出口は check と merge のまま（green が無ければ merge は打てない）

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時の git repo
- QA の書き込み先:
