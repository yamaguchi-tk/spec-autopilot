# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_goal_block.py::test_child_is_approved_after_the_parent_spec_md_is_gone::test_goal_command_lists_the_parent_requirements_after_the_parent_spec_md_is_gone::test_stop_demands_the_requirement_without_a_child_after_the_parent_spec_md_is_gone と cmd: 一時の git repo で親・子 c1 の spec.md を子のブランチに commit して main へ git checkout し、CLI goal が「R1: c1（blocked）／R2: 子なし」を出して「読めない」を出さず、Stop hook が R2 を求め、c2（R2）の approve --queue --by-advisor が queued で通ることを見た |
| R2 | fail | cmd: 親と c1 の spec.md が無い作業ツリーで、blocked の c1 に `overnight.py report`・`notify`・`ready`・`agent` が FileNotFoundError の traceback で終わり、入口に足した判定が try の外にあるため python 3.12・3.13 で権限の無い spec のディレクトリに resume を打つと PermissionError の traceback になった。前の巡の resume・承認し直しは 1 行の ERROR で断る（python3 .autopilot-qa/check.py） |
| R3 | pass | plugins/spec-autopilot/tests/test_goal_block.py::test_stop_does_not_demand_a_child_while_a_blocked_child_left_production_unreverted と cmd: 一時の git repo で c1 の block に no_rollback を足すと Stop hook の出力が {} になり、無いときは decision=block で R2 を求めた |
| R4 | pass | plugins/spec-autopilot/tests/test_goal_block.py::test_stop_does_not_demand_a_child_while_a_spec_of_this_session_waits_for_confirmation と cmd: 一時の git repo で別の spec を CLI wait（wait に kind が無い）にすると、Stop hook の出力が {} になった（wait の前は R2 を求めた） |
| R5 | pass | plugins/spec-autopilot/tests/test_goal_command.py と cmd: prepare-a.md:44 の (4) を grep し、止まったときの順・切る元・依る要件の扱いが書いてあり、return.md:18・26 と Stop hook の no_rollback の扱いに合うことを確かめた |
| R6 | pass | cmd: c-after-done.md:23 を grep し、範囲の終点の括弧に「範囲が「マージ・デプロイ・QA まで」ならデプロイの後の QA」が入っていることを確かめた |
| R7 | pass | cmd: venv で python3 -m pytest plugins/spec-autopilot/tests/ -q -n auto を tip 723dfc99 で回し、3320 passed（failed 0）、exit 0 |
