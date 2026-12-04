# block の後の 1 通の書き方を、問いの 3 行の形で締める

- ADR: docs/adr/2026-12-04-return-question-form.md

## 目的
Issue #245。block の後に承認し直しが通らないとき、main は `references/stages/return.md` の「人に戻るとき」の箇条（満たせない要件・試したこと・選択肢と推奨）どおりに 1 通を書いて人に問う。この箇条には、Stop hook が人への問いに求める形（`問いの種類:`・`背景:`・`推奨:` の 3 行と、`？` で終わる問いの行が 1 つ）が無い。箇条どおりに書いて turn を終えると、Stop hook に 1 回押し返され、書き直しの 1 往復が増える。手順書の 1 通の書き方が、hook の求める形をはじめから指すようにする。

## 要件
- R1: return.md の「人に戻るとき」の書き方どおりに、承認し直しが通らなかった block の後の 1 通を書いて turn を終えるとき、Stop hook の問いの形の判定（hooks/stop.py の question_demand）は押し返さない。
- R2: 直した後の return.md は、文書の字数の上限（tests/context-budget.json の 4,425 字）の中に収まり、上限を上げない。

## 非目標
- Stop hook の判定（question_demand）を変えること
- 問う範囲（asking.md）と、相談の決め方（SessionStart の相談役の規則）の中身を変えること
- 問いの書き方（commands/spec.md）の文を写して増やすこと
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/references/stages/return.md:24（全体）
  - メモ: 「この 1 通で人に問うのは…」の段落を、問いの書き方の 7 の形で締める 1 文と、相談の決め方を SessionStart の相談役の規則に任せる短い文に置き換える（advisor-rule.md・README・SessionStart の規則と同じ中身を写した部分を外し、字数を増やさない）
- 呼び出し元: plugins/spec-autopilot/commands/autopilot.md:29
  - メモ: 振り分け役が「人に戻るとき」に return.md を指す
- 同じ入力: なし
- 手本: plugins/spec-autopilot/references/stages/return.md:26（同じ節の、別のファイルの決まりを名指しで指す書き方）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_context_budget.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py plugins/spec-autopilot/tests/test_advisor_approval.py -q

## 変えない挙動
- return.md が asking.md の範囲を指し、範囲の文を写さない: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_asking_range_sentence_lives_only_in_asking_md_and_a2_and_return_point_to_it
- 人に戻るときの節が相談役 2 段・承認し直し・行列の次・朝の報告を書いている: plugins/spec-autopilot/tests/test_advisor_approval.py::test_commands_autopilot_gives_the_two_stage_night_procedure_with_flags_the_cli_accepts
- 文書の字数が上限の中にある: plugins/spec-autopilot/tests/test_context_budget.py::test_every_document_is_within_its_limit

## 前提
- 目的に届く: 1 通の締めの形を手順書が指すので、箇条どおりに書いた 1 通は押し返されない。問いの中身（背景が十分か）は hook も見ないので、この spec でも確かめない
- 運用: なし（main が block の後に return.md を読んで 1 通を書くときに効く。人の手順は増えない）
- 普通のやり方: なし（この plugin の手順書と hook の間の書き方の食い違いで、外に同じ種類の事例が無い）
- 過去: Issue #245 は、cut-needless-approvals の子 cna-5（問いの形を Stop hook で確かめる）の評価の後、手順書のほかの問いの書き方を見直して見つかった（押し返しを実際の run で観測した記録は無い）。`gh pr list --state all --search 245` と、全 ref の spec.md の git grep で、同じ Issue を直す PR・spec は 0 件
- 前提: return.md の「人に戻るとき」は、問いの 3 行の形を書いていない
  - コマンド: `grep -c 問いの種類 plugins/spec-autopilot/references/stages/return.md` → 0（origin/main の bef5d66f）
- 前提: Stop hook は、spec-autopilot のセッションで `？` で終わる行のある返事に、その行がちょうど 1 つ・`問いの種類:`（3 つのどれか）・`背景:`・`推奨:` の行を求め、欠ければ押し返す
  - path: plugins/spec-autopilot/hooks/stop.py:503-531（question_demand）
- 前提: 問いの書き方の 7 が、3 行の形と問いの行 1 つを定め、return.md の 1 通もこの節の対象に挙げる
  - path: plugins/spec-autopilot/commands/spec.md:27（return.md の 1 通を対象に挙げる）、plugins/spec-autopilot/commands/spec.md:37（7 の形）
- 前提: return.md は字数の上限 4,425 字にちょうど達している
  - path: plugins/spec-autopilot/tests/context-budget.json:44
  - コマンド: `python3 -c "print(len(open('plugins/spec-autopilot/references/stages/return.md').read()))"` → 4425
- 前提: 置き換える段落の相談の決め方は、SessionStart の相談役の規則と advisor-rule.md に同じ中身がある
  - path: plugins/spec-autopilot/hooks/session_start.py:29（ADVISE）、plugins/spec-autopilot/references/advisor-rule.md:9（反証ありの扱い）

## 作り方
return.md の「この 1 通で人に問うのは…」の段落の頭に、1 通を問いの書き方の 7 の形で締める 1 文を足し、同じ段落の相談の決め方（SessionStart の相談役の規則・advisor-rule.md と同じ中身）を、規則を名指しする短い文に置き換える。asking.md を指す文の頭は、既存のテストが名指しするので変えない。字数は 4,425 字から 4,420 字になる（試作の差分で測った）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 1 通を問いの書き方の 7 の形で締めると return.md に書く | 全部 |
| R2 | 相談の決め方の写しを外して、足した 1 文の字数を相殺する | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 評価役が return.md の「人に戻るとき」だけを読んで block の後の 1 通を書き、その 1 通を最後の返事にした transcript とセッションの記録を作って、hooks/stop.py の question_demand に通す。base の return.md でも同じことをする | base の 1 通は押し返され（3 行のどれかが欠ける）、tip の 1 通は押し返されない（None） |
| R2 | 手元で実物 | 回帰テストのコマンドを回す | 全部通る |

- 目的の確かめ: R1

## 制約
- 予算: 30 分
- 大きさ: S
- playbook: bug-fix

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
