# 目的の記録 goals.json が深い入れ子の JSON のとき、approve --goal が traceback で落ちずに退避して続ける

- ADR: docs/adr/2026-12-09-goals-record-407.md

## 目的
人の発言（順に）:「Issueを順次対応して」「直す中身が決まっているものはHITL不要で順次マージして良い」、次の Issue に進むかの問いに「次へ進む」。直す Issue は #407（#399 の評価役の low から作った Issue）。

観測した事実: セッションの目的の記録 `sessions/<id>.goals.json` が深い入れ子の JSON（読むと RecursionError）のとき、`goal.recorded_goals` は UnicodeDecodeError しか包まないので、`add_goal` の受け口 `(OSError, ValueError)` を RecursionError がすり抜け、`autopilot.py approve --goal` が traceback で落ちる。

できあがったら、深い入れ子の goals.json でも、`approve --goal` は、読めない記録のときの今の扱い（中身を別の名前に残して NOTE で知らせ、今の親だけで記録を書き直して承認する）で続ける。

## 要件
- R1: このセッションの goals.json が深い入れ子の JSON（読むと RecursionError）のとき、`autopilot.py approve <dir> --by .. --goal` は traceback で落ちず、元の型名（RecursionError）と残した名前を書いた NOTE を 1 行出し、goals.json の中身を `goals.json.broken-<時刻>` に残し、goals.json を今の親だけにして rc 0 で承認する。
- R2: R1 と同じ goals.json のとき、Stop hook は今までどおり、goals.json が読めない理由（元の型名 RecursionError）で 1 回止める。

## 非目標
- goals.json の読めない形の扱い（別の名前に残して今の親だけで続ける）を変えること
- #404 の、子と親の state.json が読めないときの行の型名を直すこと（#404 で直す）
- 版数を上げること（ほかの直しと合わせて、版数だけの PR で上げる）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/goal.py:87-124（recorded_goals、add_goal）
  - メモ: recorded_goals は、読めない形（RecursionError を含む）を元の型名を書いた ValueError に包む（session.recorded_specs と同じ形。OSError・ValueError はそのまま上げる）。add_goal の NOTE の型名は session.type_name で元の型名にする
- 呼び出し元: plugins/spec-autopilot/scripts/goal.py:127-140
  - メモ: approve（approve --goal）が add_goal を呼ぶ
- 呼び出し元: plugins/spec-autopilot/hooks/stop.py:505-516
  - メモ: goal_demand が recorded_goals を呼ぶ。呼び出し元の decide は Exception を受け、型名を why で出すので変えない
- 別の実装: なし
- 手本: plugins/spec-autopilot/scripts/session.py:18-36
  - メモ: recorded_specs が同じ形で包む（読むのは sessions/<id>.json で、goals.json ではない）
- 同じ入力: recorded_goals
- 手本: plugins/spec-autopilot/tests/test_lineup_missing_state.py:21-50
  - メモ: 深い入れ子の記録で RecursionError を上げさせる deep の fixture を使い回す
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_goal.py plugins/spec-autopilot/tests/test_goal_stop.py plugins/spec-autopilot/tests/test_goal_carried_lows.py plugins/spec-autopilot/tests/test_import_layers.py -q -n auto

## 変えない挙動
- 壊れた goals.json で、Stop hook は 1 回止め、もう一度は止めない: plugins/spec-autopilot/tests/test_goal_stop.py::test_stop_blocks_once_when_goals_json_is_broken_and_lets_go_on_the_retry
- approve --goal は目的を記録し、spec を discovery のまま残す: plugins/spec-autopilot/tests/test_goal.py::test_approve_goal_records_the_goal_and_keeps_discovery_for_a_large_spec

## 前提
- 目的に届く: 読む源の recorded_goals で読めない形を ValueError に包めば、add_goal の今の受け口で受かり、approve --goal が traceback になる経路は無くなる
- 運用: なし（コードの直しだけで、人や main が続けて行う作業は無い）
- 普通のやり方: 読めない形を読む源で 1 つの例外に包むのは、この repo が #389（load_state）・#399（recorded_specs）で取った形
- 前提: 深い入れ子の goals.json で、add_goal は RecursionError の traceback で落ちる
  - コマンド: `SPEC_AUTOPILOT_HOME=<一時> python3 -c "import goal,pathlib; goal.add_goal(pathlib.Path('/tmp/x'),'s1')"` → sessions/s1.goals.json を '[' 200000 個にすると RecursionError の traceback（Python 3.14.7）
- 前提: recorded_goals は UnicodeDecodeError だけを包む
  - path: plugins/spec-autopilot/scripts/goal.py:92-95
- 前提: add_goal の受け口は (OSError, ValueError) で、受けた記録を別の名前に残して今の親だけで続ける
  - path: plugins/spec-autopilot/scripts/goal.py:110-116
- 前提: Stop hook は goal_demand の例外を全部受け、型名を why で出す
  - path: plugins/spec-autopilot/hooks/stop.py:470-473
- 前提: goal.py は session から import できる（下の層）
  - path: plugins/spec-autopilot/scripts/goal.py:24
- 過去: #399（PR 408）が recorded_specs で同じ包み方を入れ、その評価役が recorded_goals の残りを #407 にした。同じ Issue を直す PR・spec は、gh の検索（PR 408 だけが当たり、#407 を作った PR）と git grep（0 件）で無いと確かめた

## 作り方
recorded_goals で、読めない形（RecursionError を含む）を元の型名を書いた ValueError に包み（OSError・ValueError はそのまま上げる）、add_goal の NOTE の型名を session.type_name で元の型名にする（docs/adr/2026-12-09-goals-record-407.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | recorded_goals が RecursionError を ValueError に包み、add_goal の今の受け口で退避して続ける。NOTE は type_name で元の型名を出す | 全部 |
| R2 | Stop hook は今のまま why で元の型名を出す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の repo と SPEC_AUTOPILOT_HOME で sessions/<id>.goals.json を深い入れ子（'[' 200000 個）にし、L の spec に approve --goal を回す。手元の Python の json.loads が RecursionError を上げないときは、json.loads を差し替えて同じに回す | base は traceback で落ちる。tip は traceback を出さず rc 0、NOTE に RecursionError と残した名前、goals.json.broken-<時刻> がある、goals.json は今の親だけ |
| R2 | 手元で実物 | 同じ goals.json で Stop hook（hooks/stop.py）に停止の入力を渡す | base も tip も、goals.json が読めない理由（RecursionError）で止める |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: S
- playbook: bug-fix
- 想定する脅威: 事故だけ（途中で切れた書き込み・壊れた記録）。敵対的に作った記録は対象にしない

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境:
- QA の書き込み先:
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:
- ロールバック:
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
