# 壁打ち中の spec の最初の承認を、相談役 2 段の記録で通す

- ADR: docs/adr/2026-12-06-fable-approver-1.md

## 目的
人の発言:「Fableを承認役にして自律的に進められるようにしたい」「HITLの時間の待ちがもったいない」「広げて進める」。

親の spec（docs/specs/2026-12-06-fable-approver）の R1・R2 を受け持つ。今は最初の spec の承認が人の発言を求め、手元の transcript では spec の承認の問い 19 件で人が推奨をそのまま受け、待ちは約 21 時間だった。できあがったら、壁打ち中の spec（目的の spec を含む）は相談役 2 段（fable-advisor の `承認: 可` と advice-checker の `判定: 反証なし`）で承認され、人の返事を待たずに自走か子の分割に入る。人しか知らない事実や取り消しにくい操作を含む spec は、今までどおり人に示す。

## 要件
- R1: phase が discovery の spec に `autopilot.py approve <dir> --by "<要約>" --by-advisor`（`--goal` の有り無しどちらも。`--queue` の子の承認は今のまま）を打ち、承認の起点の後に、block の後の承認し直しと同じ条件の相談役 2 段の記録（fable-advisor の `承認: 可` と advice-checker の `判定: 反証なし`）があるとき、approve は人の発言なしで承認し、approved_by を相談役の印で始める。記録が無いか条件に合わないときは、ERROR にして phase を discovery のまま残す。
- R2: R1 の承認で、spec の `- QA の書き込み先:` が空でないとき、「## 前提」に `  - 未確認:` の行があるとき、`- playbook:` に iac を含むとき、または `- デプロイの起動:`・`- ロールバック:` がマージで自動・なし（マージした commit で QA）・revert の PR・空のどれでもないとき、approve は人の返事が要ると ERROR にして承認しない。人の発言による承認と、軽量フローの入口（light.py approve）の判定は今のまま変えない。
## 非目標
- block の後の承認し直しの条件（満たすかの列・範囲の節・巡の上限）を変えること（親の R3。子 2 が受け持つ）
- SessionStart の規則の文と段の文書を変えること（親の R4。子 3 が受け持つ）
- 朝の報告を変えること（親の R5。子 2 が受け持つ）
- fable-advisor の `承認:` の項と、hooks/user_prompt.py の docstring を変えること（親の R1 の残り。次の子 2026-12-06-fable-approver-2 が受け持つ。親の作り方の子 1 を 2 本に分けた）
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1057-1110（human_errors、cmd_approve）
  - メモ: autopilot.py は 1501 行で目安の 1500 行を超えているので、行を増やさない（判定は advisor_approval.py か light_rules.py に置く）
- 変える: plugins/spec-autopilot/scripts/goal.py:75-78（refuse_mix）
  - メモ: --goal と --by-advisor の組を受ける。--goal と --queue の組は今のまま断る
- 変える: plugins/spec-autopilot/scripts/light_rules.py:98-111（size_errors）
  - メモ: QA の書き込み先・未確認の 2 行の判定を関数に切り出して R1 の門と共用する。size_errors の判定と文は変えない
- 変える: plugins/spec-autopilot/scripts/light_rules.py:114-138（command_errors）
  - メモ: 許可の形の判定を R1 の門から使う。軽量フローの文は変えない
- 変える: plugins/spec-autopilot/tests/test_advisor_approval.py（全体）
  - メモ: 338 行の discovery の承認を断るテストを R1 の期待に直す
- 変える: plugins/spec-autopilot/tests/test_goal.py（全体）
  - メモ: 150-156 行の --goal と --by-advisor の組を断るテストを R1 の期待に直す
- 変える: plugins/spec-autopilot/tests/test_autopilot_r3_equivalence.py（全体）
  - メモ: human_errors の形を突き合わせる
- 呼び出し元: plugins/spec-autopilot/scripts/light.py:43
- 呼び出し元: plugins/spec-autopilot/scripts/light.py:68
- 呼び出し元: plugins/spec-autopilot/scripts/light.py:71
- 呼び出し元: plugins/spec-autopilot/scripts/light_rules.py:146
- 呼び出し元: plugins/spec-autopilot/scripts/light_rules.py:153
- 手本: plugins/spec-autopilot/scripts/light.py:42-70（M の軽量フローを相談役 2 段で通す門）
- 同じ入力: by_advisor、scope_sha256
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_advisor_unverified.py plugins/spec-autopilot/tests/test_advisors.py plugins/spec-autopilot/tests/test_consent.py plugins/spec-autopilot/tests/test_goal.py plugins/spec-autopilot/tests/test_goal_child.py plugins/spec-autopilot/tests/test_goal_command.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_autopilot_r3_equivalence.py plugins/spec-autopilot/tests/test_import_layers.py -q -n auto

## 変えない挙動
- 目的の spec の子の承認（`--queue --by-advisor`）: plugins/spec-autopilot/tests/test_goal_child.py
- 軽量フローの入口の条件: plugins/spec-autopilot/tests/test_light.py
- 人の発言による承認: plugins/spec-autopilot/tests/test_consent.py

## 前提
- 目的に届く: 最初の承認の待ちは、R2 で人に残す spec と、相談役 2 段が否・反証ありを返した spec のほかは無くなる。承認し直しの門と規則の文は子 2・子 3 が直すまで今のまま
- 運用: 人は依頼を出し、相談役 2 段が通さなかった承認と R2 の条件に当たる spec にだけ答える。相談役が承認した spec は approved_by の相談役の印で見分ける
  - 人の発言: 「当初の計画からの変更もFableの意見が合理的で問題なければ進めてよい」
- 普通のやり方: この repo の軽量フローの M の承認（相談役 2 段の記録を reply_errors で確かめる）に沿う。出典は plugins/spec-autopilot/scripts/light.py:42-70 と docs/adr/2026-11-29-light-advisor-m.md
- 過去: docs/adr/2026-11-29-light-advisor-m.md:12 と docs/adr/2026-11-29-approval-by-content.md:14 で、この案を利用者の規則のマージの例外に入らないとして退けた。利用者は 2026-12-06 に例外を広げ（「広げて進める」）、親の spec を承認した。Issue の番号の名指しは無い
- 前提: --by-advisor は block の後の承認し直しと目的の spec の子だけを受け、discovery の spec を人の返事が要ると断る
  - path: plugins/spec-autopilot/scripts/autopilot.py:1057-1060、plugins/spec-autopilot/scripts/autopilot.py:1089-1091
- 前提: --goal は --by-advisor と一緒に使えない
  - path: plugins/spec-autopilot/scripts/goal.py:75-78
- 前提: 相談役 2 段の記録の判定は advisor_approval.reply_errors にあり、軽量フローの M の入口も同じ関数を使う
  - path: plugins/spec-autopilot/scripts/advisor_approval.py:260-290、plugins/spec-autopilot/scripts/light.py:42-46
- 前提: fable-advisor は `承認:` の行を、承認し直しと軽量フローの M の承認の相談だけで書き、壁打ち中の spec の承認の相談では書かない。次の子が直すまで、R1 の門は実際の相談では通らない
  - path: plugins/spec-autopilot/agents/fable-advisor.md:85
- 前提: QA の書き込み先・未確認の前提で人に戻す判定と、デプロイの起動・ロールバックの許可の形の判定は light_rules にある
  - path: plugins/spec-autopilot/scripts/light_rules.py:98-111、plugins/spec-autopilot/scripts/light_rules.py:114-138

## 作り方
cmd_approve の --by-advisor の分岐で、phase が discovery で --queue でないとき、human_errors の「block の後だけ」の断りの代わりに、R2 の門（light_rules から切り出した 2 行の判定・command_errors の許可の形・iac）を当て、advisor_approval.reply_errors で相談役 2 段の記録（起動の順と、両方の起動の prompt の `spec のディレクトリ:` の行を含む）を確かめる。goal.refuse_mix は --goal と --by-advisor の組を通し、--goal と --queue の組は今のまま断る。R2 の門の関数は autopilot.py の外（advisor_approval.py か light_rules.py）に置き、autopilot.py の行を増やさない。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | cmd_approve の --by-advisor の分岐で discovery の spec に reply_errors を当て、refuse_mix が --goal と --by-advisor の組を通す | 全部 |
| R2 | light_rules の 2 行の判定を切り出し、command_errors の許可の形と iac の判定と合わせて R1 の門から呼ぶ | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の repo の discovery の spec に、相談役 2 段の記録を置いた transcript を用意して approve --by-advisor を打つテスト（--goal の有りと無し、記録の無いとき・反証ありのとき） | 記録があれば承認され approved_by が相談役の印で始まり、--goal なら目的として記録される。記録が無いか反証ありなら ERROR で phase が discovery のまま |
| R2 | 手元で実物 | QA の書き込み先・未確認・iac・許可の形の外のデプロイの起動の spec に R1 と同じ記録で approve --by-advisor を打つテスト。同じ spec に人の発言で approve | 4 つとも人の返事が要る ERROR で承認されず、人の発言の approve は通る。test_light.py は変えずに通る |

- 目的の確かめ: R1

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: feature
- 親 spec: 2026-12-06-fable-approver
- 親の要件: R1、R2
- 保護 path: 軽量フローの保護 path の判定（light_rules.hits）は R1 の承認に当てない。合意ありの run は照合役と評価役が見て、保護 path（`.github`・CLAUDE.md など）の直しは revert で戻せる。取り消しにくい IaC は R2 の iac で人に残す
- 想定する脅威: 事故（相談役 2 段が、人しか知らない事実や取り消しにくい操作を含む spec を人に見せずに承認する）。transcript や state.json の偽造は防がない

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
