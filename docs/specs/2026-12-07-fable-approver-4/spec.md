# SessionStart の規則と相談の文書を、spec の承認を相談役 2 段で決める形にする

- ADR: docs/adr/2026-12-07-fable-approver-4.md

## 目的
人の発言:「Fableを承認役にして自律的に進められるようにしたい」「当初の計画からの変更もFableの意見が合理的で問題なければ進めてよい」「HITLの時間の待ちがもったいない」「広げて進める」。

親の spec（docs/specs/2026-12-06-fable-approver）の R4 のうち、規則の文（SessionStart の相談役の規則・相談の手順の文書・/spec の壁打ちの道・README）を受け持つ。子 1〜3 で、approve は壁打ち中の spec の最初の承認と要件を緩める承認し直しを相談役 2 段の記録で受け、fable-advisor はその相談で `承認:` の行を書くようになった。ところが SessionStart の規則は、spec を承認するかの問いを (c) として人に問わせ、相談役を回す場面に最初の承認を挙げていないので、main は今も人に spec を示して待つ。できあがったら、main は spec の承認と目的を変える決定を相談役 2 段で決め、人に問うのは、人しか知らない事実・1 操作ごとの許可・相談役 2 段の門が人の返事を求めたときだけになる。段の文書（合意・壁打ち・人に戻るとき）は次の子が直す。

## 要件
- R1: hooks/session_start.py の ADVISE は、spec を承認するかの問いと目的を変える決定（(c)）を、相談役 2 段（fable-advisor → advice-checker）で決めると書き、人に問うのを (a) 人しか知らない事実・(b) 1 操作ごとの許可・相談役 2 段の門が人の返事を求めたとき（相談役の否、検証役の反証ありか確かめられない 1 以上、approve が人の返事を求めた ERROR）に限る。1 段目の相談役を回す場面に、壁打ち中の spec の最初の承認（`approve --by-advisor`。`--goal` の目的の spec を含む）を足す。spec を承認するかの問いを (c) に数える文と、(c) の例外の文書（references/c-exception.md）を名指す文と、問いの形（`問いの種類:`・`背景:`・`推奨:` の 3 行）の文は残す（門が人を求めて spec の承認を人に問うときの問いの種類は「目的を変える決定」のまま）。
- R2: references/advisor-rule.md の 2 段の相談の場面の一覧は、R1 の ADVISE と同じ場面を挙げる。
- R3: commands/spec.md の壁打ちの道の 6 は、spec を人に示して OK を求める代わりに、相談役 2 段を回して `approve --by-advisor` を打ち、approve が人の返事を求めたとき（相談役の否・検証役の反証ありを含む）だけ spec を人に示すと書く。
- R4: README.md の相談役の規則の写し（43 行）は R1 の ADVISE と同じ場面と人に問う範囲を書き、承認の説明は、`approve --by-advisor` が壁打ち中の spec の最初の承認も受けることと、満たすかが `全部` から `一部` に動いた承認し直しも受けることを書く。
- R5: 4 本の文書の字数は、同じ文書の言い回しを詰めても収まらないときだけ tests/context-budget.json の上限を上げ、上げた文書・字数・理由を PR 本文に書く（ほかの文書の上限は変えない）。

## 非目標
- 段の文書（references/stages/b-agree.md・prepare-a.md・return.md）を直すこと（親の R4 の残り。次の子 2026-12-07-fable-approver-5 が受け持つ）
- Stop hook が求める問いの形と問いの種類の値（stop.QUESTION_KINDS）を変えること
- (c) の例外の手続き（references/c-exception.md）を変えること
- done の後の承認し直しを相談役に任せること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/hooks/session_start.py:29-56（ADVISE）
- 変える: plugins/spec-autopilot/references/advisor-rule.md（全体）
  - メモ: 13 行の場面の一覧だけ
- 変える: plugins/spec-autopilot/commands/spec.md（全体）
  - メモ: 63-65 行の壁打ちの道の 6 とその後の文だけ。37 行の問いの書き方の 7（spec を承認するかの問いを「目的を変える決定」に数える文）は、門が人を求めて問うときの種類として R1 の後も合うので変えない
- 変える: plugins/spec-autopilot/README.md（全体）
  - メモ: 43 行の相談役の規則の写しと、89 行の承認の説明だけ
- 変える: plugins/spec-autopilot/tests/context-budget.json（全体）
  - メモ: R5。4 本のうち詰めて収まらないものの上限だけ
- 変える: plugins/spec-autopilot/tests/test_autopilot.py（全体）
  - メモ: 1734-1745 行の ADVISE の文を突き合わせる 2 本（人に問う範囲と、相談役を回す 5 つの場面）を R1 の文に直す
- 呼び出し元: なし
- 手本: plugins/spec-autopilot/references/stages/return.md:26-32（block の後の承認し直しの 2 段の手順）
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_context_budget.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py plugins/spec-autopilot/tests/test_goal_carried_lows.py plugins/spec-autopilot/tests/test_spec_command.py plugins/spec-autopilot/tests/test_autopilot.py -q -n auto

## 変えない挙動
- (c) の例外の文書を名指す: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py
- 問いの種類の写しが Stop hook と同じ順: plugins/spec-autopilot/tests/test_goal_carried_lows.py::test_question_kinds_written_in_the_docs_match_stop_question_kinds_in_order
- ADVISE が問いの書き方の節を名指す: plugins/spec-autopilot/tests/test_autopilot.py::test_session_start_points_to_the_ask_plainly_section_outside_any_spec
- ADVISE が相談の文書を名指す: plugins/spec-autopilot/tests/test_autopilot.py::test_session_start_names_the_advisor_procedure_doc_that_autopilot_md_points_at
- 文書の字数の上限: plugins/spec-autopilot/tests/test_context_budget.py

## 前提
- 目的に届く: これで、規則の文が main に spec を人に示させなくなる。段の文書（b-agree.md の B の 4 など）は次の子が直すまで人に示す手順を書いているので、/autopilot の合意の段では待ちが残りうる
- 運用: 人は依頼を出し、相談役 2 段が通さなかった承認と、人しか知らない事実と、1 操作ごとの許可にだけ答える。相談役が承認したことは、朝の報告と PR 本文の承認者の行で後から読む
  - 人の発言: 「当初の計画からの変更もFableの意見が合理的で問題なければ進めてよい」
- 普通のやり方: この repo の相談役の規則（SessionStart の ADVISE と advisor-rule.md）の書き方に沿う。出典は plugins/spec-autopilot/hooks/session_start.py:29-56
- 過去: 親の spec（人が 2026-12-06 に承認）の R4 と、その ADR（docs/adr/2026-12-06-fable-approver.md）の Decision。子 1〜3（PR 362・365・366）で approve と fable-advisor を直した。Issue の番号の名指しは無い
- 前提: ADVISE は spec を承認するかの問いを (c) に入れて人に問わせ、相談役を回す場面に最初の承認が無い
  - path: plugins/spec-autopilot/hooks/session_start.py:33-46
- 前提: approve --by-advisor は壁打ち中の spec の最初の承認を受け、fable-advisor はその相談で `承認:` を書く
  - path: plugins/spec-autopilot/scripts/autopilot.py:1084-1105、plugins/spec-autopilot/agents/fable-advisor.md:85
- 前提: hooks/user_prompt.py の docstring は、子 2（PR 366）で最初の承認を足し、満たすかの条件を外してある
  - path: plugins/spec-autopilot/hooks/user_prompt.py:16-18
- 前提: 4 本の文書の字数は上限に近い
  - コマンド: `python3 -m pytest plugins/spec-autopilot/tests/test_context_budget.py -q` → 通る（ADVISE ほか 2194/2201、advisor-rule.md 1951/1951、commands/spec.md 5244/5245、README.md 12929/12931）

## 作り方
ADVISE の (c) を、spec を承認するかの問いも含めて相談役 2 段で決めると書き直し、人に問うのは (a)・(b)・門が人を求めたときと書き直す。(3) の場面の並びに最初の承認を足す。advisor-rule.md の 13 行の並びを同じにする。commands/spec.md の 6 を 2 段と `approve --by-advisor` に替える。README の 89 行の承認の説明に最初の承認を足し、満たすかの条件を外す。字数は同じ文書の言い回しを詰めて収める。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | ADVISE の (c) と (3) の文を書き直し、test_autopilot.py の ADVISE の文を突き合わせる 2 本を直す | 全部 |
| R2 | advisor-rule.md の場面の並びを ADVISE と同じにする | 全部 |
| R3 | commands/spec.md の壁打ちの道の 6 を 2 段と approve --by-advisor に替える | 全部 |
| R4 | README の規則の写しと承認の説明を直す | 全部 |
| R5 | 同じ文書の言い回しを詰め、収まらない文書だけ上限を上げて PR 本文に理由を書く | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | session_start.py を実行して出る文を読み、test_spec_autopilot_wiring・test_goal_carried_lows・test_autopilot を回す | spec を承認するかの問いを人に問わせる文が無く、最初の承認が相談役を回す場面にあり、c-exception.md と問いの形の文が残る。テストが通る |
| R2 | 手元で実物 | advisor-rule.md の差分を ADVISE と突き合わせる | 場面の並びが同じ |
| R3 | 手元で実物 | commands/spec.md の差分を読む | 6 が 2 段と approve --by-advisor で、人に示すのは approve が人の返事を求めたときだけ |
| R4 | 手元で実物 | README の差分を ADVISE と autopilot.py の approve の挙動と突き合わせる | 43 行の場面と人に問う範囲が ADVISE と同じで、最初の承認と満たすかの条件の説明が挙動と合う |
| R5 | 手元で実物 | test_context_budget.py を回す | 通る |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: feature
- 親 spec: 2026-12-06-fable-approver
- 親の要件: R4
- 想定する脅威: 事故（規則の文が、人しか知らない事実や 1 操作ごとの許可まで相談役に任せるよう読める）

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
