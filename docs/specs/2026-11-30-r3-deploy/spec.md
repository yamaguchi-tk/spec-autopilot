# deploy.py の LCOM4 を 2 以下に下げる

- ADR: docs/adr/2026-11-30-r3-deploy.md

## 目的
人の発言:「結合度　凝集度　複雑さ 等々の必要なソフトウェアメトリクスを指標にして欲しい」「リファクタの spec」「次の子へ進む」。親の spec（2026-11-28-metrics-refactor-goal）の R3・R5 のうち、deploy.py の分を受け持つ。親の R3 は「変える前に LCOM4 が 4 以上だったモジュールと、それを分けた先のモジュールの LCOM4 は 2 以下になる」と決め、子 4 は「つながりの塊ごとに分ける。塊が 1 つの関数だけなら、分けずに置き場を移す」と決めた。R2・R4 の子は全部マージされ、scripts に複雑度が 20 を超える関数は無く、import の輪も 0 になった。

観測: main の 16df09d で測ると、LCOM4 が 4 以上のモジュールは autopilot.py（9）・deploy.py（5）・advisor_approval.py（4）・ladder.py（4）の 4 つ。deploy.py の塊は、大きい塊 1 つと、ほかの関数と同じ名前を使わず呼び合いもしない関数 1 本ずつの塊 4 つでできている。advisor_approval.py と ladder.py は、変えるファイルを合わせると大きさが L になるので次の子で、autopilot.py は塊の作りが違うので後の子で扱う。

できあがったら、deploy.py の LCOM4 は 2 以下になり、移した関数は、使う名前の持ち主の stages.py に置かれ、挙動は変わらない。

## 要件
- R1: 測ったとき、deploy.py の LCOM4 は 2 以下で、移した先の stages.py の LCOM4 は着手の前の値（2）以下になる。
- R2: 測ったとき、着手の commit と比べた指標の前後の比べ方で悪化が無く、「移しただけ」と出ず、import の輪は 0 のまま、scripts に複雑度が 20 を超える関数は無いままになる。
- R3: テストの全量が通り、テストの期待は変えない。テストは名前の向け先（どのモジュールの関数を呼ぶか）だけを変える。移した関数と rollback_error は、移す前と同じ入力に同じ戻り値・同じ例外を返す。

## 非目標
- advisor_approval.py・ladder.py の LCOM4（次の子で扱う）
- autopilot.py の LCOM4（9）（塊の作りが違うので、後の子で扱う）
- state.py（3）・overnight.py（3）の LCOM4（親の R3 の対象は、変える前に 4 以上だったモジュールだけ）
- 判定・文・順・CLI の出力・終了コード・エラー文を変えること
- 関数の長さ（nloc）と引数の数（params）を目標にすること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/deploy.py（全体）
  - メモ: budgets（52-59）と POST_BUDGET（28）、only_tests_and_docs（190-195）を stages.py へ移す。rollback_error（529-561）の中の関数 git を、deploy.py のモジュールの関数にして rollback_error から呼ぶ
- 変える: plugins/spec-autopilot/scripts/stages.py（全体）
  - メモ: budgets・POST_BUDGET・only_tests_and_docs を受ける
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:502
  - メモ: deploy.budgets。ほかに 960
- 呼び出し元: plugins/spec-autopilot/scripts/building.py:33
  - メモ: deploy.budgets
- 呼び出し元: plugins/spec-autopilot/scripts/preflight.py:54
  - メモ: deploy.budgets。ほかに 136
- 呼び出し元: plugins/spec-autopilot/scripts/review_rules.py:6
  - メモ: only_tests_and_docs を deploy から import する
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:54
  - メモ: only_tests_and_docs を deploy から import する（530 で使う）
- 変える: plugins/spec-autopilot/tests/autopilot_before.py（全体）
  - メモ: 99 の deploy.budgets を stages.budgets に向け直す（変える前の autopilot.py の写しで、期待は変えない）
- 手本: plugins/spec-autopilot/scripts/stages.py:124（requirements。spec の文を読む関数を stages.py に置いた置き場の手本）
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_deploy_equivalence.py plugins/spec-autopilot/tests/test_stages.py plugins/spec-autopilot/tests/test_rollback.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_autopilot_equivalence.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_merge_qa.py plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_lineup.py -q -n auto
  - メモ: 変えるモジュールと呼び出し元を読むテスト。全量は PR の CI が回す（CLAUDE.md:5）

## 変えない挙動
- テストの全量: plugins/spec-autopilot/tests/
- 戻しの判定: plugins/spec-autopilot/tests/test_rollback.py
- deploy.py の判定の値: plugins/spec-autopilot/tests/test_deploy_equivalence.py

## 前提
- 目的に届く: この子の後、親の R3 の対象で 2 を超えるのは advisor_approval.py・ladder.py・autopilot.py になる。親の R3 は、後の子が残りを受け持ったときに届く
- 運用: 指標は repo の外の測る道具（refactor-metrics の skill）で測る。LCOM4 は、名前のある関数を、同じトップレベルの名前を使うか呼び合うかでつないだ塊の数で、import した名前はつながりに数えない。関数の中の関数も 1 本に数える
  - コマンド: `uv run -q --with lizard python <refactor-metrics の skill>/scripts/measure.py plugins/spec-autopilot/scripts --json` → modules ごとに fan_out・fan_in・lcom4 を出す
- 普通のやり方: LCOM4 の高いモジュールは塊ごとに分け、塊が 1 つの関数だけなら、使う名前の持ち主か呼び出し元のモジュールへ置き場を移す（親の spec の作り方の子 4）
  - メモ: 親の spec の作り方、この spec の ADR
- 過去: R4 の子は、下の層の名前を入口の autopilot.py 経由で使い続ける出し直し（re-export）を無くした。移した関数を deploy.py から出し直すと、親の R4 に反する
  - メモ: docs/specs/2026-11-29-reexports-entries/spec.md
- 前提: deploy.py の塊は 5 つで、大きい塊のほかは await_record・budgets・only_tests_and_docs・rollback_error の中の関数 git の 1 本ずつ
  - コマンド: `uv run -q --with lizard python <refactor-metrics の skill>/scripts/measure.py plugins/spec-autopilot/scripts --json` → deploy.py の lcom4 は 5
  - 未確認: 塊ごとの関数の名前は、measure.py の lcom4 と同じつなぎ方で塊の中身を出す手元の写し（repo の外）で読んだ値で、measure.py は塊の数だけを出す
- 前提: budgets は stages の section・BUDGET・COMMENT_BLOCK と deploy の POST_BUDGET だけを使い、only_tests_and_docs は stages の git_lines・TEST_PATH・NOT_CODE だけを使う。POST_BUDGET を使うのは budgets だけ
  - path: plugins/spec-autopilot/scripts/deploy.py:52-59（budgets）、plugins/spec-autopilot/scripts/deploy.py:190-195（only_tests_and_docs）
  - コマンド: `grep -rn "POST_BUDGET" plugins/spec-autopilot/` → deploy.py の 28 と 56 だけ
- 前提: rollback_error の中の関数 git は、rollback_error の引数 root を閉じ込めて git を打ち、CalledProcessError を rollback_error の except が受ける
  - path: plugins/spec-autopilot/scripts/deploy.py:539-553
- 前提: 着手の前の値は、LCOM4 が deploy.py 5・stages.py 2、fan-out が deploy.py 2・stages.py 1・preflight.py 1、import の輪 0、複雑度が 20 を超える関数 0 本
  - コマンド: `uv run -q --with lizard python <refactor-metrics の skill>/scripts/measure.py plugins/spec-autopilot/scripts --json` → 上の値（main の 16df09d）

## 作り方
この spec の ADR のとおり、塊が 1 つの関数だけのものを、使う名前の持ち主のモジュールへ移す（deploy.py から出し直さず、呼び出し元を移した先に向け直す）。budgets（と POST_BUDGET）・only_tests_and_docs は stages.py へ移す。rollback_error の中の関数 git は、deploy.py のモジュールの関数（root を引数で受ける）にして rollback_error から呼ぶ。await_record は、deploy.py に残す（呼び出し元が 3 つのモジュールにあり、使う AWAIT_FILE も deploy.py の名前なので、置き場は合っている）。判定・文・順・戻り値・例外は変えない。新しいモジュールは作らない。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | budgets・only_tests_and_docs を stages.py へ移し、rollback_error の中の git をモジュールの関数にする | 全部 |
| R2 | 移した関数は stages.py の section・git_lines を呼び、呼び出し元は stages を直接 import する（出し直しをしない） | 全部 |
| R3 | 関数の中身を変えずに置き場だけを変え、テストは名前の向け先だけを直す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 着手の commit と tip で指標の道具を回し、deploy.py と stages.py の LCOM4 を読む | deploy.py が 2 以下で、stages.py が 2 以下 |
| R2 | 手元で実物 | 着手の commit を前、tip を後にして、指標の前後の比べ方を回す | 悪化 0、「移しただけ」と出ない、輪が 0、20 を超える関数が 0 本 |
| R3 | 手元で実物 | 回帰テストを回し、テストの差分を読む。着手の commit と tip のモジュールを並べて import し、budgets（予算の有無・マージ後の予算の有無・コメントの中の予算・制約の節が無い）、only_tests_and_docs（変わったのがテストと文書だけ・コードも・git が失敗）、rollback_error（記録が無い・戻せる・戻せない・ほかの変更を混ぜた・git が失敗）を回して、戻り値と例外を突き合わせる。全量は PR の CI で回す | 回帰テストが通り、テストの差分が名前の向け先だけで、突き合わせた値が全部同じで、マージの前に CI の全量が通る |

- 目的の確かめ: R1

## 制約
- 予算: 45 分
- 大きさ: M
- playbook: refactor
- 親 spec: 2026-11-28-metrics-refactor-goal
- 親の要件: R3、R5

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
