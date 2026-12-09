# object でない state.json を、goal <親> と reply_errors で読めない記録の 1 行にする

- ADR: docs/adr/2026-12-09-nonobject-state-411.md

## 目的
人の発言（順に）:「Issueを順次対応して」「直す中身が決まっているものはHITL不要で順次マージして良い」「次へ進む」、`/goal` で「すべてのIssueを実装して」。直す Issue は #411（#404 の評価役の low から作った Issue）。

観測した事実: state.json が JSON として読めても object でない（`[1]` など）とき、`autopilot.py goal <親>` は親の state.json で、`advisor_approval.reply_errors` は block した spec の state.json で、`s.get` を呼んで AttributeError の traceback を出す。どちらも、読めない state.json を「state.json が読めない（型名）」の 1 行で知らせる受け口を持つが、`load_state` は object かを確かめないので、この形はその受け口を通らない。

できあがったら、object でない state.json も、ほかの読めない state.json と同じ 1 行で知らせ、traceback を出さない。

## 要件
- R1: 目的の spec（親）の state.json が JSON の配列（`[1]`）のとき、`autopilot.py goal <親>` は traceback を出さず、`<親の名前> の state.json が読めない（ValueError）` を含む ERROR を 1 行出して rc 1 で終わる。親の state.json は書き換えない。
- R2: block した spec の state.json が、相談役の否を数える時点で JSON の配列のとき、`autopilot.py approve <dir> --by .. --by-advisor` は traceback を出さず、`state.json が読めない（ValueError）ので、block より前の否を数えられない` を含む誤りの文を出して承認しない。
- R3: object の state.json と、今の読めない形（壊れた JSON・非 UTF-8・深い入れ子）のときの、2 か所の文・rc・続け方は今と同じ。

## 非目標
- load_state そのものに object の確かめを足すこと（呼ぶ側が scripts・hooks で 60 か所を超え、object でない値を別に扱う読み手がある）
- 同じ形のほかの読み手を直すこと（T3 で洗い出し、変えるファイルの外は Issue にする）
- 版数を上げること（ほかの直しと合わせて、版数だけの PR で上げる）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/goal.py:319-345（cmd）
  - メモ: 読んだ直後に object かを確かめ、ValueError にして今の except の 1 行に流す（cover が子の state.json で取っている形。goal.py:264-265）
- 変える: plugins/spec-autopilot/scripts/advisor_approval.py:240-270（reply_errors）
  - メモ: 同じく、読んだ直後に object かを確かめて ValueError にする
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1105
  - メモ: approve --by-advisor が reply_errors を呼ぶ
- 呼び出し元: plugins/spec-autopilot/scripts/goal.py:245
  - メモ: child_errors（目的の spec の子の承認）が reply_errors を呼ぶ
- 呼び出し元: plugins/spec-autopilot/scripts/light.py:46
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1502
  - メモ: goal の subcommand が goal.cmd を引く
- 別の実装: plugins/spec-autopilot/scripts/goal.py:259-268
  - メモ: cover は子の state.json が object でないとき ValueError にして 1 行に流す（手本）
- 同じ入力: state.json
- 手本: plugins/spec-autopilot/tests/test_type_names_404.py
  - メモ: 親の state.json を書き換えて goal <親> を回すテストと、approve --by-advisor の入口で state.json を書き換える競合を作るテストを使い回す
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_goal_done.py plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_type_names_404.py -q -n auto

## 変えない挙動
- 子の state.json が object でないとき、goal は ValueError の型名で ERROR を出す: plugins/spec-autopilot/tests/test_goal_done.py::test_goal_names_a_child_whose_state_json_is_not_an_object
- 親の state.json が深い入れ子のとき、goal は RecursionError の型名で ERROR を出す: plugins/spec-autopilot/tests/test_type_names_404.py::test_goal_names_the_parent_with_a_deeply_nested_state_json_by_recursion_error
- 相談役の否を数える途中で state.json が深い入れ子になったとき、approve --by-advisor は RecursionError の型名で断る: plugins/spec-autopilot/tests/test_type_names_404.py::test_approve_by_advisor_error_names_recursion_error_when_the_state_json_becomes_deeply_nested_while_counting_refusals

## 前提
- 目的に届く: 2 か所で読んだ直後に object かを確かめて ValueError にすれば、今の except の受け口が 1 行にする
- 運用: なし（コードの直しだけで、人や main が続けて行う作業は無い）
- 普通のやり方: 読んだ値が object でないときに ValueError にして受け口に流すのは、この repo の goal.py の cover（goal.py:264-265）と stats.py の line が取った形
- 前提: load_state は object かを確かめずに返す
  - path: plugins/spec-autopilot/scripts/state.py:58-65
- 前提: goal.py の cmd は読んだ直後に s.get を呼ぶ
  - path: plugins/spec-autopilot/scripts/goal.py:333-338
- 前提: reply_errors は読んだ直後に s.get を呼ぶ
  - path: plugins/spec-autopilot/scripts/advisor_approval.py:263-267
- 前提: approve --by-advisor が reply_errors を呼ぶ前に、spec の state.json はほかの処理が読む（reply_errors の行は、読めた後に記録が書き換わったときだけ届く。QA は入口で競合を作るか関数を直に呼ぶ）
  - path: plugins/spec-autopilot/scripts/autopilot.py:1105
- 過去: #404（PR 412）の評価役が、この 2 か所を差分の外の low として挙げ、#411 にした。同じ Issue を直す PR・spec は、gh の検索（PR 412 だけが当たり、#411 を作った PR）と git grep（当たり無し）で無いと確かめた

## 作り方
2 か所で、load_state の直後に `if not isinstance(s, dict): raise ValueError("state.json が object でない")` を置き、今の `except (OSError, ValueError)` の 1 行に流す（docs/adr/2026-12-09-nonobject-state-411.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | goal.py の cmd で、読んだ直後に object でなければ ValueError にする | 全部 |
| R2 | advisor_approval.reply_errors で、読んだ直後に object でなければ ValueError にする | 全部 |
| R3 | object の値と、今の例外の流れは変えない | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の repo で目的の spec を作り、親の state.json を `[1]` にして autopilot.py goal <親> を回す | base は AttributeError の traceback、tip は ERROR の 1 行・rc 1・traceback 無し・state.json は書き換わらない |
| R2 | 手元で実物 | block した spec で approve --by-advisor を回し、相談役の否を数える時点で state.json を `[1]` に書き換える（入口のテストで競合を作る） | base は AttributeError、tip は誤りの文を出して承認しない |
| R3 | 手元で実物 | 変えない挙動のテストと、object の state.json・壊れた JSON・非 UTF-8・深い入れ子の state.json で同じ 2 か所を回す | base と tip で文・rc が同じ |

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
