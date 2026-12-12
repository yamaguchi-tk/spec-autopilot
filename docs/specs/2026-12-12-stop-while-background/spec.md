# Stop hook は、背景のタスクが走っている間は turn を止めない

- ADR: docs/adr/2026-12-12-stop-while-background.md

## 目的
0.2 系の Stop hook は、check の記録が無い spec があると、何回目の停止でも block する。main が背景の agent やコマンドの終わりを待って turn を終えようとしても止め、待つ間に block が積み上がる。手元の transcript（2026-12-11 から 12-12 の 14 本）で、spec-autopilot の Stop hook の block は 537 回あり、そのうち 262 回は背景の agent、147 回は背景のコマンドが走っている間だった（観測した失敗）。背景のタスクは終わると main を起こすので、その間に止めても結果は変わらない。
Claude Code は Stop hook の入力に、走っている背景のタスクの一覧（`background_tasks`）を入れる（公式の hooks reference）。人の発言:「4は対応したい」。できあがると、背景のタスクを待つ間は turn が終わり、タスクが終わって main が起きた後の停止では、今と同じに check を求める。

## 要件
- R1: Stop hook の入力の `background_tasks` が配列で、`status` が終わりを表す値（completed・failed・killed・stopped・cancelled）でない要素が 1 つ以上あるとき、Stop hook は、check の記録が無い spec・merged の spec・読めない state.json があっても block を返さない（何も出さずに 0 で終わる）。
- R2: `background_tasks` が無い・空の配列・要素が全部終わりを表す status のとき、Stop hook は今と同じ判定をする（check の記録が無い building の spec があれば block を返す）。
- R3: `background_tasks` が配列でない、または要素が object でないとき、Stop hook は今と同じ判定をする（例外で落ちない）。

## 物差し
- R1: `python3 -m pytest plugins/spec-autopilot/tests/test_stop_while_background.py -q -k r1`
- R2: `python3 -m pytest plugins/spec-autopilot/tests/test_stop_while_background.py -q -k r2`（前から通る）
- R3: `python3 -m pytest plugins/spec-autopilot/tests/test_stop_while_background.py -q -k r3`（前から通る）
- 守る: plugins/spec-autopilot/tests/test_stop_while_background.py、.github/workflows/*
- 逃げ道の許可: なし

## 非目標
- `session_crons`（予定した prompt）を待ちに数えること
- SessionStart と UserPromptSubmit を変えること
- 背景のタスクの種類（shell・subagent など）で扱いを分けること
- 待ちの記録（wait）の仕組みを変えること

## 影響範囲
- 変える: plugins/spec-autopilot/hooks/stop.py:41-58（main）
- 呼び出し元: plugins/spec-autopilot/hooks/stop.sh
- 手本: plugins/spec-autopilot/tests/test_min_stop.py、plugins/spec-autopilot/tests/test_min_fixtures.py:175-178（stop_hook）
- 新規: plugins/spec-autopilot/tests/test_stop_while_background.py
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_min_stop.py plugins/spec-autopilot/tests/test_hooks_entry.py plugins/spec-autopilot/tests/test_merged_phase.py plugins/spec-autopilot/tests/test_min_concurrent.py plugins/spec-autopilot/tests/test_skip_tracked_state.py plugins/spec-autopilot/tests/test_stop_while_background.py -q -n auto

## 制約
- 予算: 60 分
- 想定する脅威: 事故と、main が止めを逃れること。main が長い背景のコマンド（sleep など）を起こすと、その間は止めが外れる。タスクが終わると main が起き、その後の停止では今と同じに止めるので、出口（check と merge）は変わらない。`background_tasks` の status の値の一覧は公式に書かれていないので、終わりを表す値を外す形にする

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時の git repo
- QA の書き込み先: なし
