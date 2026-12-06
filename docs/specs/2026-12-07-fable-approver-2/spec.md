# fable-advisor が、spec の最初の承認の相談でも `承認:` の行を書く

- ADR: docs/adr/2026-12-07-fable-approver-2.md

## 目的
人の発言:「Fableを承認役にして自律的に進められるようにしたい」「HITLの時間の待ちがもったいない」「広げて進める」。

親の spec（docs/specs/2026-12-06-fable-approver）の R1 の残りを受け持つ。子 1（PR 362）で、`approve --by-advisor` は壁打ち中の spec の最初の承認を相談役 2 段の記録で受けるようになった。ところが fable-advisor は `承認:` の行を、承認し直しと軽量フローの M の承認の相談だけで書く。そのため、最初の承認の相談では `承認: 可` が出ず、門が実際には通らない。できあがったら、fable-advisor が最初の承認の相談でも `承認:` の行を書き、相談役 2 段で最初の承認が通るようになる。

## 要件
- R1: fable-advisor の 3 本（fable-advisor・fable-advisor-high・fable-advisor-opus）は、`承認:` の行を書く相談に、壁打ち中の spec の最初の承認（`--goal` の目的の spec を含む）と目的の spec の子の承認の相談を含め、そのとき `可` にするのは、spec の要件・完了条件・非目標が依頼の原文と人の決めたことを広げも狭めもせず、取り消しにくい操作を含まず、人しか知らない事実に依る点が残っていないときだけと書き、迷うときは `否` にすることを全部の相談の種類に当てる。承認し直しと軽量フローの M の承認の相談の `可` の条件は今のまま残し、3 本の本文は同じにする。
- R2: 3 本のファイルの字数は、tests/context-budget.json の今の上限を超えない（上限を上げない）。
- R3: hooks/user_prompt.py と scripts/advisor_approval.py の docstring の `approve --by-advisor` の説明は、壁打ち中の spec の最初の承認も、人の発言の代わりに相談役 2 本の起動の記録で確かめると書く（挙動は変えない）。

## 非目標
- `承認:` の行の形（`承認: 可` か `承認: 否` の 1 行）と、出力のほかの項を変えること
- advice-checker の本文を変えること
- SessionStart の規則の文と段の文書を変えること（親の R4。後の子が受け持つ）
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/agents/fable-advisor.md（全体）
  - メモ: 85 行の `承認:` の項だけ
- 変える: plugins/spec-autopilot/agents/fable-advisor-high.md（全体）
  - メモ: 72 行の `承認:` の項だけ
- 変える: plugins/spec-autopilot/agents/fable-advisor-opus.md（全体）
  - メモ: 72 行の `承認:` の項だけ
- 変える: plugins/spec-autopilot/hooks/user_prompt.py（全体）
  - メモ: 16-18 行の docstring だけ
- 変える: plugins/spec-autopilot/scripts/advisor_approval.py（全体）
  - メモ: 4-6 行のモジュールの docstring だけ（「初回の承認は人の返事が要る」）
- 呼び出し元: plugins/spec-autopilot/scripts/advisor_approval.py:214-219
  - メモ: `承認:` の行がちょうど 1 本であることを読む
- 手本: plugins/spec-autopilot/agents/fable-advisor.md:85
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_ladder.py plugins/spec-autopilot/tests/test_advisors.py plugins/spec-autopilot/tests/test_context_budget.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py plugins/spec-autopilot/tests/test_advisor_approval.py -q -n auto

## 変えない挙動
- 段ごとの写しの本文が同じ: plugins/spec-autopilot/tests/test_ladder.py::test_every_advisor_rung_has_an_agent_with_the_declared_model_effort_and_the_same_body_as_its_default
- 文書の字数の上限: plugins/spec-autopilot/tests/test_context_budget.py
- 相談役の記録の判定: plugins/spec-autopilot/tests/test_advisor_approval.py

## 前提
- 目的に届く: これで、壁打ち中の spec の最初の承認の相談で fable-advisor が `承認:` を書き、子 1 の門が実際に通る。main が最初の承認の相談を回す手順（段の文書）は、後の子が直すまで今のまま
- 運用: main が最初の承認の前に fable-advisor → advice-checker を回すと、`approve --by-advisor` で人の返事を待たずに承認される
  - 人の発言: 「当初の計画からの変更もFableの意見が合理的で問題なければ進めてよい」
- 普通のやり方: 今の `承認:` の項の書き方（相談の種類ごとに `可` の条件を書く）に沿う。出典は plugins/spec-autopilot/agents/fable-advisor.md:85
- 過去: 子 1（docs/specs/2026-12-06-fable-approver-1、PR 362）で、approve の門を壁打ち中の spec に開いた。Issue の番号の名指しは無い
- 前提: fable-advisor は `承認:` の行を、承認し直しと軽量フローの M の承認の相談だけで書く
  - path: plugins/spec-autopilot/agents/fable-advisor.md:85
- 前提: 相談役の段の写し 2 本は、frontmatter のほか本文が同じ
  - path: plugins/spec-autopilot/agents/fable-advisor-high.md:72、plugins/spec-autopilot/agents/fable-advisor-opus.md:72
- 前提: 3 本の字数は context-budget.json の上限ちょうどで、足すだけでは上限を超える
  - コマンド: `python3 -c "import json;b=json.load(open('plugins/spec-autopilot/tests/context-budget.json'));[print(k,b[k],len(open(k,encoding='utf-8').read())) for k in b if 'fable-advisor' in k]"` → 3 本とも上限と同じ字数（7020・7018・7771）
- 前提: approve の門は、fable-advisor の最後の返答に `承認:` の行がちょうど 1 本あることを求める
  - path: plugins/spec-autopilot/scripts/advisor_approval.py:214-219

## 作り方
`承認:` の項を、相談の種類を並べる形（最初の承認・目的の spec の子の承認・承認し直し・軽量フローの M）に書き直し、`可` の条件を種類ごとに短く書く。増えた字数は、同じ項の言い回しを詰めて上限の中に収める。3 本に同じ文を入れる。user_prompt.py と advisor_approval.py の docstring の文を直す。テストが読む `承認: 可`・`承認: 否` のバッククォート付きの文字列（tests/test_advisor_approval.py:503-507）は残す。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | `承認:` の項を相談の種類を並べる形に書き直し、最初の承認と子の承認の `可` の条件を足し、3 本に同じ文を入れる | 全部 |
| R2 | 同じ項の言い回しを詰めて、3 本の字数を上限の中に収める | 全部 |
| R3 | user_prompt.py と advisor_approval.py の docstring の文を直す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 3 本の差分を読み、test_ladder の本文の一致のテストを回す | 3 本とも最初の承認と子の承認の相談で `承認:` を書く文と `可` の条件があり、承認し直しと軽量フローの M の条件が残り、本文が同じ |
| R2 | 手元で実物 | test_context_budget.py を回す | 通り、context-budget.json は変わっていない |
| R3 | 手元で実物 | user_prompt.py と advisor_approval.py の差分を読む | docstring だけが変わり、最初の承認の説明がある |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: feature
- 親 spec: 2026-12-06-fable-approver
- 親の要件: R1
- 想定する脅威: 事故（fable-advisor が、依頼を広げるか狭める spec や取り消しにくい操作を含む spec に `可` を出す）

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
