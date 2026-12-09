# 深い入れ子の JSON を、読む源で ValueError に包む（#410 の 1 本目）

- ADR: docs/adr/2026-12-10-json-recursion-410.md

## 目的
人の発言（順に）:「Issueを順次対応して」「直す中身が決まっているものはHITL不要で順次マージして良い」「次へ進む」。直す Issue は #410。

観測した事実: 深い入れ子の JSON（`'[' * 200000`）を json.loads に渡すと、Python 3.14 では RecursionError が上がる。scripts・hooks で json.loads を囲む try のうち、RecursionError（か Exception）を受けないものが、今の main で 19 か所ある（ast で数えた。Issue の 23 か所のうち、consent.record の 2 か所と stats.line は #413 の直しで load_state に寄り、Issue の transcript.py:288・290 は 1 つの json.loads を囲む 2 つの try だった）。どれも読めない記録を「空・None・飛ばす」で扱うつもりで ValueError を受けているが、RecursionError はすり抜ける。今の症状は箇所ごとに違う。見回り（watch.load）はそのセッションを見回れず stderr に 1 行を出し、runs.jsonl の読み（runlog.readable）は done の記録を ERROR で残さず、ほかは RecursionError が関数の外へ出る。Issue #410 は watch.load・preflight.load などで再現している。変えるファイルが 10 を超えるので、ファイルの塊ごとに 3 本の spec に分け、この spec は 1 本目（transcript.py・runlog.py・watch.py・preflight.py の 8 か所と、包む関数）にする。

できあがったら、この 4 ファイルの読み手は、深い入れ子の JSON を今の壊れた JSON と同じ扱いにする。2 本目・3 本目は同じ関数で残りを直す。

## 要件
- R1: transcript.py の、transcript の 1 行を読む処理（_record）・subagent の meta.json を読む処理（_finished_at）・subagent の transcript の行を読む処理（_last_row）は、読む JSON が深い入れ子のとき、壊れた JSON のときと同じ値（None・None・その行を飛ばす）にし、RecursionError を外へ出さない。
- R2: runlog.readable は、runs.jsonl の 1 行が深い入れ子の JSON のとき、壊れた行と同じくその行を飛ばし、ほかの行を返す。
- R3: watch.load（host の記録）と watch.limited（起こしのログ）は、読む JSON が深い入れ子のとき、壊れた JSON のときと同じ値（{}・False）を返す。
- R4: preflight.load（SSO のキャッシュ）と preflight.gdd_plugin_on（Claude Code の設定）は、読む JSON が深い入れ子のとき、壊れた JSON のときと同じ値（{}・True）を返す。
- R5: 上の 8 か所は、壊れた JSON・object・object でない JSON のとき、今と同じ値を返す。
- R6: state.load_state は、どの形の state.json でも、今と同じ例外の型・文を上げる（深い入れ子は `state.json が読めない（RecursionError）` の ValueError で、why は RecursionError）。

## 非目標
- 2 本目（autopilot.py・said.py・overnight.py・advisor_approval.py の 8 か所）と 3 本目（deploy.py・hooks/stop.py の 3 か所）の読み手を直すこと（変えるファイルが 10 を超えて大きさ L になるので、同じ Issue #410 の 2 本目・3 本目の spec で、この spec のマージの後に扱う。そのため、この spec の PR は Issue を閉じず `Refs #410` にし、Issue は 3 本目のマージの後に閉じる）
- session.recorded_specs と goal.recorded_goals の包み方を state.loads に寄せること（session は stages のほかを import しない下の層で、どちらも #399・#407 で直してあり、今は漏れていない）
- 版数を上げること（ほかの直しと合わせて、版数だけの PR で上げる）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/state.py:58-68（load_state）
  - メモ: JSON の文字列を読む state.loads を足し、load_state はそれで読む（load_state の例外の型・文は変えない）
- 変える: plugins/spec-autopilot/scripts/transcript.py:87-300（_record、_finished_at、_last_row）
  - メモ: json.loads を state.loads に替える（受け口の ValueError はそのまま）
- 変える: plugins/spec-autopilot/scripts/runlog.py:71-79（readable）
- 変える: plugins/spec-autopilot/scripts/watch.py:59-215（load、limited）
- 変える: plugins/spec-autopilot/scripts/preflight.py:61-195（gdd_plugin_on、load）
- 呼び出し元: plugins/spec-autopilot/scripts/transcript.py:101
- 呼び出し元: plugins/spec-autopilot/scripts/transcript.py:120
- 呼び出し元: plugins/spec-autopilot/scripts/transcript.py:191
- 呼び出し元: plugins/spec-autopilot/scripts/transcript.py:363
- 呼び出し元: plugins/spec-autopilot/scripts/transcript.py:429
- 呼び出し元: plugins/spec-autopilot/scripts/transcript.py:312
- 呼び出し元: plugins/spec-autopilot/scripts/runlog.py:95
- 呼び出し元: plugins/spec-autopilot/scripts/watch.py:87
- 呼び出し元: plugins/spec-autopilot/scripts/watch.py:97
- 呼び出し元: plugins/spec-autopilot/scripts/watch.py:191
- 呼び出し元: plugins/spec-autopilot/scripts/watch.py:257
- 呼び出し元: plugins/spec-autopilot/scripts/watch.py:279
- 呼び出し元: plugins/spec-autopilot/scripts/watch.py:300
- 呼び出し元: plugins/spec-autopilot/scripts/preflight.py:39
- 呼び出し元: plugins/spec-autopilot/scripts/preflight.py:199
- 呼び出し元: plugins/spec-autopilot/scripts/preflight.py:203
- 呼び出し元: plugins/spec-autopilot/scripts/preflight.py:208
- 別の実装: plugins/spec-autopilot/scripts/session.py:23-33
  - メモ: recorded_specs が深い入れ子を元の型名を書いた ValueError に包む（#399。変えない）
- 別の実装: plugins/spec-autopilot/scripts/goal.py:87-97
  - メモ: recorded_goals が同じく包む（#407。変えない）
- 同じ入力: isSidechain、finished、timestamp、startUrl、enabledPlugins、is_error
- 手本: plugins/spec-autopilot/scripts/state.py:58-73
  - メモ: load_state が RecursionError などを元の型名を書いた ValueError に包む形と、why
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_watch.py plugins/spec-autopilot/tests/test_runlog.py plugins/spec-autopilot/tests/test_anomalies.py plugins/spec-autopilot/tests/test_stop_bounds.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_load_state_object_413.py plugins/spec-autopilot/tests/test_type_names_404.py plugins/spec-autopilot/tests/test_rollback.py plugins/spec-autopilot/tests/test_after_done.py plugins/spec-autopilot/tests/test_lower_modules_equivalence.py plugins/spec-autopilot/tests/test_autopilot.py::test_stop_hook_survives_broken_transcript_lines -q -n auto

## 変えない挙動
- transcript の壊れた行があっても Stop hook は止まらずに判定する: plugins/spec-autopilot/tests/test_autopilot.py::test_stop_hook_survives_broken_transcript_lines
- 異常の数え方は、壊れた行・object でない行を飛ばす: plugins/spec-autopilot/tests/test_anomalies.py::test_anomalies_skips_broken_lines_non_objects_and_rows_without_a_timestamp_under_since
- host の記録が無いまま止まったセッションを見回りが知らせる: plugins/spec-autopilot/tests/test_watch.py::test_reports_a_stopped_session_whose_host_was_never_recorded
- load_state は object でない state.json を ValueError にする: plugins/spec-autopilot/tests/test_load_state_object_413.py::test_load_state_raises_a_value_error_with_the_sentence_for_a_state_json_that_is_not_an_object
- 深い入れ子の親の state.json を RecursionError の型名で知らせる: plugins/spec-autopilot/tests/test_type_names_404.py::test_goal_names_the_parent_with_a_deeply_nested_state_json_by_recursion_error

## 前提
- 目的に届く: この 4 ファイルの 8 か所は、深い入れ子の JSON で traceback にならなくなる。残りの 11 か所（2 本目の 8 か所・3 本目の 3 か所）は届かない（非目標）
- 運用: なし（コードの直しだけで、人や main が続けて行う作業は無い）
- 普通のやり方: 読む源で、期待しない例外を ValueError に包み、読み手の受け口を変えないのは、この repo の load_state（#389）・recorded_specs（#399）・recorded_goals（#407）が取った形
- 過去: #389・#399・#407 が読む源を 1 か所ずつ包んだ。#407 の相談役が残りを「範囲を広げる提案」に挙げ、#410 にした（Issue #410 の本文）
- 前提: 深い入れ子の JSON で json.loads は RecursionError を上げる
  - コマンド: `python3 -c "import json; json.loads('['*200000)"` → RecursionError（Python 3.14）
- 前提: 8 か所の受け口は ValueError か (OSError, ValueError) などを受け、RecursionError と Exception を受けない
  - path: plugins/spec-autopilot/scripts/transcript.py:90-92
  - path: plugins/spec-autopilot/scripts/transcript.py:275-277
  - path: plugins/spec-autopilot/scripts/transcript.py:291-293
  - path: plugins/spec-autopilot/scripts/runlog.py:74-77
  - path: plugins/spec-autopilot/scripts/watch.py:60-64
  - path: plugins/spec-autopilot/scripts/watch.py:211-214
  - path: plugins/spec-autopilot/scripts/preflight.py:68-71
  - path: plugins/spec-autopilot/scripts/preflight.py:191-195
- 前提: watch.load が {} を返すとき、SessionStart hook の record_host は新しい host の記録で上書きし、Stop hook の note_stop は書かずに返る（壊れた JSON のときの今の扱い。深い入れ子も同じになる）
  - path: plugins/spec-autopilot/scripts/watch.py:87-89
  - path: plugins/spec-autopilot/scripts/watch.py:97-99
- 前提: 見回りの tick は 1 つのセッションの例外を stderr の 1 行にして次へ進み、done の記録（record_after_done）は例外を ERROR の 1 行にして行を足さない
  - path: plugins/spec-autopilot/scripts/watch.py:316-319
  - path: plugins/spec-autopilot/scripts/runlog.py:101-103
- 前提: state は stages のほかを import せず、stages は carry を、carry は標準ライブラリだけを import する（transcript・runlog・watch・preflight が state を import しても輪はできない）
  - path: plugins/spec-autopilot/scripts/state.py:2-5
  - path: plugins/spec-autopilot/scripts/carry.py:5
  - path: plugins/spec-autopilot/tests/test_import_layers.py:233-237
- 前提: load_state は RecursionError などを元の型名を書いた ValueError に包み、why は元の型名を返す
  - path: plugins/spec-autopilot/scripts/state.py:58-73

## 作り方
state.py に `loads(text, what="JSON")` を足す。json.loads の ValueError（JSONDecodeError を含む）はそのまま上げ、それ以外の例外（RecursionError など）は `{what} が読めない（<元の型名>）` の ValueError に `from e` で包む。load_state は `loads(..., "state.json")` で読み、文は今と同じ「state.json が読めない（…）」になる。object の確かめも今のまま。transcript.py・runlog.py・watch.py・preflight.py は json.loads を直に呼ばず、state.loads で読む。読み手の受け口は変えない（docs/adr/2026-12-10-json-recursion-410.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | transcript の 3 か所が state.loads で読み、今の except ValueError が受ける | 全部 |
| R2 | readable が state.loads で読み、今の except ValueError が受ける | 全部 |
| R3 | watch の 2 か所が state.loads で読み、今の受け口が受ける | 全部 |
| R4 | preflight の 2 か所が state.loads で読み、今の受け口が受ける | 全部 |
| R5 | state.loads は ValueError をそのまま上げ、成功した値はそのまま返す | 全部 |
| R6 | load_state は state.loads で読み、包む文と型は今と同じ | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | transcript の行・meta.json・subagent の行に `'[' * 200000` を置き、3 つの処理を呼ぶ（Stop hook の入口からも 1 回回す） | base は RecursionError、tip は None・None・その行を飛ばす |
| R2 | 手元で実物 | runs.jsonl に深い入れ子の行と普通の行を置いて readable を回す。done の記録（record_after_done）からも 1 回回す | base は RecursionError（done の記録は ERROR で行を足さない）、tip は普通の行だけを返し、done の記録は行を足す |
| R3 | 手元で実物 | 一時の SPEC_AUTOPILOT_HOME に深い入れ子の host の記録（`'[' * 200000`）と起こしのログ（limited は `{…}` を抜き出してから読むので、`'{"a":' * 200000 + '1' + '}' * 200000`）を置き、watch.load・limited を呼ぶ。見回りの入口（tick）からも 1 回回す | base は RecursionError（tick は stderr の 1 行で、そのセッションを見回らない）、tip は {}・False |
| R4 | 手元で実物 | 深い入れ子の SSO のキャッシュと settings.json を置き、preflight.load・gdd_plugin_on を呼ぶ | base は RecursionError、tip は {}・True |
| R5 | 手元で実物 | 8 か所に壊れた JSON・object・object でない JSON を渡す | base と tip で返す値が同じ |
| R6 | 手元で実物 | state.json を object・壊れた JSON・非 UTF-8・深い入れ子・object でない JSON・無いファイルにして load_state を呼ぶ | base と tip で例外の型・文、why の値が同じ |

- 目的の確かめ: R3

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: bug-fix
- 想定する脅威: 事故だけ（途中で切れた書き込み・壊れた記録・深い入れ子の記録）。敵対的に作った記録は対象にしない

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
