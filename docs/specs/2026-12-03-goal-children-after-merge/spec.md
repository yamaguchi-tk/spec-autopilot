# 目的の spec の子を、前の子のマージの後に書く

- ADR: docs/adr/2026-12-03-goal-children-after-merge.md

## 目的
人の発言:「rxmailではタスクの積み直しで無駄トークン無駄時間がでているという分析があった」「autopilotの性質を考えるとどうするのが最善？」「前提条件を外したら　もっと最善な方法があるか」「その順で進めて」。

目的の spec の子は、今は全部を先に書いて承認し、前の子の上に載せ替えて着手する。依る spec の行がある子は、承認の時点で大きさを数えず、着手のときに初めて数えるので、そこで大きさ L や影響範囲のずれで止まり、相談役 2 段で承認し直す（別の repo の IaC の取り込みで、子 12 本中 6 本）。止めても子は L のまま進み、結果は変わらなかった。できあがったら、範囲がマージ以上の目的の spec では、子の spec を前の子のマージの後の main の上で書くので、着手の時点の止まりと載せ替えが起きなくなる。

## 要件
- R1: 範囲がマージ以上の目的の spec を回す main が次の子を作るとき、main は前の子がマージされた後に、そのマージを含む main の上で子の spec を書き、子に `- 依る spec:` の行を書かずに、相談役 2 段で承認して着手する。
- R2: 範囲が「PR まで」の目的の spec を回す main が次の子を作るとき、main は今のとおり、前の子のブランチの上で依る spec の行を持つ子を書く。
- R3: 全量のテストを回すとき、テストは手順を直した後も通る。

## 非目標
- 着手の時点の lint の判定を変えること（依る spec の行のある子は、今のとおり着手で数える）
- 子を spec にせず、目的の spec のタスクと PR の塊で回すこと
- まとめて承認（目的の spec でない、依る spec を並べた承認）の手順を変えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/references/stages/prepare-a.md（全体）
  - メモ: A の 3 の目的の spec の項（44 行目）の (1)〜(4) だけを変える
- 変える: plugins/spec-autopilot/tests/context-budget.json（全体）
  - メモ: prepare-a.md の上限だけを、直した後の字数に上げる
- 呼び出し元: なし
- 同じ入力: なし
- 手本: なし（手順書の項を書き直すだけで、写す既存の実装は無い）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_context_budget.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py plugins/spec-autopilot/tests/test_handbook_router.py plugins/spec-autopilot/tests/test_goal_command.py plugins/spec-autopilot/tests/test_goal_child.py -q

## 変えない挙動
- 子の承認の相談役の記録の順: plugins/spec-autopilot/tests/test_goal_child.py::test_second_child_needs_its_own_consultation_after_the_first_child_was_approved
- 目的の spec の項の印の行が 1 つで、手順の呼び出し（approve --goal・init・approve --queue --by-advisor・lineup.py next・goal の順）が本物の argparse で読める: plugins/spec-autopilot/tests/test_goal_command.py
- 段のファイルの参照と行: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py

## 前提
- 目的に届く: 範囲がマージ以上の目的の spec では、着手の時点の大きさ L・影響範囲のずれ・載せ替えが起きなくなる。範囲が「PR まで」の目的の spec は今のまま残る
- 運用: 目的の spec を回す main が、子が done になってマージされるたびに、次の子を書いて相談役 2 段で承認する。子が尽きるまで Stop hook が求める
  - 人の発言: 「その順で進めて」
  - path: plugins/spec-autopilot/hooks/stop.py:480（目的の spec に残りがあれば子を作るよう求める）
- 普通のやり方: 依存のある変更を順にマージするときは、前の変更がマージされた後の main から次のブランチを切る（stacked PR を使わない進め方）
  - メモ: 出典は git の普通の進め方で、外の文書は引いていない
- 過去: 子を全部先に書いた IaC の取り込みでは、着手の時点で 6 本が止まり、承認し直しの 1 本は 17 分かかった（会話の記録の実測。repo の外）。PR 258 は、大きさの数え直しを「今の main では起きない（着手で初めて数えるため）」として直していない
- 前提: 依る spec の行がある子は、承認の時点で大きさを数えず、着手のときに初めて数える
  - path: plugins/spec-autopilot/scripts/autopilot.py:591-592
  - path: plugins/spec-autopilot/scripts/autopilot.py:557-560
- 前提: 目的の spec の子は、同じ置き場（docs/specs）の兄弟から親の名前で探す
  - path: plugins/spec-autopilot/scripts/goal.py:130-143
- 前提: R1 と R2 の分かれ目は、親の spec の「## 自走の範囲」の `- 範囲:` の値（マージ・デプロイ・QA まで・マージまで・PR まで）
  - path: plugins/spec-autopilot/templates/spec.md:62
- 前提: 子の done は、goal が作業ツリーの state.json の phase で読み、子の done の後、範囲の終点（マージ以上ならマージ）まで済んでから `lineup.py next` に進む
  - path: plugins/spec-autopilot/scripts/goal.py:182
  - path: plugins/spec-autopilot/references/stages/c-after-done.md:23
- 前提: 子の無い親の要件が残り、着手できる子が無いとき、Stop hook は子を作るよう求める文を出す。新しい手順の「次の子を書く」はこの求めと合うので、hook は変えない
  - path: plugins/spec-autopilot/hooks/stop.py:480-489
  - path: plugins/spec-autopilot/scripts/goal.py:206-221
- 前提: 目的の spec の手順は、子を全部先に書いて承認してから 1 本ずつ回す
  - path: plugins/spec-autopilot/references/stages/prepare-a.md:44

## 作り方
目的の spec の項の (1)〜(4) を、範囲で分けて書き直す。範囲がマージ以上なら、最初の子だけを先に書いて承認して着手し、子が done になってマージされるたびに、main を取り込んだ先端から次の子のブランチを切って、依る spec の行を書かずに spec を書き、照合役と相談役 2 段で承認して着手する。範囲が「PR まで」なら今の手順のままにする。項の印の行（`**目的の spec（人が 1 回承認し、夜の間に子へ分ける）**`）は 1 行のまま保ち、行の中の `CLI`・`lineup.py` の呼び出しの順（approve --goal・init・approve --queue --by-advisor・lineup.py next・goal）を変えない。字数の上限の JSON の prepare-a.md の値を、直した後の字数に上げる。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 目的の spec の項に、範囲がマージ以上なら子を前の子のマージの後に main の上で書き、依る spec の行を書かずに承認する手順を書く | 全部 |
| R2 | 範囲が「PR まで」なら今の (1)〜(4) のまま回すと書く | 全部 |
| R3 | 字数の上限の JSON の prepare-a.md の値を、直した後の字数に上げる | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 目的の spec の項を読み、手順の順と依る spec の扱いを突き合わせる。依る spec の行の無い子の spec を一時の repo で lint にかけ、承認の時点で大きさが数えられることを確かめる | 手順が書いてあり、lint が承認の時点で数えた大きさを出す |
| R2 | 手元で実物 | 目的の spec の項を読む | 「PR まで」は今の手順のまま |
| R3 | 手元で実物 | 回帰テストを回す | 通る |

- 目的の確かめ: R1

## 制約
- 予算: 45 分
- 大きさ: M
- playbook: なし（手順書の順番を直すだけで、機能・不具合・IaC・外部サービス・リファクタのどれでもない）
- 仕組みは足さない: 次の子を作る求めは今の Stop hook（stop.py:480）が出すので、hook・lint は足さない
- 字数: prepare-a.md は今の項を置き換えて書き、増える字数を 300 字以内にする。上限を上げる理由は PR 本文に書く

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
