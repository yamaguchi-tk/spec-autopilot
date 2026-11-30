# 相談役の定義の、承認し直しの対象と可の条件を、軽量フローの spec を含む形に直す

- ADR: docs/adr/2026-11-30-advisor-reapproval-wording.md

## 目的
人の発言:「2,3,4も実装して」（2 は Issue 180 の残り）。Issue 180 を閉じる。

相談役の定義（fable-advisor と、同じ本文の fable-advisor-high・fable-advisor-opus）の出力の節の `承認:` の欄は、承認し直しの相談を「人が一度承認した spec の block の後」と書き、`可` の条件を「人がすでに承認した要件・自走の範囲の中で」と書く。判定（autopilot.py の human_errors）は phase と自走の範囲のハッシュだけを見るので、人の承認を一度も通っていない軽量フローの spec も承認し直しの相談に来る（意図した動き。docs/adr/2026-11-29-light-advisor-m.md、tests/test_light.py の test_light_block_reapproved_by_advisor_keeps_the_light_mark）。今の文のままだと、相談役は軽量フローの spec の相談を自分の場面と読めないか、「人がすでに承認した要件」が無いので比べる先を持たない。scripts・commands・tests の文は PR 191 で直した。

できあがったら、相談役の定義は判定と同じ対象を書き、軽量フローの spec の承認し直しでも、比べる先（記録した要件・自走の範囲と、依頼の原文）を持つ。

## 要件
- R1: 相談役の定義（fable-advisor.md・fable-advisor-high.md・fable-advisor-opus.md）の出力の節を読むとき、承認し直しの相談の対象は「承認を記録した spec（人の承認の無い軽量フローの spec を含む）の block の後」と書かれ、`grep -rn "人が一度承認した\|人が承認した spec\|人が（一度）承認" plugins/spec-autopilot/` は 0 件になる。
- R2: 同じ欄の承認し直しの `可` の条件を読むとき、比べる先は「最後の承認で記録した要件・自走の範囲」で、軽量フローの spec では依頼の原文（Issue か依頼文）を広げも狭めもしないことが足される。人の決めたこと（上の 0）と食い違わないこと・取り消しにくい操作を含まないことの条件は残る。
- R3: 3 つの定義の本文（frontmatter の後）を比べるとき、3 つは同じで、`承認: 可`・`承認: 否` の行の形は変わらない。

## 非目標
- 判定（autopilot.py・light.py・advisor_approval.py）を変えること
- 軽量フローの M の承認の相談の文を変えること
- opus-advisor.md・advice-checker を変えること（承認し直しの対象を書いた文が無い。`grep -n "一度承認" plugins/spec-autopilot/agents/opus-advisor.md` で 0 件）
- 段の上げ（raises）を承認し直しで空にすること（Issue 180 の問い。references/dead-end.md:5 がすでに「空にならず持ち越す」と決めているので変えない）
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/agents/fable-advisor.md:85（全体）
  - メモ: 出力の節の `承認:` の欄の 1 行
- 変える: plugins/spec-autopilot/agents/fable-advisor-high.md:72（全体）
  - メモ: 同じ 1 行を同じ文に直す
- 変える: plugins/spec-autopilot/agents/fable-advisor-opus.md:72（全体）
  - メモ: 同じ 1 行を同じ文に直す
- 呼び出し元: なし
- 手本: plugins/spec-autopilot/commands/autopilot.md:162（PR 191 で直した対象の文）
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_ladder.py plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_light.py -q -n auto

## 変えない挙動
- 相談役の段の定義の本文が既定と同じ: plugins/spec-autopilot/tests/test_ladder.py::test_every_advisor_rung_has_an_agent_with_the_declared_model_effort_and_the_same_body_as_its_default
- 定義の `承認: 可`・`承認: 否` をコードがそのまま読む: plugins/spec-autopilot/tests/test_advisor_approval.py::test_fable_advisor_definition_names_the_approval_lines_the_code_reads
- 軽量フローの spec の相談役による承認し直し: plugins/spec-autopilot/tests/test_light.py::test_light_block_reapproved_by_advisor_keeps_the_light_mark

## 前提
- 目的に届く: 定義の文が判定と同じ対象を書く。相談役が文をどう読むかは文でしか変えられず、モデルの読み方までは保証しない
- 運用: main が commands/autopilot.md の「人に戻るとき」の承認し直しの手順で fable-advisor を起動し、`承認:` の行を受ける
  - path: plugins/spec-autopilot/commands/autopilot.md:162
- 普通のやり方: なし（この plugin 固有の定義の文言）
- 過去: PR 184 で README と hooks/user_prompt.py を、PR 191 で scripts・commands・tests の文を直し、PR 191 の本文が agents の定義を残りとして挙げた（`gh pr view 191` で確かめた）
- 前提: 承認し直しの判定は phase と自走の範囲のハッシュだけを見る
  - path: plugins/spec-autopilot/scripts/autopilot.py:1042-1050（human_errors）
- 前提: 軽量フローの approve も自走の範囲のハッシュを記録する
  - path: plugins/spec-autopilot/scripts/light.py:83
- 前提: 古い文が残るのは agents の 3 つの定義の出力の節だけ
  - コマンド: `grep -rn "人が一度承認した\|人が承認した spec\|人が（一度）承認" plugins/spec-autopilot/` → fable-advisor.md:85・fable-advisor-high.md:72・fable-advisor-opus.md:72 の 3 件
- 前提: 3 つの定義の本文は同じでなければならない
  - path: plugins/spec-autopilot/tests/test_ladder.py:214-235
- 前提: 段の上げは承認し直しで空にせず持ち越すと決めてある
  - path: plugins/spec-autopilot/references/dead-end.md:5
- 前提: agents の定義は軽量フローの保護 path なので、軽量フローでは直せない
  - path: .spec-autopilot/protected-paths

## 作り方
この spec の ADR のとおり、3 つの定義の `承認:` の欄の同じ 1 行を、同じ文に置き換える。対象は「承認を記録した spec〔人の承認の無い軽量フローの spec を含む〕の block の後」にし（括弧の中なので〔〕を使う。commands/autopilot.md:162 と同じ語）、`可` の条件は「最後の承認で記録した要件・自走の範囲の中で（軽量フローの spec では、依頼の原文〔Issue か依頼文〕を広げも狭めもせず）」にする。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 3 つの定義の対象の文を置き換える | 全部 |
| R2 | 同じ行の可の条件を置き換える | 全部 |
| R3 | 3 つに同じ文を当て、行の形を変えない | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | `grep -rn "人が一度承認した\|人が承認した spec\|人が（一度）承認" plugins/spec-autopilot/` を回し、3 つの定義の `承認:` の行を読む | base で 3 件、tip で 0 件。対象の文が要件どおり |
| R2 | 手元で実物 | 3 つの定義の `承認:` の行の可の条件を読む | 要件どおりの比べる先があり、上の 0 と取り消しにくい操作の条件が残る |
| R3 | 手元で実物 | 回帰テストを回す | base と tip で通る |

- 目的の確かめ: R1

## 制約
- 予算: 30 分
- 大きさ: M
- playbook: なし（agents の定義の文言だけの直しで、当たる種類が無い）
- 想定する脅威: 事故（相談役が軽量フローの spec の承認し直しで、比べる先を持たずに可か否かを決めること）。定義の書き換えを敵対的に使うことは守らない

## モデル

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
