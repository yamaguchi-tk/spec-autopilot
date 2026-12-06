# Fable の相談役 2 段を承認役にして、人の返事の待ちを減らす

- ADR: docs/adr/2026-12-06-fable-approver.md

## 目的
人の発言:「Fableを承認役にして自律的に進められるようにしたい」「当初の計画からの変更もFableの意見が合理的で問題なければ進めてよい」「HITLの時間の待ちがもったいない」「広げて進める」。

利用者の手元の transcript（21 日分）で、AI が人に問い、人が返事をした 187 件を数えた。人が推奨をそのまま受けた返事が 80 件で、待ちは合計約 108 時間（1 件 8 時間で頭打ち）だった。そのうち spec の承認が 19 件・約 21 時間、計画の変更（承認し直し・要件の直し）が 27 件・約 53 時間だった。人しか知らない事実を足した返事は 29 件・約 12 時間だった。今は、最初の spec の承認と、要件を緩める承認し直しと、目的を変える決定（SessionStart の規則の (c)）を、仕組みか規則が人に問わせる。

できあがったら、spec の承認と計画の変更は、相談役 2 段（fable-advisor の可と advice-checker の反証なし）で決まり、人の返事を待たない。人に問うのは、人しか知らない事実と、1 操作ごとの許可と、相談役 2 段の門が人の返事を求めたときだけになる。人は、相談役が承認したことを朝の報告と PR 本文で後から読み、覆せる。

## 要件
- R1: phase が discovery の spec（目的の spec の `--goal` を含む）に `autopilot.py approve <dir> --by "<要約>" --by-advisor` を打ち、承認の起点の後に、今の承認し直しと同じ条件の相談役 2 段の記録（fable-advisor の `承認: 可` と advice-checker の `判定: 反証なし`）があるとき、approve は人の発言なしで承認し、approved_by を相談役の印で始める。記録が無いか条件に合わないときは、今までどおり ERROR にして承認しない。
- R2: R1 の承認で、spec の `- QA の書き込み先:` が空でないとき、「## 前提」に `  - 未確認:` の行があるとき、`- playbook:` に iac を含むとき、または `- デプロイの起動:`・`- ロールバック:` が軽量フローの許可する形（マージで自動・なし・revert の PR）の外のとき、approve は人の返事が要ると ERROR にして承認しない（人の発言による承認は今までどおり受ける）。
- R3: block の後の `approve --by-advisor` で、「## 要件と作り方」の満たすかが最後の承認のときの `全部` から `一部` に動いた spec も、相談役 2 段の記録で承認する。自走の範囲の節が最後の承認のときと違うとき、high のあった巡が上限に届いたとき、軽量フローの大きさの条件に当たるときは、今までどおり人の返事を求める。
- R4: SessionStart の相談役の規則の文と、/autopilot の段の文書（合意・壁打ち・人に戻るとき）は、spec の承認と目的を変える決定を相談役 2 段で決めると書き、人に問うのを、人しか知らない事実・1 操作ごとの許可・相談役 2 段の門が人の返事を求めたとき（R2・R3 で人に残す条件、相談役の否、検証役の反証あり）に限る。(c) の例外の手続き（spec.md の本文を変えない、守りの側に強めるだけの直し）は今のまま残す。
- R5: `autopilot.py done` が出す朝の報告は、その spec の承認を、前の承認から最後の承認の順に 1 行ずつ、承認者（人・相談役・軽量フロー）と承認の要約で並べる。/autopilot の C の 5 は、PR 本文にその行を写すと書く。

## 非目標
- 自走の範囲の節を変える承認し直し・high の巡の上限の後の承認し直し・IaC の戻しを相談役に任せること
- Stop hook が求める問いの形（`問いの種類:` などの 3 行）を変えること
- 相談役・検証役の agent の本文と model を変えること（fable-advisor の 3 本の `承認:` の行を書く相談の種類に、discovery の spec の承認の相談を足すことを除く）
- done の後の承認し直しを相談役に任せること（直しを頼んだ人が会話にいる）
- (c) の例外の手続きを外すこと
- 軽量フローの入口（light.py approve）の条件を変えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1057-1110（human_errors、reply_needed、cmd_approve）
  - メモ: R1・R2・R3。autopilot.py は 1501 行で目安の 1500 行を超えているので、行を増やさない（増えるなら同じ変更で関数を別のモジュールへ出す）
- 変える: plugins/spec-autopilot/scripts/goal.py:75-78（refuse_mix）
  - メモ: R1。--goal と --by-advisor の組を受ける
- 変える: plugins/spec-autopilot/scripts/advisor_approval.py:41-71（fulfil_of、record_approval、fulfil_errors）
  - メモ: R3
- 変える: plugins/spec-autopilot/scripts/light_rules.py:98-111（size_errors）
  - メモ: R2。人に戻す 2 行（QA の書き込み先・未確認）の判定を関数に切り出して R1 の門と共用する。size_errors の判定は変えない（軽量フローの入口を変えない）
- 変える: plugins/spec-autopilot/scripts/light_rules.py:114（command_errors）
  - メモ: R2。許可リストを R1 の門からも呼ぶ
- 変える: plugins/spec-autopilot/scripts/light.py（全体）
  - メモ: 9 行の docstring の fulfil の説明（R3）
- 変える: plugins/spec-autopilot/hooks/user_prompt.py（全体）
  - メモ: 16-18 行の docstring の「--by-advisor は block の後だけ」（R1）
- 変える: plugins/spec-autopilot/agents/fable-advisor.md（全体）
  - メモ: R1。85 行の `承認:` を書く相談に discovery の spec の承認を足す。段の写し 2 本も同じ文にする
- 変える: plugins/spec-autopilot/agents/fable-advisor-high.md（全体）
- 変える: plugins/spec-autopilot/agents/fable-advisor-opus.md（全体）
- 変える: plugins/spec-autopilot/scripts/morning.py:54-62（_head_lines）
  - メモ: R5
- 変える: plugins/spec-autopilot/hooks/session_start.py:28-56（ADVISE）
  - メモ: R4
- 変える: plugins/spec-autopilot/references/stages/b-agree.md（全体）
- 変える: plugins/spec-autopilot/references/stages/prepare-a.md（全体）
- 変える: plugins/spec-autopilot/references/stages/return.md（全体）
- 変える: plugins/spec-autopilot/references/stages/c-build.md（全体）
  - メモ: R5 の PR 本文
- 変える: plugins/spec-autopilot/references/advisor-rule.md（全体）
- 変える: plugins/spec-autopilot/references/stages/c-after-done.md（全体）
- 変える: plugins/spec-autopilot/references/dead-end.md（全体）
- 変える: plugins/spec-autopilot/commands/spec.md（全体）
  - メモ: R4。壁打ちの道の承認の問い（37・63 行あたり）
- 変える: plugins/spec-autopilot/tests/test_advisor_approval.py（全体）
  - メモ: discovery の承認を断るテスト（338 行）と fulfil のテスト（530-598 行）
- 変える: plugins/spec-autopilot/tests/test_light.py（全体）
  - メモ: set_fulfil を使うテスト
- 変える: plugins/spec-autopilot/tests/test_autopilot_r3_equivalence.py（全体）
  - メモ: human_errors を突き合わせる
- 変える: plugins/spec-autopilot/README.md（全体）
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1184
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1259
- 呼び出し元: plugins/spec-autopilot/scripts/light.py:43
- 呼び出し元: plugins/spec-autopilot/scripts/light.py:68
- 呼び出し元: plugins/spec-autopilot/scripts/building.py:59
  - メモ: history に approved_by を残す
- 手本: plugins/spec-autopilot/scripts/state.py:13-18（approver_line）
- 同じ入力: approved_by、scope_sha256、by_advisor
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_advisor_unverified.py plugins/spec-autopilot/tests/test_advisors.py plugins/spec-autopilot/tests/test_consent.py plugins/spec-autopilot/tests/test_consent_adr.py plugins/spec-autopilot/tests/test_goal.py plugins/spec-autopilot/tests/test_goal_child.py plugins/spec-autopilot/tests/test_goal_command.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_autopilot_r3_equivalence.py plugins/spec-autopilot/tests/test_context_budget.py plugins/spec-autopilot/tests/test_ladder.py plugins/spec-autopilot/tests/test_goal_stop.py -q -n auto
  - メモ: 子ごとに、変えるファイルを読むテストに絞る。全量は締めに 1 回と PR の CI で回す

## 変えない挙動
- 目的の spec の子の承認（`--queue --by-advisor`）: plugins/spec-autopilot/tests/test_goal_child.py
- 軽量フローの入口の条件: plugins/spec-autopilot/tests/test_light.py
- 人の発言による承認: plugins/spec-autopilot/tests/test_consent.py
- テストの全量: plugins/spec-autopilot/tests/

## 前提
- 目的に届く: spec の承認と計画の変更の待ちは減る。相談役 2 段が否か反証ありを返した承認、R2・R3 で人に残す条件（QA の書き込み先・未確認の前提・iac・許可リストの外のコマンド・範囲の節の変更・巡の上限）、done の後の承認し直しは、今までどおり人を待つ。人しか知らない事実の問い・1 操作ごとの許可・SSO のログインなど人が手で行う操作の待ちは減らない。壁打ち（要件と完了条件が決まっていない依頼）は、今までどおり人と話す
- 運用: 人は依頼を出し、相談役 2 段が通さなかった承認と、人しか知らない事実と、1 操作ごとの許可にだけ答える。相談役が承認したことは、朝の報告と PR 本文の承認の行で後から読み、覆すときはマージ前なら PR にコメントして直させ、マージ後なら revert か直しの依頼を出す
  - 人の発言: 「当初の計画からの変更もFableの意見が合理的で問題なければ進めてよい」
- 普通のやり方: この repo の相談役 2 段の承認（軽量フローの M の入口と block の後の承認し直し）に沿う。出典は plugins/spec-autopilot/scripts/light.py:42-70、docs/adr/2026-11-29-light-advisor-m.md、docs/adr/2026-11-26-advisor-reapproval.md
- 過去: docs/adr/2026-11-29-light-advisor-m.md:12 と docs/adr/2026-11-29-approval-by-content.md:14 で、合意ありの初回の承認を相談役で通す案を「利用者の規則のマージの例外に入らない」として退けた。利用者は 2026-12-06 に、相談役 2 段が承認した spec をマージの例外に足すと決め（「広げて進める」）、退けた理由は無くなった。docs/adr/2026-12-02-autopilot-round-cap.md:17 で、巡の上限の後の承認し直しを相談役で通さないと決めてあり、この spec は変えない。docs/adr/2026-12-04-iac-human-rollback.md:8 で IaC の戻しを人に回すと決めてあり、この spec は変えない。Issue の番号の名指しは無い
- 前提: 初回の承認は人の発言を求め、--by-advisor は block の後の承認し直しと目的の spec の子だけを受ける
  - path: plugins/spec-autopilot/scripts/autopilot.py:1057-1060、plugins/spec-autopilot/scripts/autopilot.py:1089-1095
- 前提: --goal は --by-advisor と一緒に使えない
  - path: plugins/spec-autopilot/scripts/goal.py:75-78
- 前提: 満たすかが `全部` から `一部` に動いた承認し直しは人の返事を求める
  - path: plugins/spec-autopilot/scripts/advisor_approval.py:64-71
- 前提: QA の書き込み先と未確認の前提で人に戻す判定は、軽量フローの M の入口と承認し直しにある
  - path: plugins/spec-autopilot/scripts/light_rules.py:98-111、plugins/spec-autopilot/scripts/light_rules.py:141-146
- 前提: SessionStart の規則は (c) を人に問わせ、(c) の例外を c-exception.md に置く
  - path: plugins/spec-autopilot/hooks/session_start.py:28-36
- 前提: fable-advisor は `承認:` の行を、承認し直しと軽量フローの M の承認の相談だけで書き、discovery の spec の承認の相談では書かない
  - path: plugins/spec-autopilot/agents/fable-advisor.md:85
- 前提: 軽量フローは、人の見ないデプロイの起動・ロールバックを許可リストで止める
  - path: plugins/spec-autopilot/scripts/light_rules.py:114-138
- 前提: 朝の報告は最後の承認の承認者だけを出す
  - path: plugins/spec-autopilot/scripts/morning.py:59、plugins/spec-autopilot/scripts/state.py:13-18
- 前提: 承認し直しのとき、前の承認の approved_by は history に残る
  - path: plugins/spec-autopilot/scripts/building.py:59

## 作り方
この spec の ADR のとおり、目的の spec にし、承認の後に子へ分けて 1 本ずつ回す。

- 子 1（M）: R1・R2。cmd_approve が discovery の spec でも --by-advisor を受け、advisor_approval.reply_errors で相談役 2 段の記録を確かめる。人に戻す条件は、light_rules の QA の書き込み先・未確認の 2 行を関数に切り出して共用し（size_errors の判定は変えない）、command_errors の許可リストと iac を R1 の門だけに足す。goal.refuse_mix は --goal と --by-advisor の組を受ける。fable-advisor の 3 本の `承認:` の行を、discovery の spec の承認の相談でも書く形にする（`可` の条件は、spec が依頼の原文を広げも狭めもせず、取り消しにくい操作を含まないとき）
- 子 2（M）: R3・R5。advisor_approval.fulfil_errors と、それだけが読む fulfil の控えを外す。morning.report が history と最後の承認を並べ、c-build.md の C の 5 に写す文を足す
- 子 3（M）: R4。session_start.py の規則の文、段の文書（b-agree・prepare-a・return・c-after-done・dead-end・commands/spec.md）、advisor-rule.md、README を直す

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | cmd_approve の --by-advisor の分岐で、discovery の spec に reply_errors を当て、goal.refuse_mix が --goal と --by-advisor の組を通す | 全部 |
| R2 | light_rules の 2 行の判定を切り出して共用し、command_errors と iac の判定を R1 の門から呼ぶ | 全部 |
| R3 | advisor_approval.fulfil_errors と fulfil の控えを外し、cmd_approve・reply_needed から呼ばない | 全部 |
| R4 | session_start.py の ADVISE と段の文書を直す | 全部 |
| R5 | morning の頭の行が state.json の history と最後の approved_by を approver_line と同じ分け方で並べ、c-build.md の C の 5 に写す文を足す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の repo の discovery の spec に、相談役 2 段の記録を置いた transcript を用意して approve --by-advisor を打つテスト（--goal の有りと無し、記録の無いとき） | 記録があれば approved_by が相談役の印で承認され、無ければ ERROR で phase が discovery のまま |
| R2 | 手元で実物 | QA の書き込み先・未確認・iac・許可リストの外のデプロイの起動の spec に R1 と同じ記録で approve --by-advisor を打つテスト | 4 つとも人の返事が要る ERROR で、人の発言の approve は通る。軽量フローの入口の既存のテストは変えずに通る |
| R3 | 手元で実物 | block の後に満たすかを `一部` に直した spec に相談役の記録で approve --by-advisor を打つテスト。範囲の節を変えた spec も | 前者は承認され、後者は人の返事が要る ERROR |
| R4 | 手元で実物 | session_start.py を実行して出る文と、段の文書の差分を読む | 人に問う範囲が事実・許可・門が人を求めたときに限られ、spec の承認を人に求める文が段の文書に残っていない |
| R5 | 手元で実物 | 人の承認の後に相談役で承認し直した spec に done を打つテスト | 朝の報告に承認が 2 行、承認者と要約つきで順に並ぶ |

- 目的の確かめ: R1

## 制約
- 予算: 270 分
- 大きさ: L
- playbook: feature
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
