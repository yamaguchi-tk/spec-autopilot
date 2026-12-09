# 包んだ記録の読めない理由を、包む前の元の型名で知らせる（after・goal・advisor_approval・agent_gate）

- ADR: docs/adr/2026-12-09-type-names-404.md

## 目的
人の発言（順に）:「Issueを順次対応して」「直す中身が決まっているものはHITL不要で順次マージして良い」「次へ進む」、`/goal` で「すべてのIssueを実装して」。直す Issue は #404（#400 の独立レビューの low から作った Issue）。

観測した事実: `state.load_state` と `after.pairs` は、読めない形の例外（深い入れ子の RecursionError など）を ValueError に包んで上げる（#389）。ところが次の 5 か所は、知らせの文の型名を `type(e).__name__` で作るので、元の型名ではなく `（ValueError）` を出す。同じファイルが読めないことを知らせる文が、読み手によって違う型名になる（`waits.py`・`hooks/session_start.py`・`hooks/stop.py` は #400・#401・#399 で元の型名にそろえた）。

できあがったら、5 か所の文も元の型名（RecursionError など）を出し、同じ読めない記録について、どの知らせも同じ型名になる。

## 要件
- R1: SPEC_AUTOPILOT_HOME の lineup-after.json が深い入れ子の JSON（読むと RecursionError）のとき、後の spec を依る spec の後ろに並べる承認（`autopilot.py approve <dir> --by .. --queue` で依る spec が 1 本のとき）が出す NOTE は、`lineup-after.json が読めない（RecursionError）` を含む。
- R2: 目的の spec の子の state.json が深い入れ子の JSON のとき、`autopilot.py goal <親>` が出す ERROR は、`<子の名前> が読めない（RecursionError）` を含む。
- R3: 目的の spec（親）の state.json が深い入れ子の JSON のとき、`autopilot.py goal <親>` が出す ERROR は、`<親の名前> の state.json が読めない（RecursionError）` を含む。
- R4: block した spec の state.json が、相談役の否を数える時点で深い入れ子の JSON のとき、`autopilot.py approve <dir> --by .. --by-advisor` が出す誤りの文は、`state.json が読めない（RecursionError）ので、block より前の否を数えられない` を含む。
- R5: building の spec の state.json が、評価役の起動を記録する時点で深い入れ子の JSON のとき、評価役の起動を記録する PreToolUse hook（hooks/agent_gate.py）が stderr に出す 1 行は、`評価役の起動を記録できなかった（RecursionError）` を含む。
- R6: 包んでいない例外（JSONDecodeError・UnicodeDecodeError・FileNotFoundError、object でない state.json の ValueError）のときは、5 か所の文の型名は今と同じ。

## 非目標
- 5 か所の文の型名のほか（rc・止め方・退避・続け方）を変えること
- 読めない形を包む源を増やすこと（#410 で扱う）
- 版数を上げること（ほかの直しと合わせて、版数だけの PR で上げる）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/after.py:39-53（remember）
  - メモ: after.py は state を import しない下の層なので、`type(e.__cause__ or e).__name__` を書く
- 変える: plugins/spec-autopilot/scripts/goal.py:247-270（cover）
  - メモ: 型名は session.type_name（goal.py は session を import 済み）
- 変える: plugins/spec-autopilot/scripts/goal.py:317-340（cmd）
- 変える: plugins/spec-autopilot/scripts/advisor_approval.py:240-267（reply_errors）
  - メモ: 型名は state.why（advisor_approval.py は state を import 済み）
- 変える: plugins/spec-autopilot/hooks/agent_gate.py:131-139（record_review_launch）
  - メモ: 型名は state.why。agent_gate.py は state を import していないので、`from state import why` を足す（scripts は sys.path に入れ済み）
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1036
  - メモ: approve --queue が remember を呼ぶ
- 呼び出し元: plugins/spec-autopilot/scripts/goal.py:293
- 呼び出し元: plugins/spec-autopilot/scripts/goal.py:348
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1105
  - メモ: approve --by-advisor が reply_errors を呼ぶ
- 呼び出し元: plugins/spec-autopilot/scripts/light.py:46
- 呼び出し元: plugins/spec-autopilot/scripts/goal.py:245
  - メモ: child_errors（目的の spec の子の承認）が reply_errors を呼ぶ
- 呼び出し元: plugins/spec-autopilot/hooks/agent_gate.py:147
- 別の実装: plugins/spec-autopilot/scripts/state.py:68-70
  - メモ: why（元の型名を出す）。session.type_name も同じ形
- 同じ入力: lineup-after.json
- 手本: plugins/spec-autopilot/tests/test_lineup_missing_state.py:21-50
  - メモ: 深い入れ子の記録で RecursionError を上げさせる deep の fixture を使い回す
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_goal_done.py plugins/spec-autopilot/tests/test_lineup_missing_state.py plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_agent_gate.py plugins/spec-autopilot/tests/test_import_layers.py -q -n auto

## 変えない挙動
- 子の state.json が壊れた JSON のとき、goal は JSONDecodeError の型名で ERROR を出す: plugins/spec-autopilot/tests/test_goal_done.py::test_goal_names_a_child_whose_state_json_cannot_be_read_and_does_not_finish_the_parent
- 子の state.json が object でないとき、goal は ValueError の型名で ERROR を出す: plugins/spec-autopilot/tests/test_goal_done.py::test_goal_names_a_child_whose_state_json_is_not_an_object
- agent_gate は building の spec に評価役の起動を記録して通す: plugins/spec-autopilot/tests/test_agent_gate.py::test_gate_records_a_reviewer_launch_in_the_building_spec_and_allows_it

## 前提
- 目的に届く: 5 か所の型名を、包む前の型名（`__cause__` の型名）にすれば、同じ記録の知らせが読み手によらずそろう
- 運用: なし（コードの直しだけで、人や main が続けて行う作業は無い）
- 普通のやり方: 包んだ例外の元の型名を `__cause__` から出すのは、この repo が #400（waits.py）・#401（session_start.py）・#399（stop.py・session.py）で取った形
- 前提: 5 か所は型名を type(e).__name__ で作る
  - path: plugins/spec-autopilot/scripts/after.py:51
  - path: plugins/spec-autopilot/scripts/goal.py:268
  - path: plugins/spec-autopilot/scripts/goal.py:337
  - path: plugins/spec-autopilot/scripts/advisor_approval.py:266
  - path: plugins/spec-autopilot/hooks/agent_gate.py:138
- 前提: load_state と pairs は読めない形を元の型名を書いた ValueError に `from e` で包む
  - path: plugins/spec-autopilot/scripts/state.py:58-65
  - path: plugins/spec-autopilot/scripts/after.py:25-36
- 前提: why は `__cause__` があればその型名を返す
  - path: plugins/spec-autopilot/scripts/state.py:68-70
- 前提: record_review_launch が深い入れ子の state.json で stderr に出すのは、review_gate_of が読めた直後に記録が壊れたときだけ（review_gate_of は読めない spec を除くので、hook の経由では競合のときだけ届く。QA は関数を直に呼ぶ）
  - path: plugins/spec-autopilot/hooks/agent_gate.py:115-148
- 前提: approve --by-advisor が reply_errors を呼ぶ前に、spec の state.json はほかの処理が読む（reply_errors の行は、読めた後に記録が壊れたときだけ届く。QA は関数を直に呼ぶ）
  - path: plugins/spec-autopilot/scripts/autopilot.py:1105
- 前提: goal.py の object でない state.json の ValueError は `__cause__` を持たない
  - path: plugins/spec-autopilot/scripts/goal.py:264-265
- 過去: #400（PR 405）が waits.py の 2 か所を why にそろえ、その独立レビューが残りの 5 か所を #404 にした。同じ Issue を直す PR・spec は、gh の検索（PR 405 だけが当たり、#404 を作った PR）と git grep（#407 の spec の非目標の 1 行だけ）で無いと確かめた

## 作り方
5 か所の型名を、包む前の型名にする。after.py は state を import しない下の層なので `type(e.__cause__ or e).__name__` を書き、goal.py は session.type_name、advisor_approval.py と agent_gate.py は state.why を使う（docs/adr/2026-12-09-type-names-404.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | remember の NOTE の型名を `type(e.__cause__ or e).__name__` にする | 全部 |
| R2 | cover の unreadable の型名を session.type_name にする | 全部 |
| R3 | cmd の親の ERROR の型名を session.type_name にする | 全部 |
| R4 | advisor_approval.reply_errors（approve --by-advisor と子の承認が呼ぶ）の文の型名を state.why にする | 全部 |
| R5 | agent_gate.record_review_launch の stderr の型名を state.why にする（state の import を足す） | 全部 |
| R6 | `__cause__` が無い例外は今の型名のまま出る | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の repo と SPEC_AUTOPILOT_HOME で lineup-after.json を深い入れ子にし、依る spec が 1 本の後の spec に approve --queue を回す。手元の Python の json.loads が RecursionError を上げないときは、deep の fixture で json.loads を差し替える | base は NOTE に（ValueError）、tip は（RecursionError） |
| R2 | 手元で実物 | 子の state.json を深い入れ子にして autopilot.py goal <親> を回す | base は（ValueError）、tip は（RecursionError）。rc は同じ |
| R3 | 手元で実物 | 親の state.json を深い入れ子にして autopilot.py goal <親> を回す | base は（ValueError）、tip は（RecursionError）。rc は同じ |
| R4 | 手元で実物 | block した spec の state.json を、reply_errors が読む時点で深い入れ子にして reply_errors を呼ぶ | base は（ValueError）、tip は（RecursionError） |
| R5 | 手元で実物 | building の spec の state.json を深い入れ子にして record_review_launch を呼ぶ | base は stderr に（ValueError）、tip は（RecursionError） |
| R6 | 手元で実物 | 変えない挙動のテストと、壊れた JSON・非 UTF-8 の記録で同じ 5 か所を回す | base と tip で型名が同じ |

- 目的の確かめ: R2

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
