# 外の原因の block からの resume は、ほかの spec が自走中なら断る

- ADR: docs/adr/2026-12-08-other-entrances-384.md

## 目的
Issue #384 を直す。同じセッションで、外の原因で block した spec の間に `lineup.py next` が次の spec に着手し、その後 `autopilot.py resume` で block した spec を戻すと、2 本が同時に自走中（building）になる。夜の行列は 1 本ずつ進める設計で、#382（PR 385）は block の後の承認し直しを、ほかの spec が自走中なら行列に入れる形にした。block の後に自走へ戻るもう 1 つの入口（外の原因の block からの resume）にも同じ境界を当てる。人の依頼は「#384 に進む」。#384 が挙げた残りの 3 つの入口（`light.py approve`・wait からの resume・done の後の approve）は、壁打ち中の承認（#382 が見ないとした形。plugins/spec-autopilot/scripts/waits.py:40-44）か、人の発言が要る入口（人が同時に自走させると決めている）なので直さない。断る条件は #382 と同じ running_other で、phase（blocked）で決め、行列から来たかは見ないので、行列の外で別々に承認した spec が外の原因で block したときも、ほかの spec が自走中なら断る。#384 のコメントの「境界を phase にするか、行列から来た印（queued_from）にするか」の決め直しは、この spec では変えず、マージの後に別の Issue に分けて #384 を閉じる。

## 要件
- R1: 同じセッションで外の原因で block した spec a の間に、ほかの spec b が building になったとき、`autopilot.py resume <a>` は a を building に戻さずに断り（終了コードが 0 でない）、a は blocked のままで、断る文は自走中の spec b を名指しする。
- R2: ほかの spec が building でないとき、外の原因の block からの `autopilot.py resume` は今までどおり building（block の前が wait なら wait）に戻す。

## 非目標
- `light.py approve`（壁打ち中の spec を軽量フローで始める承認）の行き先を変えること
- wait からの `autopilot.py resume`（人の発言が要る）の行き先を変えること
- done の後の `autopilot.py approve`（人の発言が要る）の行き先を変えること
- 断った spec を、ほかの spec が終わった後に自動で戻すこと（status と朝の報告に resume の案内が残る。main が戻し忘れると、行列の次の spec が先に着手し、断った spec が行列の後まで戻らないことがある）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1216（cmd_resume）
  - メモ: 外の原因の block から戻す枝の、断る条件の 1 行
- 変える: plugins/spec-autopilot/references/stages/return.md:16（全体）
  - メモ: resume が断ったときの案内。ほかの spec が自走中で断られたときは、承認し直さずに、その spec が done か block になってから `lineup.py next` より先に resume し直す（字数の上限 tests/context-budget.json の return.md を上げる）
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1503
  - メモ: main のサブコマンドの表
- 変える: plugins/spec-autopilot/tests/context-budget.json:41（全体）
  - メモ: return.md の字数の上限を、足した案内の字数だけ上げる
- 別の実装: plugins/spec-autopilot/scripts/waits.py:40
  - メモ: running_other（block の後の承認し直しを行列に入れる判定。同じ判定を使う）
- 同じ入力: なし
- 手本: plugins/spec-autopilot/scripts/autopilot.py:1090（#382 の running_other の呼び出し）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_outside_resume.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_stale_waiting.py plugins/spec-autopilot/tests/test_context_budget.py -q -n auto

## 変えない挙動
- 外の原因の block は、人の発言なしに building に戻る: plugins/spec-autopilot/tests/test_outside_resume.py::test_resume_returns_an_outside_block_to_building_without_a_human_utterance
- wait から外の原因で block した spec は wait に戻る: plugins/spec-autopilot/tests/test_outside_resume.py::test_outside_block_from_wait_returns_to_wait_and_the_next_resume_needs_a_human
- 壁打ち中の承認は、ほかの spec が自走中でも自走に入る: plugins/spec-autopilot/tests/test_lineup.py::test_approve_in_discovery_still_starts_the_spec_while_another_is_building
- block の後の承認し直しは、ほかの spec が自走中なら行列に入る: plugins/spec-autopilot/tests/test_lineup.py::test_approve_after_the_start_block_queues_the_spec_while_another_is_building

## 前提
- 目的に届く: 要件を全部満たすと、block の後に自走へ戻る 2 つの入口（承認し直しと外の原因の resume）が、どちらも同じセッションで 2 本を同時に自走させない。人の発言が要る入口と壁打ち中の承認は、#382 の境界のまま残る
- 運用: main が外の原因の block の後に resume を打ち、ほかの spec が自走中で断られたら、その spec が done か block になった後、`lineup.py next` より先に resume し直す（断る文と return.md の案内に書く）
  - 人の発言: 「#384 に進む」
  - path: plugins/spec-autopilot/references/stages/return.md:16（resume が断ったときの案内）
  - path: plugins/spec-autopilot/scripts/outside.py:54-55（resume の案内の文）
- 普通のやり方: なし（この plugin に固有の状態の遷移で、外に同じ種類のものが無い）
- 過去: PR 385（#382、マージの commit ae41ef04）が block の後の承認し直しを、ほかの spec が自走中なら行列に入れる形にし、その独立レビューが残りの入口を #384 にした。同じ Issue の PR・spec は無い（gh pr list と git grep で確かめた。PR 385 は #384 を残りとして挙げただけ）
- 前提: 外の原因の block の間に lineup.py next が次の spec に着手し、その後の resume で 2 本が building になる
  - コマンド: `一時のテスト（queued の a・b を承認、next で a building、a を block --outside、next で b building、resume a）` → a: building b: building
- 前提: 外の原因の block からの resume は、人の発言なしに outside.resume で phase を戻す
  - path: plugins/spec-autopilot/scripts/autopilot.py:1215-1220
  - path: plugins/spec-autopilot/scripts/outside.py:42-51
- 前提: running_other は、d が blocked のとき、同じセッションの記録にほかの building の spec があればその 1 本を返す
  - path: plugins/spec-autopilot/scripts/waits.py:40-57
- 前提: lineup.py next は、building の spec があれば着手しない。blocked の spec は戻さない
  - path: plugins/spec-autopilot/scripts/lineup.py:268-280
- 前提: autopilot.py は 1508 行で、行数の目安 1500 行を超えているので、行数を増やさない
  - コマンド: `wc -l plugins/spec-autopilot/scripts/autopilot.py` → 1508

## 作り方
cmd_resume の外の原因の block から戻す枝で、断る条件の行（`if msg := outside.resume_refusal(...): refuse(s, msg)`）に、block の前が wait でなく、running_other がほかの building の spec を返すときの断る文を `or` で足す。断る文は「<自走中の spec> が自走中なので戻さない。その spec が done か block になってから、lineup.py next より先に resume する」の形にする。return.md の resume が断ったときの案内に、この断りのときは承認し直さないことを足す。行数は増やさない。wait に戻る道（block の前が wait）は building にならないので断らない。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | cmd_resume の断る条件の行に running_other の結果を足し、refuse で止める | 全部 |
| R2 | running_other が None なら今までの道をそのまま通る | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の git repo で本物の CLI を回す（queued の a・b を承認、next で a building、a を block --outside、next で b building、resume a） | base で a・b とも building になり、tip で resume の終了コードが 0 でなく、a が blocked のまま、出力に b の名前がある |
| R2 | 手元で実物 | 同じ手順で b を着手させずに resume a を回す。既存の test_outside_resume.py を回す | a が building に戻り、test_outside_resume.py が通る |

- 目的の確かめ: R1

## 制約
- 予算: 45 分
- 大きさ: M
- playbook: bug-fix
- 想定する脅威: 事故だけ（main が外の原因の block を resume して、同じセッションで 2 本が同時に自走する）

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境:
- QA の書き込み先:
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
