# 依る spec が done で記録から外れても、後の spec を approve --queue で承認できるようにする（Issue 273）

- ADR: docs/adr/2026-12-03-fix-273-done-dependency.md

## 目的
人の発言:「273 から始めて」。Issue 273 の直し。

目的の spec の子を 1 本ずつ回すと、先の子は done になってセッションの記録から外れる。その後に、先の子に依る子を `approve --queue` で承認しようとすると「依る spec がこのセッションの記録に無い」で止まり、`--queue` を外しても止まる。handbook-router の子 7・8 で当たり、記録を手で戻して回避した。直すと、手で戻さずに承認でき、`lineup.py next` が依る spec の先端に載せて着手する。

## 要件
- R1: 依る spec がこのセッションの記録に無く、その名前が `/` を含まず `.`・`..` でもなく、後の spec と同じ置き場（`docs/specs/`）に同じ名前の spec があり、その state.json の phase が done のとき、`autopilot.py approve <後の spec> --queue` は通り、後の spec と依る spec の対を記録する（続く `lineup.py next` が依る spec の上に載せて着手する）。
- R2: 依る spec が記録に無く、その名前が `/` を含むか `.`・`..` か、同じ置き場の同じ名前の spec が無いか、state.json が無い・読めないか、phase が done でないとき、`approve --queue` は今と同じ「依る spec … がこのセッションの記録に無い」の ERROR で止まる。

## 非目標
- 別の worktree にある done の依る spec を引くこと（state.json は git に載らず、別の worktree からは phase を読めない）
- done 以外（block など）で記録から外れた依る spec を引くこと
- 文書（command・reference）に規則を足すこと

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:996-1009（queue_lint）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1032-1040（enqueue）
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1087
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1109
- 別の実装: plugins/spec-autopilot/scripts/lineup.py:123-140
  - メモ: released。記録から外れた依る spec を対から引く
- 手本: plugins/spec-autopilot/tests/test_lineup.py:130（test_queue_refuses_a_dependency_that_this_session_has_not_approved）
- 手本: plugins/spec-autopilot/tests/test_lineup.py:694（test_next_starts_a_dependent_spec_after_cmd_done_dropped_its_dependency_from_the_record）
- 同じ入力: state.json、lineup-after.json、SPEC_AUTOPILOT_HOME
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_lineup.py -q -n auto

## 変えない挙動
- 依る spec を承認していない spec の --queue は止まる: plugins/spec-autopilot/tests/test_lineup.py::test_queue_refuses_a_dependency_that_this_session_has_not_approved
- 依る spec の名前だけを state.json に書く: plugins/spec-autopilot/tests/test_lineup.py::test_queue_writes_only_the_directory_name_of_the_dependency_to_state_json
- 記録にある依る spec が done になった後の着手: plugins/spec-autopilot/tests/test_lineup.py::test_next_starts_a_dependent_spec_after_cmd_done_dropped_its_dependency_from_the_record

## 前提
- 目的に届く: 同じ worktree に子を置く目的の spec の流れでは届く。別の worktree に置いた後の spec は今のまま止まる
- 運用: なし（コードの判定だけで、人の手順は変わらない）
- 普通のやり方: なし（この plugin に固有の記録の仕組み）
- 過去: Issue 273 で、session.record_spec で記録に戻せば承認と着手が通ると確かめた（同じ Issue を直す PR・spec は gh と git grep で 0 件）
- 前提: done は spec をこのセッションの記録から外す
  - path: plugins/spec-autopilot/scripts/session.py:58-76（release）
- 前提: approve --queue は、依る spec が記録に無ければ ERROR にする
  - path: plugins/spec-autopilot/scripts/autopilot.py:1004-1005
  - コマンド: `python3 -m pytest <依る spec を done にしてから後の spec を approve --queue する一時のテスト>` → 「ERROR: 依る spec 2026-12-03-a がこのセッションの記録に無い。依る spec を先に承認する」で rc 1
- 前提: 承認のときに対を記録すれば、記録から外れた依る spec を lineup.py next が引ける
  - path: plugins/spec-autopilot/scripts/lineup.py:123-151（released と dependency）

## 作り方
queue_lint と enqueue で、依る spec を記録から名前で引けないときに、後の spec と同じ置き場の同じ名前のディレクトリを見て、state.json の phase が done ならそれを依る spec にする。引く処理は 1 つの関数にまとめ、両方から使う。対の記録と lineup.py の着手は今のまま。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 記録に無いとき、同じ置き場の done の spec を依る spec として引き、enqueue が対を記録する | 全部 |
| R2 | 引けなければ今の ERROR をそのまま出す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 依る spec を next・done まで回し、後の spec を approve --queue してから next を回すテスト | base で落ち、tip で通る（後の spec が building になり、after が依る spec の名前） |
| R2 | 手元で実物 | 同じ置き場の spec が無い・done でない・state.json が読めない・名前が `../<done の spec>` のときに approve --queue するテスト | 4 通りとも rc 1 で「記録に無い」の ERROR |

- 目的の確かめ: R1

## 制約
- 予算: 45 分
- 大きさ: M
- playbook: bug-fix
- 想定する脅威: 別の spec の done を依る spec に取り違えて、違う先端に載せると、`../` などを含む名前で置き場の外の state.json を読んで対に記録する（同じ置き場の、区切りを含まない同じ名前だけを引いて防ぐ）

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
