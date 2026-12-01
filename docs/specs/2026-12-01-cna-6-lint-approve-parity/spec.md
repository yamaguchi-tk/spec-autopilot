# 人に示す前の lint --goal と approve --goal の検査を揃える

- ADR: docs/adr/2026-12-01-cna-6-lint-approve-parity.md

## 目的
目的の spec「人に承認と判断を求めるのを、要る場面だけにする」（docs/specs/2026-12-01-cut-needless-approvals）の子。親の目的は、中身を変えていない spec の承認し直し（観測で 5 件以上、同じ spec を 6 回）と、文脈の無い問いを減らすことで、利用者は分析の観点に「無駄な承認」を挙げ、「そのあたりも一括で修正して　フロー自体の設計に関わる話だと思う」と返した。目的の spec の承認で、lint が OK を出した後に approve だけが ERROR を出し、1 行の直しで人の返事を求め直した。利用者は「1文字変えて承認は無駄だよね」と言った

## 要件
- R1: `autopilot.py lint <dir> --goal` は、`autopilot.py approve <dir> --goal` が人の発言のほかの理由で断る検査を、同じ spec に全部 ERROR として出す。全部とは、`- 依る spec:` の行がある spec を --queue で承認するよう求める ERROR、先頭の `- ADR:` 行が無い・指すファイルが無い ERROR、大きさ S で試作の差分が無い ERROR、approve --goal が受けない phase（discovery のほか。門の後で goal.approve が断る分を含む）の ERROR である。こうして lint --goal が OK を出した spec は、人の発言の門のほかの理由で approve --goal に断られない。--goal の無い lint の振る舞いは変えない（S の試作の差分が無い spec は NOTE のまま）。

## 非目標
- 親 spec のほかの要件（R1・R2・R3・R4・R5・R6・R7・R8）。ほかの子が受け持つ
- 親 spec の非目標の全部（docs/specs/2026-12-01-cut-needless-approvals/spec.md の「## 非目標」）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1070-1100（cmd_approve）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:969-978（cmd_lint）
- 変える: plugins/spec-autopilot/scripts/consent.py:32-39（adr_error）
  - メモ: まとめた検査の関数はこのモジュールに置く。autopilot.py は 1,493 行で、利用者の目安の 1,500 行に近い
- 呼び出し元: なし
- 同じ入力: after、phase、ADR、大きさ
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_goal.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_goal_child.py plugins/spec-autopilot/tests/test_size.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_light.py -q -n auto

## 変えない挙動
- approve --goal は目的を記録し discovery のまま残す: plugins/spec-autopilot/tests/test_goal.py::test_approve_goal_records_the_goal_and_keeps_discovery_for_a_large_spec
- --goal の無い approve は L の spec を止める: plugins/spec-autopilot/tests/test_goal.py::test_approve_without_goal_still_stops_a_large_spec
- --goal の無い lint は S の試作の差分無しを NOTE にし、approve は ERROR にする: plugins/spec-autopilot/tests/test_autopilot.py::test_lint_only_notes_small_size_before_a_prototype_but_approve_refuses_it

## 前提
- 目的に届く: 親 spec（2026-12-01-cut-needless-approvals）の R9 を満たし、親の目的のうちlint と approve の検査のずれによる承認し直しを無くすところに届く。親のほかの要件はほかの子が受け持つ
- 運用: 利用者が /autopilot で目的の spec を 1 回承認し、子と着手は main と script が人に聞かずに進め、人は朝の報告で block と相談役の否を読む
  - 人の発言: 「無駄な承認」
  - path: plugins/spec-autopilot/commands/autopilot.md:64
- 普通のやり方: approve だけの検査を lint の結果に ERROR として足す形は、この repo の queue_lint が手本（plugins/spec-autopilot/scripts/autopilot.py:991-1006。lint の結果に依る spec の記録と S の ERROR を足して返す）。新しい道具を使わない
- 過去: PR 196 で cmd_lint に --goal を渡し、L の判定を approve --goal と揃えた（commit 9582fa3 の差分で確かめた）。このとき cmd_approve の中だけにある検査（依る spec・phase・ADR 行）と at_approve の S の ERROR は揃えておらず、今回のずれが残った
- 前提: approve は、--queue を付けず依る spec の行があり phase が discovery の spec を ERROR にするが、lint（--goal を含む）はこの検査をしない
  - path: plugins/spec-autopilot/scripts/autopilot.py:1075-1076
  - path: plugins/spec-autopilot/scripts/autopilot.py:969-971
- 前提: approve だけが at_approve を渡して、大きさ S で試作の差分が無い spec を ERROR にする。lint（--goal を含む）は NOTE にする
  - path: plugins/spec-autopilot/scripts/autopilot.py:496-499
  - path: plugins/spec-autopilot/commands/autopilot.md:65
- 前提: approve は、人の発言の門より前に、先頭の `- ADR:` 行が無い・指すファイルが無い spec を adr_error で止める。lint の ADR の検査は初回の合意だけで、--goal では呼ばない
  - path: plugins/spec-autopilot/scripts/autopilot.py:1087-1088
  - path: plugins/spec-autopilot/scripts/autopilot.py:596
- 前提: approve は、人の発言の門より前に、phase が discovery・blocked・done でない spec を止める
  - path: plugins/spec-autopilot/scripts/autopilot.py:1085-1086
- 前提: approve --goal は人の発言の門の後に、goal.approve が discovery でない spec を断る
  - path: plugins/spec-autopilot/scripts/goal.py:45-51

## 作り方
1. approve --goal が人の発言のほかの理由で断る検査（依る spec の行と --queue、phase〔--goal では discovery だけを受ける〕、ADR 行）を ERROR を返す 1 つの関数にまとめて consent.py に置き、lint --goal と approve の両方から呼ぶ（approve は門の前で呼ぶ）
2. lint --goal では、大きさの検査を approve と同じ at_approve の扱いにする（S の試作の差分無しを ERROR にする）。--goal の無い lint は今のまま NOTE にする

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | approve の門の前の検査を関数にまとめて lint --goal からも呼び、lint --goal の大きさの検査を at_approve の扱いにする | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時 repo で、「## 制約」に `- 依る spec: 2026-11-30-earlier` を持つ L の spec に `lint --goal` を回し、行を消してもう一度 `lint --goal` と、人の発言を記録して `approve --goal` を回す | 1 回目の lint が approve と同じ ERROR を出す。行を消した後は lint が OK で、approve --goal も人の発言の門のほかで断られない |
| R1 | 手元で実物 | 一時 repo で、先頭の `- ADR:` 行の無い L の spec に `lint --goal` と、人の発言を記録して `approve --goal` を回し、行を足して両方を回し直す | 行の無いとき lint --goal が approve --goal と同じ ADR 行の ERROR を出す。行を足した後は lint --goal が OK で、approve --goal も人の発言の門のほかで断られない |
| R1 | 手元で実物 | 一時 repo で、試作の差分の無い `- 大きさ: S` の spec に `lint --goal` と `lint`（--goal なし）を回す | lint --goal は approve と同じ「試作の差分が無い」の ERROR を出し、--goal なしの lint は NOTE だけで OK を出す |
| R1 | 手元で実物 | 一時 repo で、目的として承認して done にした spec に `lint --goal` を回す | lint --goal が approve --goal と同じく discovery でない phase の ERROR を出す |

- 目的の確かめ: R1

## 制約
- 予算: 45 分
- 大きさ: M
- playbook: bug-fix
- 親 spec: 2026-12-01-cut-needless-approvals
- 親の要件: R9

- マージ後の予算: 30 分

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
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
