# ladder.py の LCOM4 を 4 から 2 以下に下げる（ほかの塊とつながらない関数を呼び出し元へ移す）

- ADR: docs/adr/2026-11-30-r3-ladder.md

## 目的
人の発言:「結合度　凝集度　複雑さ 等々の必要なソフトウェアメトリクスを指標にして欲しい」「リファクタの spec」「承認する」「次の子へ進む」「承認する」「次の子へ進む」。親の spec（2026-11-28-metrics-refactor-goal）の R3・R5 のうち、ladder.py の分を受け持つ。親の R3 は「変える前に LCOM4 が 4 以上だったモジュール（deploy.py・advisor_approval.py・ladder.py・autopilot.py）と、それを分けた先のモジュールの LCOM4 は 2 以下になる」と決め、子 4 は「塊が 1 つの関数だけなら、分けずに置き場を移す」と決めた。

観測: main の 99206bc で測ると、R2 の子が全部マージされ、scripts の複雑度が 20 を超える関数は 0 本になった。R3 の 4 つのモジュールの LCOM4 は deploy.py 5・advisor_approval.py 4・ladder.py 4・autopilot.py 9 のままで、R3 を受け持つ子はまだ無い。ladder.py の塊は、梯子の設定と段の選び（24 本）・朝の報告の段の行（report_lines・passed_reqs・group_by_task の 3 本）・raise_reason・unrecorded_review の 4 つで、後ろの 3 つは ladder.py の中から呼ばれず、呼び出し元はそれぞれ morning.py・autopilot.py・overnight.py（と hooks/agent_gate.py）の 1 か所だけにある。

できあがったら、ladder.py は梯子の設定と段の選びだけの 1 つの塊になり、朝の報告の段の行は朝の報告の morning.py に、評価役の結果の記録漏れの検査は dispatch の overnight.py に、段を上げる合図は review の記録の autopilot.py に、呼び出し元と並んで置かれる。朝の報告の文・dispatch の止める文・段を上げる判定は変わらない。

## 要件
- R1: 測ったとき、ladder.py の LCOM4 は 2 以下で、report_lines・passed_reqs・group_by_task は morning.py に、unrecorded_review は overnight.py に、raise_reason は autopilot.py に定義され、ladder.py には定義されていない。
- R2: 測ったとき、指標の前後の比べ方で悪化が無く、「移しただけ」と出ず、移した先の LCOM4 は今の値（morning.py 1・overnight.py 3・autopilot.py 9）以下で、4 つのファイル（ladder.py・morning.py・overnight.py・autopilot.py）の fan-out は今の値（1・5・10・20）以下、import の輪は 0 のままになる。
- R3: テストの全量が通り、テストは名前の向け先だけを変えて期待は変えない。移した 5 本は、変える前の ladder.py の関数と同じ入力に同じ値を返し、朝の報告の行・dispatch の止める文・hooks/agent_gate.py の問題の文・review の記録の後の段を上げる行は、変える前と同じになる。

## 非目標
- deploy.py・advisor_approval.py・autopilot.py の LCOM4（後の R3 の子で扱う）
- overnight.py の LCOM4 を今より下げること（親の R3 の対象は LCOM4 が 4 以上のモジュールで、overnight.py の 3 は残すと親が決めた）
- 移す関数の中身・名前・引数を変えること
- 判定・文・順・CLI の出力・エラー文を変えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/ladder.py:134-180（unrecorded_review、raise_reason、passed_reqs、group_by_task、report_lines）
- 変える: plugins/spec-autopilot/scripts/morning.py:101-108（_tail_lines）
  - メモ: 6 行目の import ladder は使わなくなるので消す
- 変える: plugins/spec-autopilot/scripts/overnight.py:277（cmd_dispatch）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1298-1304（cmd_review）
- 変える: plugins/spec-autopilot/hooks/agent_gate.py:112（problem）
- 変える: plugins/spec-autopilot/tests/test_ladder_equivalence.py:47-58（test_report_lines_match_the_original、test_report_lines_pin_the_shape）
  - メモ: ladder.report_lines を morning.report_lines に向け直すだけ。期待は変えない
- 呼び出し元: plugins/spec-autopilot/scripts/morning.py:108
  - メモ: _tail_lines が report_lines を呼ぶ
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:277
  - メモ: cmd_dispatch が unrecorded_review を呼ぶ
- 呼び出し元: plugins/spec-autopilot/hooks/agent_gate.py:112
  - メモ: problem が overnight.ladder.unrecorded_review を呼ぶ。overnight.unrecorded_review に向け直す
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1304
  - メモ: cmd_review が raise_reason を呼ぶ
- 新規: plugins/spec-autopilot/tests/test_ladder_moved_equivalence.py
- 手本: plugins/spec-autopilot/tests/test_ladder_equivalence.py:49（変える前の ladder.py の写しと突き合わせる同値テスト）
- 同じ入力: raises、reviews、review_launches、streak
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_ladder.py plugins/spec-autopilot/tests/test_ladder_equivalence.py plugins/spec-autopilot/tests/test_ladder_moved_equivalence.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_agent_gate.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_import_layers.py -q -n auto
  - メモ: 移す 5 本と呼び出し元を回すテストと import の層のテスト。全量は PR の CI が回す（CLAUDE.md:5）

## 変えない挙動
- テストの全量: plugins/spec-autopilot/tests/
- 梯子の設定と段の選び: plugins/spec-autopilot/tests/test_ladder.py
- 朝の報告の段の行: plugins/spec-autopilot/tests/test_ladder_equivalence.py
- import の層と輪: plugins/spec-autopilot/tests/test_import_layers.py

## 前提
- 目的に届く: この子の後、親の R3 の 4 つのモジュールのうち、LCOM4 が 2 を超えるのは deploy.py・advisor_approval.py・autopilot.py の 3 つが残る。親の R3 は、後の子が全部を受け持ったときに届く
- 運用: 指標は repo の外の測る道具（refactor-metrics の skill）で測る。評価役は、手元の道具で着手の commit と tip を比べる
- 普通のやり方: LCOM4 の高いモジュールは、つながりの塊ごとに分け、塊が 1 つの関数だけなら置き場を移す（親の spec の作り方の子 4）
  - メモ: 親の spec の作り方、この spec の ADR
- 過去: 前の ladder.py の子（r2-ladder）は、変える前の ladder.py を tests/ladder_before.py に写し、それと突き合わせる同値テストで中身が変わらないことを確かめた
  - メモ: docs/specs/2026-11-29-r2-ladder/spec.md
- 前提: 道具は、名前のある関数を、同じトップレベルの名前を使うか呼び合うかでつなぎ、つながりの塊の数を LCOM4 とする。import した名前はつながりに数えない
  - コマンド: `sed -n 149,160p <refactor-metrics の skill>/scripts/measure.py` → lcom4 の関数の定義
- 前提: ladder.py の LCOM4 の 4 つの塊は、梯子の設定と段の選びの 24 本・report_lines と passed_reqs と group_by_task の 3 本・raise_reason・unrecorded_review で、後ろの 3 つの塊の関数は ladder.py の中から呼ばれない
  - コマンド: `grep -rnw "raise_reason\|unrecorded_review\|report_lines\|passed_reqs\|group_by_task" plugins/spec-autopilot/scripts plugins/spec-autopilot/hooks` → ladder.py の定義と report_lines の中の 2 か所のほかは、morning.py:108・overnight.py:277・hooks/agent_gate.py:112・autopilot.py:1304 だけ
- 前提: 移す 5 本は、ladder.py のトップレベルの名前（定数・ほかの関数）を使わない
  - path: plugins/spec-autopilot/scripts/ladder.py:134-180（5 本の本文）
- 前提: autopilot.py の cmd_review の中の `import ladder` は raise_reason のためだけにある
  - path: plugins/spec-autopilot/scripts/autopilot.py:1298-1304（import と、ladder を使う 1 行）
- 前提: tests/ladder_before.py は、r2-ladder が変える前の ladder.py の写しで、unrecorded_review・raise_reason・report_lines を持つ。passed_reqs・group_by_task は r2-ladder が report_lines から抜き出したもので、写しには無い
  - コマンド: `grep -nE "^def (raise_reason|unrecorded_review|report_lines|passed_reqs|group_by_task)" plugins/spec-autopilot/tests/ladder_before.py` → 135 unrecorded_review・143 raise_reason・152 report_lines の 3 本
- 前提: test_import_layers.py の morning.py の import の検査は、scripts の中の import 先が deploy・ladder・transcript・stages・state に含まれるかを見るので、ladder を import しなくなっても通る
  - path: plugins/spec-autopilot/tests/test_import_layers.py:385-387（部分集合の検査）
- 前提: 着手の前の値は、ladder.py の fan-out 1・fan-in 4・LCOM4 4、morning.py の fan-out 5・fan-in 2・LCOM4 1、overnight.py の fan-out 10・fan-in 1・LCOM4 3、autopilot.py の fan-out 20・fan-in 5・LCOM4 9、import の輪 0
  - コマンド: `uv run -q --with lizard python <refactor-metrics の skill>/scripts/measure.py plugins/spec-autopilot/scripts --json` → 上の値。複雑度が 20 を超える関数は 0 本
- 前提: 移した関数は移した先の呼び出し元の関数から呼ばれるので、移した先の LCOM4 は上がらない
  - 未確認: 移す前の repo の中では確かめられない。評価役が着手の commit と tip で測る

## 作り方
この spec の ADR のとおり、先に tests/test_ladder_moved_equivalence.py に、移した先の unrecorded_review・raise_reason・report_lines を tests/ladder_before.py の同じ名前の関数と同じ入力で突き合わせる同値テストを（passed_reqs・group_by_task は report_lines を通して）、QA の方向性の R3 に挙げた各枝について足す。足したテストは、移す前は移した先に関数が無いので落ちることを確かめてから commit する。そのあと 5 本を、中身・名前・引数・docstring を変えずに、それぞれの呼び出し元の関数があるファイルへ移す。report_lines・passed_reqs・group_by_task は morning.py の _tail_lines の前に、unrecorded_review は overnight.py の cmd_dispatch の前に、raise_reason は autopilot.py の cmd_review の前に置く。呼び出し元は `ladder.` を外して同じモジュールの名前で呼び、hooks/agent_gate.py は overnight.unrecorded_review を呼ぶ。使わなくなった import（morning.py の import ladder、autopilot.py の cmd_review の中の import ladder）は消し、morning.py の先頭の docstring と autopilot.py:55 のコメントの import 先の並びから ladder を外す。tests/test_ladder_equivalence.py は ladder.report_lines を morning.report_lines に向け直すだけにする。新しいモジュールと新しい import は作らない。

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 着手の commit と tip で指標の道具を回し、ladder.py の LCOM4 を読む。5 本の定義の場所を grep で見る | ladder.py の LCOM4 が 2 以下で、5 本が移した先にだけ定義されている |
| R2 | 手元で実物 | 着手の commit を前、tip を後にして、指標の前後の比べ方を回す | 悪化 0、「移しただけ」と出ない、LCOM4 が morning.py 1 以下・overnight.py 3 以下・autopilot.py 9 以下、fan-out が ladder.py 1・morning.py 5・overnight.py 10・autopilot.py 20 以下、輪が 0 |
| R3 | 手元で実物 | 回帰テストを回す。移した unrecorded_review・raise_reason・report_lines を tests/ladder_before.py と同じ入力で突き合わせる。report_lines は段を上げた記録が無い・impl だけ・review だけ・上げた後のレビューが無い・high が残る・タスクに無い要件・rows が None、raise_reason は rework と同じ・investigate と同じ・どちらでもない、unrecorded_review は起動の記録が無い・review が無い・起動が後・review が後を通す。全量は PR の CI で回す | 回帰テストが通り、突き合わせた戻り値が全部同じで、テストの差分に期待の変更が無く、マージの前に CI の全量が通る |

- 目的の確かめ: R1

## 制約
- 予算: 45 分
- 大きさ: M
- playbook: refactor
- 親 spec: 2026-11-28-metrics-refactor-goal
- 親の要件: R3、R5
- 触らない: deploy.py・advisor_approval.py（後の R3 の子が変える）、tests/ladder_before.py（変える前の写し）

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
