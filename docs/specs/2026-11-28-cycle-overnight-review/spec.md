# overnight.py の review の前提の判定を下の層の review_rules.py に出し、hook の呼ぶ先を向け直し、lineup を import の輪から出す

- ADR: docs/adr/2026-11-28-cycle-overnight-review.md

## 目的
人の発言:「結合度　凝集度　複雑さ 等々の必要なソフトウェアメトリクスを指標にして欲しい」「リファクタの spec」「承認する」「次の子へ進む」「次の子へ進む」「親の基準を緩める」「承認する」「入り口として扱うとどうなる？」「入口として扱う」「承認する」「人として承認する」。親の spec（2026-11-28-metrics-refactor-goal）の R4・R5 のうち、7 本目を受け持つ。overnight の分は 2 本に分け、この子は 1 本目（review の前提の判定）。2 本目は朝の報告と通知（report・notify）を下の層に出し、autopilot.py から overnight.py への import を無くす。

観測: 6 本目（2026-11-28-cycle-lineup）の後、輪は autopilot・lineup・overnight の 3 つで残る。lineup が輪に残るのは overnight.py:325 が `__import__("lineup").after_name` を呼ぶため。autopilot.py は overnight.py の review_errors（646-647）と review_gate（1202-1203）を呼び、hooks/agent_gate.py:125 も overnight.review_gate を呼ぶ。review_errors・review_gate とそれらが呼ぶ overnight.py の補助（55-195）は、autopilot.py のうち stages.py にある名前と SPEC_FILES（autopilot.py:93）と、deploy.py だけを使う。

できあがったら、lineup.py は輪から出て、輪は autopilot・overnight の 2 つになる。autopilot.py と hook は review の前提の判定を下の層から呼ぶ。

## 要件
- R1: plugins/spec-autopilot/scripts を測ったとき、輪は autopilot.py・overnight.py の 2 つの 1 つだけで、lineup.py は輪に入らない。
- R2: autopilot.py と hooks/agent_gate.py を読んだとき、review_errors・review_gate を overnight から呼ぶ文が無く、下の層のモジュールから呼ぶ。overnight.py を読んだとき、lineup を import する文（関数の中の import と、名前を文字列で渡す `__import__` を含む）が無い。
- R3: 測ったとき、overnight.py から出した判定を置く下の層のモジュールは、scripts のモジュールを lineup・overnight・autopilot・light から import せず、LCOM4 が 2 以下になる。
- R4: テストの全量が通り、overnight.py の dispatch・handoff・agent と CLI の review・check の出力と、hooks/agent_gate.py の判定（評価役の起動を通すか止めるかと、その文）を、変える前と後で同じ spec に回した出力が同じで、指標の前後の比べ方（着手の commit を前にする）で、親の R5 のただし書きの autopilot.py の LCOM4 と fan-out を除いて悪化が無く、「移しただけ」と出ない。除いた 2 つの値は前と後を証拠に書く。テストは名前の向け先だけを変え、期待は変えない（tests/test_import_layers.py の輪と import 先の数の期待は、親の R5 のとおり新しい値に直す）。

## 非目標
- overnight.py の report・notify・task_rows を下の層に出すことと、autopilot.py から overnight.py への import を無くすこと（overnight の 2 本目の子で扱う）
- evidence_problem・EVIDENCE_* を下の層に出すこと（review_errors から届かない）
- overnight.py・lineup.py・light.py・hooks の、autopilot.py の名前を使うほかの呼び出しを向け直すこと（入口は autopilot.py に依ってよい。出し直しの 0 件は R4 の最後の子で判定する）
- premises.py・rootcause.py が受ける `sys.modules[__name__]` を直すこと（後の子で扱う）
- 複雑度・凝集度を目標にすること（親の R2・R3 の子で扱う）
- 挙動・CLI の出力・エラー文・hook の判定を変えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/overnight.py（全体）
  - メモ: 55-195 の INPUT_HEAD・INPUT_NONE・input_kinds・input_fail_errors・review_errors・sha_errors・dirty_code・closed_handoff・review_gate を review_rules.py に移し、overnight.py に残る関数は review_rules から import して使う。325 の lineup.after_name を after.after_name に替える。173・484・495・776 の autopilot.SPEC_FILES・autopilot.TASK を stages の名前に替える
- 変える: plugins/spec-autopilot/scripts/autopilot.py（全体）
  - メモ: 93 の SPEC_FILES と 98 の TASK を stages.py に移して import する。646-647・1202-1203 の `import overnight` を review_rules の review_errors・review_gate に替える
- 変える: plugins/spec-autopilot/scripts/stages.py（全体）
  - メモ: SPEC_FILES・TASK を足す
- 新規: plugins/spec-autopilot/scripts/review_rules.py
  - メモ: overnight.py から移す review の前提の判定。deploy と stages だけを import する
- 変える: plugins/spec-autopilot/hooks/agent_gate.py:125（review_gate）
  - メモ: overnight.review_gate を review_rules.review_gate に替え、6-9 の docstring の名前も直す。100 の prototype_ok と 111 の overnight.ladder のために `import overnight` は残す
- 変える: plugins/spec-autopilot/tests/test_input_kinds.py:140（input_fail_errors）
  - メモ: 呼ぶ先を review_rules.input_fail_errors に向け直す（移した後の overnight.py は input_fail_errors を使わない。期待は変えない）
- 変える: plugins/spec-autopilot/tests/test_import_layers.py（全体）
  - メモ: 輪の期待（110・260）を autopilot・overnight に、import 先の数の期待（153）を 20 に直し、R1〜R3 のテストを足す
- 呼び出し元: plugins/spec-autopilot/tests/test_qa_evidence.py:220
  - メモ: 220 は autopilot.TASK を直接読み、335 の getattr(autopilot, name) が "TASK" を読む。autopilot.py が TASK を stages から import するので、テストは変えない
- 手本: plugins/spec-autopilot/scripts/light_rules.py:1-20（入口から出した、stages と deploy だけを import する下の層のモジュール）
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_agent_gate.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_carry.py plugins/spec-autopilot/tests/test_consent_adr.py plugins/spec-autopilot/tests/test_goal.py plugins/spec-autopilot/tests/test_goal_command.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_input_kinds.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_merge_qa.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_prototype_gate.py plugins/spec-autopilot/tests/test_qa_evidence.py plugins/spec-autopilot/tests/test_rollback.py plugins/spec-autopilot/tests/test_rootcause.py plugins/spec-autopilot/tests/test_size.py plugins/spec-autopilot/tests/test_spec_command.py plugins/spec-autopilot/tests/test_stages.py plugins/spec-autopilot/tests/test_stop_bounds.py plugins/spec-autopilot/tests/test_watch.py -q -n auto
  - メモ: overnight・agent_gate・stages・lineup・input_kinds を読むテストと、autopilot を直接 import するテストのファイル（`grep -lE '\bovernight\b|agent_gate|import autopilot|autopilot as ap|\bstages\b|input_kinds|\blineup\b' plugins/spec-autopilot/tests/*.py`）。全量は PR の CI が回す（CLAUDE.md:5）

## 変えない挙動
- テストの全量: plugins/spec-autopilot/tests/
- 評価役の起動の門: plugins/spec-autopilot/tests/test_agent_gate.py
- dispatch・handoff と入力の種類の判定: plugins/spec-autopilot/tests/test_overnight.py

## 前提
- 目的に届く: この子の後も、autopilot.py が overnight.py の report・notify を呼ぶので、輪は autopilot・overnight の 2 つで残る。overnight の 2 本目の子で report・notify を下の層に出すと輪は 0 になる
- 運用: 指標は repo の外の測る道具（refactor-metrics の skill）で測る。評価役は、手元の道具で着手の commit と tip を比べる
- 普通のやり方: import の輪は、共通の部分を役ごとの下の層に出し、依存の向きを 1 つにそろえて切る。親の spec は、overnight を autopilot.py の上に立つ CLI の入口として扱い、autopilot.py が呼ぶ overnight.review_errors・review_gate・report・notify を下の層に出し、hooks/agent_gate.py が使う review_gate を動かすなら hooks の呼び出しも向け直すと決めた
  - メモ: 親の spec の作り方の子 2、この spec の ADR
- 過去: 6 本目は、lineup.py の名前を after.py・building.py と autopilot.py に分け、autopilot.py が lineup を import しないようにした（PR 139）
  - メモ: docs/specs/2026-11-28-cycle-lineup/spec.md
- 前提: 今の輪は autopilot・lineup・overnight の 3 つで、autopilot.py の fan-out は 19・LCOM4 は 8、overnight.py の fan-out は 6・LCOM4 は 3
  - コマンド: `uv run --with lizard python <refactor-metrics の skill>/scripts/measure.py plugins/spec-autopilot/scripts --json` → 上の値（main の 48224af の上で測った）
- 前提: overnight.py が lineup を使うのは 325 の `__import__("lineup").after_name` だけで、after.after_name は同じ関数
  - コマンド: `grep -n lineup plugins/spec-autopilot/scripts/overnight.py` → 325 と文字列の中の lineup.py
  - path: plugins/spec-autopilot/scripts/after.py:1（after_name を置いた下の層。前の子で足した）
- 前提: review_errors・review_gate とそれらが呼ぶ overnight.py:55-195 の名前は、autopilot.py の名前のうち repo_root・git_lines（stages にある）と SPEC_FILES だけを使い、ほかは deploy.py の head・only_tests_and_docs を使う
  - path: plugins/spec-autopilot/scripts/overnight.py:152（review_errors。review_gate は 182）
  - path: plugins/spec-autopilot/scripts/autopilot.py:93（SPEC_FILES。TASK は 98）
- 前提: overnight.py に残る input_dispatch_errors・input_handoff_errors・cmd_dispatch・cmd_handoff は input_kinds・dirty_code を使うので、overnight.py は review_rules から import する。input_handoff_errors は autopilot.py の evidence_problem を使うが、入口から autopilot.py への向きで許される
  - コマンド: `grep -nE 'input_kinds|dirty_code|evidence_problem' plugins/spec-autopilot/scripts/overnight.py` → 59 の定義と、残る関数の中の呼び出し
- 前提: テストは overnight.input_fail_errors を読む（test_input_kinds.py:140-141）。overnight.notify（test_rollback.py）と agent_gate の overnight.prototype_ok・overnight.ladder は動かさない
  - path: plugins/spec-autopilot/tests/test_input_kinds.py:140（input_fail_errors を呼ぶ）
  - path: plugins/spec-autopilot/hooks/agent_gate.py:100（prototype_ok。ladder は 111）
- 前提: overnight.py の fan-out は、lineup が抜けて review_rules・after が入り 6 から 7 に上がる。325 を autopilot.after_name にすれば増えないが、autopilot.py 経由の出し直しを足すことになり、親の R4 の最終の状態と逆向きなので取らない。指標の道具は、後の値が警告の目安（fan-out 10）を超え、かつ前より大きいときだけ悪化に数えるので、7 は悪化にならない
  - コマンド: `grep -n THRESHOLDS <refactor-metrics の skill>/scripts/measure.py` → fan_out の目安は (10, 15)
- 前提: review_rules.py の LCOM4 は 2（review_errors・input_fail_errors・input_kinds・sha_errors の塊と、review_gate・closed_handoff・dirty_code の塊）、overnight.py の LCOM4 は 3 のまま、stages.py の LCOM4 は 2 のまま、autopilot.py の fan-out は 20、LCOM4 は 8 のまま
  - 未確認: scripts の写しで移して道具で測った値で、着手の前の repo の中では確かめられない

## 作り方
この spec の ADR のとおり、overnight.py の 55-195 を中身を変えずに review_rules.py に移す（`autopilot.` の名前は stages から import して直接使う）。autopilot.py の SPEC_FILES・TASK は stages.py に移し、autopilot.py と overnight.py は stages から使う。autopilot.py と hooks/agent_gate.py は review_rules の review_errors・review_gate を呼ぶ。overnight.py:325 は after の after_name を呼ぶ。判定・文・順は変えない。

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 着手の commit を前、tip を後にして、指標の前後の比べ方を回し、輪を読む | 輪が autopilot・overnight の 1 つで、lineup が入らない |
| R2 | 手元で実物 | tests/test_import_layers.py で autopilot.py・overnight.py が import する scripts のモジュールを読み、autopilot.py と hooks/agent_gate.py を `overnight\.review` で、overnight.py を `\blineup\b` で grep する | review_errors・review_gate を overnight から呼ぶ文が無く、overnight.py の lineup の当たりが文字列の中の語だけ |
| R3 | 手元で実物 | 移した先のモジュールの import を読み、指標の前後の比べ方で LCOM4 を読む | review_rules.py が lineup・overnight・autopilot・light を import せず、LCOM4 が 2 以下 |
| R4 | 手元で実物 | 回帰テストと足したテストを回し、着手の commit と tip で同じ spec に overnight.py の dispatch・handoff・agent と CLI の review・check と、hooks/agent_gate.py に評価役の起動の入力を一時の SPEC_AUTOPILOT_HOME で回して出力を突き合わせ、指標の前後の比べ方を回す。全量は PR の CI で回す | 回帰テストと足したテストが通り、出力が同じ（時刻・パスを除く）で、autopilot.py の LCOM4 と fan-out を除いて悪化 0、「移しただけ」と出ず、除いた値の前と後が証拠にあり、マージの前に CI の全量が通る |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: なし（refactor の playbook は手元の plugin を更新するまで lint が読めない）
- 親 spec: 2026-11-28-metrics-refactor-goal
- 親の要件: R4、R5
- 想定する脅威: hook（agent_gate.py）の評価役の起動の門が、呼ぶ先の向け直しで判定を変えて、review を記録できない状態の評価役を通すこと。判定の中身は移すだけで、test_agent_gate.py の回帰テストと、R4 の hook の出力の突き合わせで守る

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
