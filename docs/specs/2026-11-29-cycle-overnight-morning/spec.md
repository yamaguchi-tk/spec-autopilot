# overnight.py の朝の報告と通知を下の層の morning.py に出し、import の輪を無くす

- ADR: docs/adr/2026-11-29-cycle-overnight-morning.md

## 目的
人の発言:「結合度　凝集度　複雑さ 等々の必要なソフトウェアメトリクスを指標にして欲しい」「リファクタの spec」「承認する」「次の子へ進む」「次の子へ進む」「親の基準を緩める」「承認する」「入り口として扱うとどうなる？」「入口として扱う」「承認する」「人として承認する」。親の spec（2026-11-28-metrics-refactor-goal）の R4・R5 のうち、8 本目を受け持つ。overnight の分を 2 本に分けたうちの 2 本目（朝の報告と通知）。

観測: 7 本目（2026-11-28-cycle-overnight-review、PR 140）の後、輪は autopilot・overnight の 2 つで残る。autopilot.py が overnight.py の report（1003）と notify（1004・1028）を `__import__("overnight")` で呼ぶため。report・notify・task_rows は、autopilot.py の名前のうち load_state（state.py）・QA_ROW・requirements（stages.py）だけと stages.TASK を使い、ほかは deploy・ladder・transcript を使う。

できあがったら、scripts の import の輪は 0 になり、autopilot.py は overnight.py を import しない。

## 要件
- R1: plugins/spec-autopilot/scripts を測ったとき、import の輪は 1 つも無い。
- R2: autopilot.py を読んだとき、overnight を import する文（関数の中の import と、名前を文字列で渡す `__import__` を含む）が無く、report・notify を下の層のモジュールから呼ぶ。
- R3: 測ったとき、overnight.py から出した朝の報告と通知を置く下の層のモジュールは、scripts のモジュールを lineup・overnight・autopilot・light から import せず、LCOM4 が 2 以下で、関数の循環的複雑度が警告の目安（10）を超える関数を新しく作らない（overnight.py にあった notify の複雑度は増やさない）。
- R4: テストの全量が通り、overnight.py の report・notify と CLI の done・block の出力（標準出力と、デスクトップの通知に渡す文）を、変える前と後で同じ spec に回した出力が同じで、指標の前後の比べ方（着手の commit を前にする）で、親の R5 のただし書きの autopilot.py の LCOM4 と fan-out を除いて悪化が無く、「移しただけ」と出ない。除いた 2 つの値は前と後を証拠に書く。テストは期待を変えない（tests/test_import_layers.py の輪の期待は、親の R5 のとおり新しい値に直す）。

## 非目標
- overnight.py・lineup.py・light.py・hooks の、autopilot.py の名前を使うほかの呼び出しを向け直すこと（入口は autopilot.py に依ってよい。出し直しの 0 件は R4 の最後の子で判定する）
- lineup.py:43 とテストの overnight.notify の呼び出しを向け直すこと（入口の overnight.py は morning から import した notify を持ち、呼び出しは今のまま動く）
- premises.py・rootcause.py が受ける `sys.modules[__name__]` を直すこと（後の子で扱う）
- 複雑度・凝集度を目標にすること（親の R2・R3 の子で扱う。report を補助に分けるのは、移した先で目安を超える関数を作らないためだけ）
- 挙動・CLI の出力・通知の文を変えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/overnight.py:605-674（report、task_rows）
  - メモ: report（605-658）・task_rows（665-674）を morning.py に移し、overnight.py は morning から notify・report・task_rows を import して使う（impl_name・cmd_report・cmd_notify が使う）。transcript は report だけが使うので import を外す
- 変える: plugins/spec-autopilot/scripts/overnight.py:753-777（notify）
  - メモ: morning.py に中身を変えずに移す
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1002-1004（cmd_done）
  - メモ: `__import__("overnight")` を、トップレベルの `import morning` の morning.report・morning.notify に替える。`from morning import report` は out.report と名前がぶつかるので使わない
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1028（cmd_block）
  - メモ: `__import__("overnight").notify(d)` を morning.notify(d) に替える
- 新規: plugins/spec-autopilot/scripts/morning.py
  - メモ: 朝の報告（report と、ccn 10 以下の補助）・task_rows・notify。deploy・ladder・transcript・stages・state だけを import する
- 変える: plugins/spec-autopilot/tests/test_import_layers.py:109-110（test_import_cycle_is_exactly_autopilot_overnight_without_goal_light_and_lineup）
  - メモ: 輪の期待（110・260）を空に直し、R1〜R3 のテストを足す。autopilot.py の import 先の数（153）は overnight が抜けて morning が入り 20 のまま
- 呼び出し元: plugins/spec-autopilot/scripts/lineup.py:43
  - メモ: overnight.notify を呼ぶ。overnight.py が morning から import した notify を持つので変えない
- 呼び出し元: plugins/spec-autopilot/tests/test_rollback.py:1072
  - メモ: overnight.notify を呼ぶ（1086 も）。変えない
- 手本: plugins/spec-autopilot/scripts/review_rules.py:1-20（入口から出した、下の層だけを import するモジュール。前の子で足した）
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_deploy_failure.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_ladder.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_merge_qa.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_rollback.py plugins/spec-autopilot/tests/test_qa_evidence.py plugins/spec-autopilot/tests/test_goal_command.py plugins/spec-autopilot/tests/test_stop_bounds.py -q -n auto
  - メモ: overnight の report・notify（CLI の report・notify を含む）と autopilot の done・block を回すテストと、import の層のテスト。全量は PR の CI が回す（CLAUDE.md:5）

## 変えない挙動
- テストの全量: plugins/spec-autopilot/tests/
- 朝の報告の行: plugins/spec-autopilot/tests/test_rollback.py::test_the_slack_note_carries_the_report_while_an_await_row_is_unreadable
- 通知の文: plugins/spec-autopilot/tests/test_rollback.py::test_a_note_that_is_not_a_dm_names_the_unreadable_await_row

## 前提
- 目的に届く: report・notify を下の層に出すと、autopilot.py から overnight.py への辺が無くなり、overnight.py → autopilot.py の 1 方向だけが残るので輪は 0 になる（今の scripts の写しで移して測った値。下の report の前提の未確認と同じ）
- 運用: 指標は repo の外の測る道具（refactor-metrics の skill）で測る。評価役は、手元の道具で着手の commit と tip を比べる
- 普通のやり方: import の輪は、共通の部分を役ごとの下の層に出し、依存の向きを 1 つにそろえて切る。親の spec は、autopilot.py が呼ぶ overnight.report・notify を下の層に出すと決めた
  - メモ: 親の spec の作り方の子 2、この spec の ADR
- 過去: 7 本目は、overnight.py の review の前提の判定を review_rules.py に出し、lineup を輪から出した（PR 140）。その ADR は、report を移すと指標の道具が関数を名前で突き合わせ、同じ名前の report（out.py・watch.py）があるので複雑度の悪化と出るから、補助に分けてから移すと書いた
  - メモ: docs/adr/2026-11-28-cycle-overnight-review.md の Consequences の 3 行目
- 前提: 今の輪は autopilot・overnight の 2 つで、autopilot.py の fan-out は 20・LCOM4 は 8、overnight.py の fan-out は 7・LCOM4 は 3
  - コマンド: `uv run --with lizard python <refactor-metrics の skill>/scripts/measure.py plugins/spec-autopilot/scripts --json` → 上の値（main の c4c4b96 の写しで測った）
- 前提: report・task_rows・notify が使う名前は、deploy.py の FULL・MERGE・UNREADABLE_PROD・UnreadableAwaits・awaits・deploy_view・exempt_kinds・parked_ops・production_label・scope_of・scope_rows・_awaits と、ladder.report_lines・transcript.anomaly_line と、autopilot.load_state・autopilot.QA_ROW・autopilot.requirements・stages.TASK だけで、load_state は state.py、QA_ROW・requirements は stages.py に定義がある
  - path: plugins/spec-autopilot/scripts/overnight.py:49（deploy から import する名前）
  - path: plugins/spec-autopilot/scripts/state.py:7（load_state）
  - path: plugins/spec-autopilot/scripts/stages.py:37（QA_ROW。requirements は 86、TASK は 42）
- 前提: deploy・ladder・transcript・stages・state は lineup・overnight・autopilot・light を import しない
  - コマンド: `grep -E '^\s*(import|from) ' plugins/spec-autopilot/scripts/{deploy,ladder,transcript,stages,state}.py` → scripts の中は carry と stages だけ
- 前提: overnight.py で transcript を使うのは report の中の 1 か所だけで、report を出すと overnight.py の fan-out は transcript が抜けて morning が入り 7 のまま。autopilot.py の fan-out は overnight が抜けて morning が入り 20 のまま
  - コマンド: `grep -n "transcript\." plugins/spec-autopilot/scripts/overnight.py` → 654 だけ
- 前提: report の今の循環的複雑度は警告の目安を超える。移すだけだと、新しいモジュールの関数として悪化に数えられるので、移すときに ccn 10 以下の補助（待ちの記録が読めるか・戻した行・人を待つ行・頭の 3 行・qa の行・要件の状態・マージした PR・要件の行・末尾の行）に分け、呼ぶ順（待ちの記録・parked_ops・本番の表示・qa.md・範囲・要件・待ちの数）を変えない。notify は ccn 11 のまま中身を変えずに移し、道具は同じ名前の関数と突き合わせて悪化に数えない
  - 未確認: 今の scripts の写しで移して測った値（補助の ccn は最大 10、report は 1、morning.py の LCOM4 は 1、fan-out は 5、悪化 0、改善 2）で、着手の前の repo の中では確かめられない
- 前提: テストは overnight.notify を呼び（test_rollback.py:1072・1086）、CLI の overnight.py report・notify を回す（test_overnight.py・test_rollback.py・test_deploy_failure.py・test_merge_qa.py・test_ladder.py）。overnight の report・notify を差し替える（monkeypatch する）テストは無い
  - コマンド: `grep -rn "monkeypatch.*overnight\|setattr(overnight" plugins/spec-autopilot/tests/` → 0 件

## 作り方
この spec の ADR のとおり、overnight.py の report・task_rows・notify を morning.py に移す。report は、呼ぶ順と行の文を変えずに ccn 10 以下の補助に分け、task_rows・notify は中身を変えずに移す（`autopilot.` の名前は state・stages から import して直接使う）。overnight.py は morning から import して使い、autopilot.py は morning の report・notify を呼ぶ。判定・文・順は変えない。

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 着手の commit を前、tip を後にして、指標の前後の比べ方を回し、輪を読む | 輪が 0 で、循環の組が 1 から 0 に減る |
| R2 | 手元で実物 | tests/test_import_layers.py で autopilot.py が import する scripts のモジュールを読み、autopilot.py を `overnight` で grep する | autopilot.py に overnight を import する文が無く、当たりが文字列の中の語だけで、report・notify を morning から呼ぶ |
| R3 | 手元で実物 | 移した先のモジュールの import を読み、指標の前後の比べ方で LCOM4 と関数の複雑度を読む | morning.py が lineup・overnight・autopilot・light を import せず、LCOM4 が 2 以下で、ccn が 10 を超える関数が notify（11、移す前と同じ）だけ |
| R4 | 手元で実物 | 回帰テストと足したテストを回し、着手の commit と tip で同じ spec に overnight.py の report・notify と CLI の done・block を一時の SPEC_AUTOPILOT_HOME で回して出力を突き合わせ（デスクトップの通知は PATH の osascript を差し替えて渡した文を読む）、指標の前後の比べ方を回す。全量は PR の CI で回す | 回帰テストと足したテストが通り、出力が同じ（時刻・パスを除く）で、autopilot.py の LCOM4 と fan-out を除いて悪化 0、「移しただけ」と出ず、除いた値の前と後が証拠にあり、マージの前に CI の全量が通る |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: なし（refactor の playbook は手元の plugin を更新するまで lint が読めない）
- 親 spec: 2026-11-28-metrics-refactor-goal
- 親の要件: R4、R5

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境:
- QA の書き込み先:
- デプロイの起動:
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件を満たす方法が無いと分かったとき（park に積む。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
- 指標の前後の比べ方で悪化が出て、直すと別の指標が悪化するとき（その要件を park に積み、朝の報告に書く）
