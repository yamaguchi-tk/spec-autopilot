# 目的の spec で前の子が止まっても、残りの要件を自走で進める

- ADR: docs/adr/2026-12-04-goal-block-continue.md

## 目的
人の発言:「1 文で直して」「B で spec を作って」。別のセッション経由で「#290 を直して」「#292 も直して」。

目的の spec（人が 1 回承認し、main が子の spec に分けて回すもの）で、範囲がマージ以上なら、次の子は前の子のマージの後に main の上で書く（PR #289）。前の子が block してマージされないとき、手順書は次の子をどうするかを書いていない。一方、Stop hook は子の無い要件で子を作るよう求める（Issue #290）。手順書に「block なら既定のブランチから次の子を書く」と足すだけでは足りなかった。子は同じ worktree でブランチを切り替えて回すので、既定のブランチへ切り替えると、block した子（最初の子なら親も）の spec.md が作業ツリーから消える。spec.md は子のブランチでだけ追われているからである。goal.py は子と親のつながりを spec.md からしか読まない。そのため、block した子の要件が「子の無い要件」に見え、代わりの子が自走で作られうる。また、親の spec.md が無いと、子の承認と goal が読めずに止まる。

できあがったら、前の子が block・相談役の否・マージを積んだ done で止まっても、main はブランチを切り替えて、止まった子に依らない残りの要件を自走で進められる。止まった子の要件は止まった子の受け持ちのまま残り、朝の報告に出る。本番を戻していない block と確認待ち（wait）の間は、Stop hook が子を作るよう求めない（Issue #292）。

## 要件
- R1: 目的として承認した親の spec.md が作業ツリーに無いとき、子の承認・Stop hook・`CLI goal` は、承認のときの親の要件を読んで、今のとおり判定する。
- R2: 相談役 2 段で承認した子の spec.md が作業ツリーに無いとき、Stop hook・`CLI goal`・後の子の承認は、その子を承認のときの親と受け持つ親の要件で数える（止まった子の要件を「子の無い要件」にしない）。
- R3: 目的の spec の子のどれかが本番を戻さずに block したとき、Stop hook はその親について子を作るよう求めない。
- R4: このセッションの記録に確認待ち（wait）の spec があるとき、Stop hook は目的の spec の子を作るよう求めない。
- R5: 範囲がマージ以上の目的の spec で、前の子が block したか、相談役が否を返したか、マージを積んで done になったとき、手順書の目的の spec の項は、main に `references/stages/return.md` の resume と承認し直しを先に試させる。通らなければ、既定のブランチを fetch した先端から、止まった子の要件に依らない残りの要件で次の子を書かせる。全部が依るとき、または止まった子が本番を戻さずに block したときは、書かずに朝の報告に残りの要件を書かせる。
- R6: c-after-done.md の、子の done の後の「範囲の終点」の括弧は、範囲が「マージ・デプロイ・QA まで」の終点（デプロイの後の QA）を含める。
- R7: 全量のテストを回すとき、テストは直した後も通る。

## 非目標
- 止まった子の要件を、別の子が受け持ち直すこと（受け持ち直しと子の取り下げは Issue #247）
- 次の子が止まった子の要件に依るかを、script で判定すること（main が判定し、子の承認の相談役 2 段が確かめる）
- 範囲が「PR まで」の目的の spec と、まとめて承認の流れを変えること
- 前からある goal の記録（要件の番号や親のつながりの無いもの）を書き直すこと（無ければ今のとおり spec.md から読む）
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/goal.py:32-36（record）
- 変える: plugins/spec-autopilot/scripts/goal.py:116-127（parent_facts）
- 変える: plugins/spec-autopilot/scripts/goal.py:130-143（last_sibling_queued_at）
- 変える: plugins/spec-autopilot/scripts/goal.py:179-220（cover、remaining）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1096-1126（cmd_approve）
- 変える: plugins/spec-autopilot/hooks/stop.py:461-496（goal_demand）
- 変える: plugins/spec-autopilot/references/stages/prepare-a.md（全体）
  - メモ: A の 3 の目的の spec の項（44 行目）の (4) だけを変える
- 変える: plugins/spec-autopilot/references/stages/c-after-done.md（全体）
  - メモ: 23 行目の括弧だけを変える
- 変える: plugins/spec-autopilot/tests/context-budget.json（全体）
  - メモ: prepare-a.md・c-after-done.md の上限だけを、直した後の字数に上げる
- 新規: plugins/spec-autopilot/tests/test_goal_block.py
- 呼び出し元: plugins/spec-autopilot/tests/test_handoff_memo.py:71
  - メモ: goal.child_errors を直に呼ぶ
- 呼び出し元: plugins/spec-autopilot/tests/test_question_shape.py:190
  - メモ: goal_demand の文を読む
- 呼び出し元: plugins/spec-autopilot/tests/test_watch.py:121
  - メモ: goal の求めだけのセッション
- 呼び出し元: plugins/spec-autopilot/tests/test_consent.py:368
  - メモ: `CLI goal` を回す
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1114
  - メモ: goal.child_errors を呼ぶ
- 呼び出し元: plugins/spec-autopilot/hooks/stop.py:427
  - メモ: goal_demand を呼ぶ
- 呼び出し元: plugins/spec-autopilot/hooks/stop.py:480
  - メモ: goal.remaining を呼ぶ
- 呼び出し元: plugins/spec-autopilot/scripts/goal.py:244
  - メモ: cmd が cover を呼ぶ
- 別の実装: plugins/spec-autopilot/scripts/autopilot.py:533
  - メモ: goal.parent_lines で子かを見る
- 同じ入力: goal、phase、blocked
- 手本: plugins/spec-autopilot/tests/test_goal_stop.py:116-119（blocked の子が要件を受け持てば求めない）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_goal.py plugins/spec-autopilot/tests/test_goal_child.py plugins/spec-autopilot/tests/test_goal_command.py plugins/spec-autopilot/tests/test_goal_done.py plugins/spec-autopilot/tests/test_goal_stop.py plugins/spec-autopilot/tests/test_goal_block.py plugins/spec-autopilot/tests/test_handoff_memo.py plugins/spec-autopilot/tests/test_question_shape.py plugins/spec-autopilot/tests/test_watch.py plugins/spec-autopilot/tests/test_consent.py plugins/spec-autopilot/tests/test_context_budget.py plugins/spec-autopilot/tests/test_handbook_router.py -q

## 変えない挙動
- blocked・done の子が要件を受け持てば Stop hook は求めない: plugins/spec-autopilot/tests/test_goal_stop.py::test_stop_does_not_demand_when_every_requirement_has_a_done_or_blocked_child
- 相談役が否を返した子は求めない: plugins/spec-autopilot/tests/test_goal_stop.py::test_stop_does_not_demand_a_child_that_the_advisor_refused
- 子の承認の相談役の記録の順: plugins/spec-autopilot/tests/test_goal_child.py::test_second_child_needs_its_own_consultation_after_the_first_child_was_approved
- 目的の spec の項の印の行が 1 つで、手順の呼び出しが本物の argparse で読める: plugins/spec-autopilot/tests/test_goal_command.py

## 前提
- 目的に届く: 前の子が止まっても、止まった子に依らない残りの要件は自走で進む。止まった子に依る要件は朝の報告に残り、人が決める。依るかの判定は main と相談役に頼る
- 運用: 目的の spec を回す main が、前の子が止まったら、手順書の (4) のとおり resume・承認し直しを試し、通らなければ既定のブランチから次の子を書く。Stop hook が残りを求める
  - 人の発言: 「B で spec を作って」
  - path: plugins/spec-autopilot/hooks/stop.py:480-489（目的の spec に残りがあれば子を作るよう求める）
- 普通のやり方: 作業ツリーを切り替えても消えてはいけない実行の記録は、git が追わない場所に置く（この repo でも state.json・awaits.jsonl・handoff.md を追わない）
- 過去: PR #289 で、範囲がマージ以上の子を前の子のマージの後に書くようにした。block の場合を手順書の 1 文で直す案は、独立レビューで、spec.md が消えて代わりの子が自走で作られる経路（blocking）と、最初の子の block で親の要件が読めなくなる経路が見つかり、取り下げた（Issue #290・#292。gh pr list と git grep で、同じ Issue を直す PR・spec が無いことを確かめた）
- 前提: 受け持ちの表は、spec.md の無い子のディレクトリを飛ばす
  - path: plugins/spec-autopilot/scripts/goal.py:187
- 前提: 親の要件は親の spec.md から読み、読めなければ子の承認が ERROR になる
  - path: plugins/spec-autopilot/scripts/goal.py:124-127
  - path: plugins/spec-autopilot/scripts/goal.py:170-171
- 前提: state.json は git が追わないので、ブランチを切り替えても作業ツリーに残る
  - path: docs/specs/.gitignore:1
- 前提: block の記録は、本番が良くないまま block したときだけ no_rollback を持つ
  - path: plugins/spec-autopilot/scripts/autopilot.py:1187-1192
- 前提: Stop hook は、building・着手できる spec・review の待ちがあるときだけ、子を作る求めを出さない。wait は放す phase に入る
  - path: plugins/spec-autopilot/hooks/stop.py:474
  - path: plugins/spec-autopilot/hooks/stop.py:53
- 前提: 子の承認は cmd_approve の child の道で goal.child_errors を通してから enqueue する
  - path: plugins/spec-autopilot/scripts/autopilot.py:1107
  - path: plugins/spec-autopilot/scripts/autopilot.py:1114
  - path: plugins/spec-autopilot/scripts/autopilot.py:1045-1053

## 作り方
子と親のつながりを、git が追わない state.json にも記録し、goal.py が spec.md の代わりにそこから読む。親の `approve --goal` では、goal の記録に親の要件の番号の並び（reqs）を足す。子の `approve --queue --by-advisor` では、child_errors が通った後、子の state.json に `parent`（親の名前と受け持つ親の要件）を足す。parent_facts は、親の spec.md が読めれば今のとおり spec.md を読み、無いときだけ goal の reqs を使う。cover と last_sibling_queued_at は、子の spec.md が読めれば今のとおり spec.md を読み、無いときだけ子の state.json の parent を使う（承認し直しで spec.md の `- 親の要件:` が変わっても、spec.md のある間はそれに従う。前からある記録で値が無ければ、今のとおり数えない）。

remaining は、親の子のどれかが blocked で、block の記録に no_rollback を持つなら ([], []) を返す。goal_demand は、このセッションの記録に phase が wait の spec があれば None を返す（review の待ちの扱いを、`CLI wait` の確認待ちを含む wait 全体に広げる）。

spec.md が作業ツリーに無い spec のディレクトリ（state.json だけが残る）には、autopilot.py と overnight.py の main が、spec.md 無しで動くと確かめたサブコマンド（autopilot.py の status・goal）のほかを既定で 1 行の ERROR で断り、state.json を変えない（作り直し: docs/adr/2026-12-04-goal-block-continue-detached.md）。判定は `os.path.isfile` で行い、権限の無いディレクトリでも例外を投げない。status は spec.md が無いとき state.json の block の記録だけで続け方を出す。

手順書の目的の spec の項の (4) に、範囲がマージ以上で前の子が止まったとき（block・相談役の否・マージを積んだ done）の順を書く。return.md の resume と承認し直しを先に試す（足す文では resume・承認し直しを `CLI ...` の code span にせず地の文で書く。test_goal_command.py が印の行の code span の呼び出しを番号で読むため）。通らなければ、既定のブランチを fetch した先端から、止まった子の要件に依らない要件で次の子を書く。全部が依るなら書かずに朝の報告に残す。c-after-done.md の括弧を直す。字数の上限は直した後の字数に上げる。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | goal.record が親の要件の番号を goal の記録の reqs に足し、parent_facts が reqs を先に使う | 全部 |
| R2 | cmd_approve の子の道で子の state.json に parent を足し、cover と last_sibling_queued_at が parent を先に使う | 全部 |
| R3 | remaining が、no_rollback を持つ blocked の子のいる親について ([], []) を返す | 全部 |
| R4 | goal_demand が、記録に wait の spec があれば None を返す | 全部 |
| R5 | prepare-a.md の目的の spec の項の (4) に、止まったときの順と切る元と依る要件の扱いを書く | 全部 |
| R6 | c-after-done.md の範囲の終点の括弧に、デプロイの後の QA を足す | 全部 |
| R7 | 字数の上限を直した後の字数に上げ、全量のテストを回す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の git repo で親を目的として承認し、親の spec.md を commit したブランチから spec.md の無いブランチへ切り替え、子の承認の検査・`CLI goal`・Stop hook を回す | 親の要件が読めない ERROR が出ず、goal が親の要件ごとの行を出す |
| R2 | 手元で実物 | 一時の git repo で子を相談役 2 段の記録つきで承認して block し、子の spec.md の無いブランチへ切り替えて Stop hook と `CLI goal` を回す | block した子の要件が子の無い要件に出ず、goal の表に block した子が出る |
| R3 | 手元で実物 | no_rollback を持つ blocked の子と子の無い要件を作り、Stop hook を回す | 子を作る求めが出ない。no_rollback の無い blocked では今のとおり子の無い要件を求める |
| R4 | 手元で実物 | 記録に `CLI wait` で確認待ちにした spec（kind の無い wait）と子の無い要件を作り、Stop hook を回す | 子を作る求めが出ない |
| R5 | 手元で実物 | 目的の spec の項の (4) を読み、return.md の手順と Stop hook の求めと突き合わせる | 止まったときの順・切る元・依る要件の扱いが書いてあり、test_goal_command.py が通る |
| R6 | 手元で実物 | c-after-done.md の 23 行目を読む | 範囲の終点にデプロイの後の QA が入る |
| R7 | 手元で実物 | 全量のテストを回す | 通る |

- 目的の確かめ: R2

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: bug-fix

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時の git repo
- QA の書き込み先: なし
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
