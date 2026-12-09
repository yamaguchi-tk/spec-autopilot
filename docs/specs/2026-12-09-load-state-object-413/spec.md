# object でない state.json を、load_state で 1 か所に確かめる

- ADR: docs/adr/2026-12-09-load-state-object-413.md

## 目的
人の発言（順に）:「Issueを順次対応して」「直す中身が決まっているものはHITL不要で順次マージして良い」「次へ進む」。直す Issue は #413（#411 の相談役の「範囲を広げる提案」と評価役の low から作った Issue）。

観測した事実: `state.load_state` は、state.json が JSON として読めても object でない（`[1]`・`null`・`"x"`）値をそのまま返す。読む側は、object かを自分で確かめる読み手（goal.py の load_object、advisor_approval.reply_errors、state.read_specs、lineup.released、stats.line の 5 か所が、ValueError を上げる 2 行の写しを持つ。文は「state.json が object でない」と「dict でない」の 2 種）と、確かめずに `.get` を呼んで AttributeError を出す読み手に分かれる。そのため、同じ `[1]` の state.json について、Stop hook は「判定できない（AttributeError）」、goal <親> は「state.json が読めない（ValueError）」と、知らせの型名が読み手によって違う。CLI の lint・status・check・done・approve は、壊れた JSON では JSONDecodeError（ValueError の仲間）で、`[1]` では AttributeError で落ちる。

できあがったら、object でない state.json は load_state が 1 か所で ValueError にし、どの読み手もほかの読めない形と同じ受け口で扱う。読み手ごとの写しは無くなる。

## 要件
- R1: このセッションが引き受けた building の spec の state.json が `[1]` のとき、Stop hook が出す止める理由は `<spec の名前>: 判定できない（ValueError）` を含む。
- R2: spec の state.json が `[1]`・`null`・`"x"` のとき、`autopilot.py lint|status|check|done <dir>` と `autopilot.py approve <dir> --by ..` の stderr は `ValueError` と `state.json が object でない` を含み、`AttributeError` を含まない。rc は今と同じ（壊れた JSON のとき JSONDecodeError〔ValueError の仲間〕で落ちるのと同じ扱い）。
- R3: object でない state.json のときに今 1 行で知らせている出力は、文と rc が今と同じ。`autopilot.py goal <親>`（親・子の state.json）、`autopilot.py approve <dir> --by .. --by-advisor`（相談役の否を数える途中）、`lineup.py next`（読めない spec の ERROR）、依る spec の state.json が読めないときの approve --queue の断り。
- R4: object の state.json と、今の読めない形（壊れた JSON・非 UTF-8・深い入れ子・無いファイル）のときの、読み手の出力・rc・続け方は今と同じ。例外は stats.line の深い入れ子で、今の RecursionError の traceback が `読めない（ValueError: …）` の 1 行になる（load_state が ValueError に包むため）。
- R5: goal.py・advisor_approval.py・state.py・lineup.py・stats.py に、state.json を読んだ値が object かを確かめる 2 行の写し（`isinstance(…, dict)` で ValueError を上げる行）が無い。goal.py に load_object が無い。stats.line は state.json を json.loads で直に読まず、load_state で読む。
- R6: state.json が `[1]`・`null`・`"x"` のとき、Stop hook（hooks/stop.py）・実装役と評価役の起動の門（hooks/agent_gate.py）・SessionStart（hooks/session_start.py）の止める・通すは今と同じ。

## 非目標
- state.json を json.loads で直に読む 2 か所（hooks/agent_gate.py の problem・consent.record）を load_state に寄せること（Issue #413 が名指ししておらず、足すと変えるファイルが 7 になり大きさ L になる〔autopilot.py:417 の閾は変える 6〕。同じ Issue #413 の 2 本目の spec で扱い、この spec のマージの後に着手する。そのため、この spec の PR は Issue を閉じず `Refs #413` にし、Issue は 2 本目のマージの後に閉じる）
- CLI（lint・status・check・done・approve など）で、読めない state.json を traceback でなく 1 行で知らせること（壊れた JSON も今は traceback で、読めない形すべての扱いを変える別の設計になる）
- 受け口の `except` から AttributeError を外すこと（AttributeError は object でない state.json のほかに、object の中の値の形からも出うる）
- 版数を上げること（ほかの直しと合わせて、版数だけの PR で上げる）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/state.py:58-90（load_state、read_specs）
  - メモ: load_state で object でなければ ValueError("state.json が object でない") を上げる。read_specs の 2 行の写しを外す
- 変える: plugins/spec-autopilot/scripts/stats.py:51-59（line）
  - メモ: json.loads の直読みと 2 行の写しを外し、state.load_state で読む（state は stages のほかを import しない下の層。tests/test_import_layers.py:233-237。stats が state を import して層のテストが通るかは T1 で先に確かめる）
- 変える: plugins/spec-autopilot/scripts/goal.py:38-46（load_object）
  - メモ: load_object を外し、呼ぶ 7 か所を load_state に戻す
- 変える: plugins/spec-autopilot/scripts/advisor_approval.py:260-270（reply_errors）
  - メモ: 2 行の写しを外す
- 変える: plugins/spec-autopilot/scripts/lineup.py:132-148（released）
  - メモ: 2 行の写しを外す
- 呼び出し元: plugins/spec-autopilot/hooks/stop.py:455
  - メモ: judge が load_state を呼び、Exception で受けて「判定できない（型名）」にする
- 呼び出し元: plugins/spec-autopilot/hooks/agent_gate.py:120
- 呼び出し元: plugins/spec-autopilot/hooks/agent_gate.py:135
  - メモ: record_review_launch が Exception で受けて stderr に state.why(e) を出す。`[1]` では型名が AttributeError から ValueError に変わり、通すことは変わらない
- 呼び出し元: plugins/spec-autopilot/hooks/session_start.py:95
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:593
  - メモ: lint が load_state(d).get を呼ぶ（受け口なし）
- 呼び出し元: plugins/spec-autopilot/scripts/waits.py:23
- 呼び出し元: plugins/spec-autopilot/scripts/consent.py:46
- 呼び出し元: plugins/spec-autopilot/scripts/watch.py:163
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:321
  - メモ: 載せていないほかの load_state の呼び出し元（autopilot.py・overnight.py・goal.py・consent.py・light.py・lineup.py・morning.py・regression.py・waits.py の残り）は、`[1]` で上がる例外の型名が AttributeError から ValueError に変わるだけで、受け口の扱い（受けない・ValueError と AttributeError の両方を受ける・Exception を受ける）は同じ
- 別の実装: plugins/spec-autopilot/scripts/after.py:25-36
  - メモ: pairs は読めた値が期待する形でなければ ValueError にする（同じ考え方）
- 同じ入力: state.json
- 手本: plugins/spec-autopilot/tests/test_nonobject_state_411.py
  - メモ: 配列（`[1]`）の state.json を書くテストの形を使い回す。`null`・`"x"` の 2 形は新しくテストに足す
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_nonobject_state_411.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_goal_done.py plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_type_names_404.py plugins/spec-autopilot/tests/test_lineup_missing_state.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_agent_gate.py plugins/spec-autopilot/tests/test_stats.py -q -n auto

## 変えない挙動
- 親の state.json が配列のとき、goal <親> は ValueError の 1 行で断り、state.json を書き換えない: plugins/spec-autopilot/tests/test_nonobject_state_411.py::test_goal_names_the_parent_with_an_array_state_json_by_value_error_and_keeps_it
- 相談役の否を数える途中で state.json が配列になったとき、approve --by-advisor は ValueError の文で断る: plugins/spec-autopilot/tests/test_nonobject_state_411.py::test_approve_by_advisor_error_names_value_error_and_does_not_approve_when_the_state_json_becomes_an_array_while_counting_refusals
- 子の state.json が object でないとき、goal は ValueError の型名で ERROR を出す: plugins/spec-autopilot/tests/test_goal_done.py::test_goal_names_a_child_whose_state_json_is_not_an_object
- 親の state.json が深い入れ子のとき、goal は RecursionError の型名で ERROR を出す: plugins/spec-autopilot/tests/test_type_names_404.py::test_goal_names_the_parent_with_a_deeply_nested_state_json_by_recursion_error

## 前提
- 目的に届く: load_state が object でない値を ValueError にすれば、受け口を持つ読み手は今の `except (OSError, ValueError)`・`except Exception` でそのまま受け、写しの 2 行は要らなくなる
- 運用: なし（コードの直しだけで、人や main が続けて行う作業は無い）
- 普通のやり方: 読み込みの関数が、期待する形でない値を ValueError にして読めない形と同じに扱うのは、この repo の after.pairs（after.py:34-35）が取った形
- 前提: load_state は object かを確かめずに返す
  - path: plugins/spec-autopilot/scripts/state.py:58-65
- 前提: object かを確かめる 2 行の写しが 5 か所ある（この spec は 5 か所とも外す）
  - path: plugins/spec-autopilot/scripts/goal.py:40-45
  - path: plugins/spec-autopilot/scripts/advisor_approval.py:265-266
  - path: plugins/spec-autopilot/scripts/state.py:81-82
  - path: plugins/spec-autopilot/scripts/lineup.py:142-143
  - path: plugins/spec-autopilot/scripts/stats.py:56-57
- 前提: state.json を json.loads で直に読む読み手が 3 か所ある（stats.line はこの spec で寄せる。ほかの 2 か所は 2 本目）
  - path: plugins/spec-autopilot/scripts/stats.py:55
  - path: plugins/spec-autopilot/hooks/agent_gate.py:99
  - path: plugins/spec-autopilot/scripts/consent.py:127
- 前提: Stop hook は judge の例外を Exception で受け、型名を「判定できない（型名）」に出す
  - path: plugins/spec-autopilot/hooks/stop.py:454-457
- 前提: load_state を受け口で囲む読み手は、ValueError か Exception を受ける（hook の止める・通すは変わらない）
  - path: plugins/spec-autopilot/hooks/agent_gate.py:117-122
  - path: plugins/spec-autopilot/hooks/session_start.py:93-104
  - path: plugins/spec-autopilot/scripts/waits.py:21-26
  - path: plugins/spec-autopilot/scripts/watch.py:160-168
- 過去: #411（PR 414）が goal.py と advisor_approval.py の読み手を、読み手ごとの確かめで直した。その相談役が load_state で 1 か所に確かめる案を「範囲を広げる提案」として挙げ、#413 にした。同じ Issue を直す PR・spec は、gh の検索（PR 414 だけが当たる）で無いと確かめた

## 作り方
load_state で、読めた値が object でなければ `ValueError("state.json が object でない")` を上げる。5 か所の写し（goal.load_object・reply_errors・read_specs・lineup.released・stats.line）を外し、goal.py の呼ぶ側は load_state に戻し、stats.line は load_state で読む（docs/adr/2026-12-09-load-state-object-413.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | load_state が ValueError を上げ、stop.py の受け口が型名を出す | 全部 |
| R2 | load_state が ValueError("state.json が object でない") を上げる | 全部 |
| R3 | 写しの文と load_state の文はどちらも ValueError で、受け口の文は型名だけを使う | 全部 |
| R4 | object の値と、今の例外の流れは変えない | 全部 |
| R5 | 5 か所の写しを外し、goal.py の呼ぶ側を load_state に戻し、stats.line を load_state に寄せる | 全部 |
| R6 | hook の受け口は Exception か ValueError を受けるので、止める・通すは変わらない | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の repo で building の spec をセッションの記録に載せ、state.json を `[1]` にして hooks/stop.py に停止の入力を渡す | base は「判定できない（AttributeError）」、tip は「判定できない（ValueError）」。止める・通すは同じ |
| R2 | 手元で実物 | 一時の repo で spec の state.json を 3 形にして lint・status・check・done・approve を回す | base の stderr は AttributeError、tip は ValueError と「state.json が object でない」を含み AttributeError を含まない。rc は同じ |
| R3 | 手元で実物 | 変えない挙動のテストと、lineup.py next・approve --queue を 3 形の state.json で回す | base と tip で文・rc が同じ |
| R4 | 手元で実物 | object・壊れた JSON・非 UTF-8・深い入れ子・無いファイルで、R1〜R3 と同じ入口を回す | base と tip で出力・rc が同じ |
| R5 | 手元で実物 | tip の 5 ファイルで、isinstance(…, dict) を当てて ValueError を上げる写しと load_object を、stats.py で state.json の json.loads を git grep で数える | tip で 0 件（base は写し 5 か所・load_object・stats.py の直読み） |
| R6 | 手元で実物 | 3 形の state.json で、hooks/stop.py に停止の入力、hooks/agent_gate.py に実装役と評価役の起動の入力、hooks/session_start.py に開始の入力を渡す | base と tip で止める・通す（decision・permissionDecision・続ける指示の有無）が同じ |

- 目的の確かめ: R1

## 制約
- 予算: 90 分
- 大きさ: M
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
