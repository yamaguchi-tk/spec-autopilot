# 目的の spec の直しで残した low を直す（CLI の入口の断り方と、否の子の親の写し）

- ADR: docs/adr/2026-12-04-goal-block-lows.md

## 目的
人の発言:「lowも修正して」。

PR 296（目的の spec で前の子が止まっても残りの要件を自走で進める）で、評価役が low として挙げ、直さずに PR 本文に残したものを直す。spec のディレクトリに打つ CLI が traceback で落ちる経路と、相談役が否を返した子の要件が「子の無い要件」に見える経路、ADR の誤った記述、テストの一覧の抜けである。

できあがったら、spec.md の無い spec のディレクトリと権限の無い spec のディレクトリに、4 つの CLI（autopilot.py・overnight.py・light.py・lineup.py）の、spec のディレクトリを取り spec.md か state.json を読むサブコマンドは、1 行の ERROR で終わり、traceback が出ない（spec.md 無しで動く autopilot.py の status・goal と、spec のディレクトリを取らない lineup.py next は今のまま動く）。否の子の spec.md を commit してから切り替えても、その子の要件は子の受け持ちのまま数えられる。

## 要件
- R1: state.json があり spec.md が無い spec のディレクトリに `light.py approve` か `lineup.py hold` を打ったとき、CLI は state.json を変えずに、spec.md が作業ツリーに無いことを 1 行の ERROR で出して 0 以外で終わる。
- R2: 権限の無い spec のディレクトリ（chmod 0）に overnight.py・light.py・lineup.py の dir を取るサブコマンドを打ったとき、CLI は権限が無いことを 1 行の ERROR で出して 0 以外で終わり、traceback を出さない。
- R3: 目的の spec の子の承認（`approve --queue --by-advisor`）が相談役の否で断られたとき、子の spec.md が親と親の要件を読める形なら、その子の spec.md を消した後も、`CLI goal` と Stop hook はその子を親の要件の受け持ちに数える。
- R4: 作り直しの ADR（docs/adr/2026-12-04-goal-block-continue-detached.md）の Consequences は、`lineup.py hold` が spec のディレクトリを 1 つ受け取り、spec.md の無いディレクトリを 1 行で断ることと、`lineup.py next` が spec のディレクトリを受け取らず spec.md の無い子を前の巡のまま扱うことを書き、「lineup.py は spec のディレクトリを 1 つずつ受け取る入口でない」の文を残さない。
- R5: test_goal_block.py の overnight.py の断る側の一覧は applied を含み、applied も spec.md の無いディレクトリで 1 行で断ることを確かめる。
- R6: 全量のテストを回すとき、テストは直した後も通る。

## 非目標
- light.py・lineup.py の判定（通す・止める）を変えること（断るのは、今 traceback で落ちる入力だけ）
- 否の子の phase を変えること（discovery のまま）
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/state.py:19-24（detached_error）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1098-1130（cmd_approve）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1455-1512（main）
- 変える: plugins/spec-autopilot/scripts/overnight.py:908-966（main）
- 変える: plugins/spec-autopilot/scripts/light.py:91-98（main）
- 変える: plugins/spec-autopilot/scripts/lineup.py:318-326（main）
- 変える: docs/adr/2026-12-04-goal-block-continue-detached.md（全体）
  - メモ: 25 行目の Consequences の文だけを変える
- 変える: plugins/spec-autopilot/tests/test_goal_block.py（全体）
  - メモ: 断る側の一覧に applied を足し、R1〜R3 のテストを足す
- 呼び出し元: plugins/spec-autopilot/tests/test_lineup.py:47
  - メモ: lineup.main を同じプロセスで呼ぶ
- 呼び出し元: plugins/spec-autopilot/tests/test_light.py:20
- 呼び出し元: plugins/spec-autopilot/tests/test_small_fixes_2.py:104-115
  - メモ: autopilot.main の PermissionError の 1 行の文面を確かめる
- 呼び出し元: plugins/spec-autopilot/tests/test_size.py:311-331
  - メモ: check の入口の断りの文を確かめる
- 呼び出し元: plugins/spec-autopilot/tests/test_goal_command.py:46
  - メモ: autopilot.main・lineup.main を同じプロセスで呼ぶ
- 別の実装: plugins/spec-autopilot/scripts/autopilot.py:1510-1511
  - メモ: PermissionError を 1 行にする処理。共通の関数へ移す
- 同じ入力: state.json、spec.md、parent
- 手本: plugins/spec-autopilot/tests/test_goal_block.py:209-218（overnight.py の断る側のテスト）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_goal_block.py plugins/spec-autopilot/tests/test_goal_child.py plugins/spec-autopilot/tests/test_goal_stop.py plugins/spec-autopilot/tests/test_goal_command.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_small_fixes_2.py plugins/spec-autopilot/tests/test_size.py -q

## 変えない挙動
- 相談役が否を返した子は Stop hook が求めない: plugins/spec-autopilot/tests/test_goal_stop.py::test_stop_does_not_demand_a_child_that_the_advisor_refused
- 否の後に聞き直した子は断られ discovery のまま: plugins/spec-autopilot/tests/test_goal_child.py::test_child_re_asked_after_a_no_from_the_advisor_about_it_is_refused_and_stays_discovery
- 親の行の無い子は断られ discovery のまま: plugins/spec-autopilot/tests/test_goal_child.py::test_child_without_a_parent_line_is_refused_and_stays_discovery
- lineup.py hold は自走中のレビュー待ちを脇に置く: plugins/spec-autopilot/tests/test_lineup.py::test_entry_hold_sets_a_review_wait_aside_as_a_command
- lineup.py next は spec.md の無い blocked の子を残して次の子に着手する: plugins/spec-autopilot/tests/test_goal_block.py::test_lineup_next_starts_the_queued_second_child_and_leaves_the_blocked_child_after_their_spec_md_is_gone
- 軽量フローの approve は人の返事なしに通る: plugins/spec-autopilot/tests/test_light.py::test_approve_needs_no_human_reply_and_marks_the_run_light

## 前提
- 目的に届く: 4 つの low の経路と、テストの一覧の抜けがなくなる。ほかの CLI（hooks・watch.py など）は spec のディレクトリを引数に取らないので対象にしない
- 運用: なし（CLI の入口の誤りの出し方と state.json の記録だけを変え、使い方は変わらない）
- 普通のやり方: CLI の入口で、予期できる環境の誤り（読めないファイル・無いファイル）を 1 行のメッセージにして終わる（autopilot.py の main が Issue 195 でそうしている）
- 過去: PR 296 の本文の「直していない low」に 4 件、最後の評価で 1 件（applied）。gh pr list で、同じ low を直す PR が無いことを確かめた
- 前提: light.py approve は spec.md の無い discovery の spec のディレクトリで traceback になる
  - コマンド: `python3 plugins/spec-autopilot/scripts/light.py approve <state.json だけの dir> --source x` → FileNotFoundError: .../spec.md
- 前提: lineup.py hold は spec.md の無い building の spec のディレクトリで traceback になる
  - コマンド: `python3 plugins/spec-autopilot/scripts/lineup.py hold <state.json だけの dir> --pr 1` → FileNotFoundError: .../spec.md
- 前提: overnight.py は権限の無い spec のディレクトリで、python 3.12・3.13・3.14 とも traceback になる（detached_error は os.path.isfile で見るので断らない）
  - コマンド: `python3.12 plugins/spec-autopilot/scripts/overnight.py report <chmod 0 の dir>` → PermissionError: .../state.json（3.13・3.14 も同じ）
- 前提: autopilot.py の main だけが PermissionError を 1 行にする
  - path: plugins/spec-autopilot/scripts/autopilot.py:1508-1511
- 前提: 子の state.json の parent は、子の承認が通ったときだけ書く
  - path: plugins/spec-autopilot/scripts/autopilot.py:1124-1125
- 前提: 受け持ちの表は spec.md が無いとき state.json の parent から親のつながりを読む
  - path: plugins/spec-autopilot/scripts/goal.py:142-155

## 作り方
state.py に、入口の断り方（spec.md の無い spec のディレクトリ、PermissionError）を 1 つにした関数を置き、4 つの CLI の main がそれを通してサブコマンドを呼ぶ。spec.md 無しで動くもの（autopilot.py の status・goal、lineup.py の next）だけを許す。子の承認が相談役の否で断られるときは、親の行が読める形なら state.json に親を写してから断る。ADR の文を直し、テストの一覧に applied を足す。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | light.py・lineup.py の main が共通の関数で detached_error を当てる | 全部 |
| R2 | 共通の関数が PermissionError を捕まえて 1 行で終える | 全部 |
| R3 | cmd_approve の子の道で、相談役の判定で断るときに parent_record を state.json に書く | 全部 |
| R4 | ADR の Consequences の文を直す | 全部 |
| R5 | NIGHT_COMMANDS に applied を足す | 全部 |
| R6 | 全量のテストを回す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | state.json だけの dir に light.py approve・lineup.py hold を打つ | base で traceback、tip で 1 行の ERROR と state.json 不変 |
| R2 | 手元で実物 | chmod 0 の dir に 3 つの CLI を python 3.12・3.13・3.14 で打つ | base で traceback、tip で権限の 1 行 |
| R3 | 手元で実物 | 一時の repo で否の子を作り、spec.md を消して `CLI goal`・Stop hook を回す | base で子の無い要件に見え、tip で否の子の受け持ちに数える |
| R4 | 手元で実物 | ADR を読み、lineup.py の hold・next の実際の挙動と突き合わせる | 文と挙動が合う |
| R5 | 手元で実物 | test_goal_block.py の applied のケースを回す | 通る |
| R6 | 手元で実物 | 全量のテストを回す | 全部通る |

- 目的の確かめ: R3

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: bug-fix
- 手戻り元: 2026-12-04-goal-block-continue

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境:
- QA の書き込み先:
- デプロイの起動:
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: なし
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
