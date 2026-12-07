# 理由の行（unverified の承認・代役の理由）を相談役が承認の条件で読むようにし、文書を合わせる

- ADR: docs/adr/2026-12-07-reason-lines-379.md

## 目的
Issue #379 を直す。spec の最初の承認が相談役 2 段になったとき（PR 368、fable-approver-5 の R1）、`- unverified の承認:`・`- 代役の理由:` の行は「相談役 2 段に渡す spec の中で相談役が読む」と決めた。ところが相談役の agent の `承認: 可` の条件にはこの行が無く、templates/spec.md と playbooks/iac.md は今も「承認で人に示す」「承認のときは先頭に示す」と書く。相談役が理由の行を承認の可否で読むようにし、文書を今の流れに合わせる。人の依頼は「#379 に進む」。

## 要件
- R1: `CLI init` が新しい spec に写す templates/spec.md の「## QA の方向性」の注釈は、`- unverified の承認:` の行を書くよう求め、その行を「承認で人に示す」とは書かず、相談役が読むと書く。
- R2: 相談役の agent の fable-advisor・fable-advisor-high・fable-advisor-opus の `承認:` の欄は、QA の方向性の `- unverified の承認:`・`- 代役の理由:` の行の理由を確かめられないとき `否` にする、と同じ文で書き、字数の上限（tests/context-budget.json）を上げない。
- R3: references/playbooks/iac.md の plan を回す認証が無いときの項は、`- unverified の承認:` の行を「承認のときは先頭に示す」と書かず、「人に示すなら先頭に置く」と書き、字数の上限（tests/context-budget.json）を上げない。

## 非目標
- opus-advisor を変えること（人が名指ししたときだけ起動し、`承認:` の欄を持たない）
- approve・lint・check のコードで理由の行を止めること（ADR に退けた理由を書く）
- references/stages/b-agree.md の「相談役が読む」の文を変えること（今の決定のまま正しい）

## 影響範囲
- 変える: plugins/spec-autopilot/templates/spec.md（全体）
  - メモ: 47 行目の QA の方向性の注釈
- 変える: plugins/spec-autopilot/agents/fable-advisor.md（全体）
  - メモ: 85 行目の `承認:` の欄
- 変える: plugins/spec-autopilot/agents/fable-advisor-high.md（全体）
  - メモ: 72 行目の `承認:` の欄
- 変える: plugins/spec-autopilot/agents/fable-advisor-opus.md（全体）
  - メモ: 72 行目の `承認:` の欄
- 変える: plugins/spec-autopilot/references/playbooks/iac.md（全体）
  - メモ: 9 行目の plan を回す認証が無いときの項
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:899-901
  - メモ: cmd_init が templates/spec.md を新しい spec に写す
- 別の実装: なし
- 同じ入力: なし
- 手本: plugins/spec-autopilot/agents/fable-advisor.md:85（`承認:` の欄の既存の条件の書き方）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_context_budget.py plugins/spec-autopilot/tests/test_init_models.py plugins/spec-autopilot/tests/test_ladder_equivalence.py plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_ladder_setup.py -q -n auto

## 変えない挙動
- `CLI init` は新しい spec にテンプレートを写す: plugins/spec-autopilot/tests/test_init_models.py
- 相談役の段の agent は、model と effort のほかは同じ本文を持つ: plugins/spec-autopilot/tests/test_ladder_equivalence.py
- 文書の字数は上限に収まる: plugins/spec-autopilot/tests/test_context_budget.py::test_every_document_is_within_its_limit

## 前提
- 目的に届く: 要件を全部満たすと、相談役 2 段の承認で理由の行の中身を相談役が判断し、文書も同じことを言う。相談役の判断は散文の規則なので、守られるかは未測
- 運用: spec を書く main と人がテンプレートの注釈と playbook を読んで理由の行を書き、相談役 2 段が承認で読む。手順は変わらない
  - 人の発言: 「#379 に進む」
  - path: docs/specs/2026-12-07-fable-approver-5/spec.md:11
- 普通のやり方: なし（この plugin に固有の手順の文書で、外に同じ種類のものが無い）
- 過去: PR 368（fable-approver-5、commit a8cae1a4）が spec の最初の承認を相談役 2 段に回し、R1 で理由の行を「相談役が読む」と決めたが、相談役の agent とテンプレートは直さなかった。PR 380（#372）の独立レビューが残りを見つけ、#379 にした。同じ Issue の PR・ブランチ・spec は無い（gh pr list と git grep で確かめた）
- 前提: fable-approver-5 の R1 は、理由の行を相談役 2 段に渡す spec の中で相談役が読むと決めた
  - path: docs/specs/2026-12-07-fable-approver-5/spec.md:11
- 前提: 相談役の agent と advisor-rule.md に、理由の行を承認の可否に使う条件は今は無い
  - コマンド: `git grep -n -e 代役 -e "unverified の承認" -- plugins/spec-autopilot/agents/fable-advisor.md plugins/spec-autopilot/agents/opus-advisor.md plugins/spec-autopilot/references/advisor-rule.md` → 0 件
- 前提: fable-advisor の 3 本は、`承認:` の欄の行が同じ文である
  - path: plugins/spec-autopilot/agents/fable-advisor.md:85
  - path: plugins/spec-autopilot/agents/fable-advisor-high.md:72
  - path: plugins/spec-autopilot/agents/fable-advisor-opus.md:72
- 前提: lint と check は理由の行の有無と形だけを確かめる
  - path: plugins/spec-autopilot/scripts/stages.py:328-344
- 前提: 相談役 3 本の字数は上限まで 13 字しか余らず、上限を上げる context-budget.json も数える変更に入るので、足す文の分を同じ欄の中で詰める
  - path: plugins/spec-autopilot/tests/context-budget.json:17-19

## 作り方
fable-advisor の 3 本の `承認:` の欄で、「どの承認も迷うときは `否`（否なら承認されず、人に 1 通で示される）」を「どの承認も、`- unverified の承認:`・`- 代役の理由:` の理由を確かめられないときと、迷うときは `否`」に替え、同じ欄の「ほかの相談では書かない。」（前の文の「承認の相談だけ書く」と同じこと）を消す。3 本とも字数が上限ちょうどに収まる（書き込まずに測った）。templates/spec.md:47 の「を書き、承認で人に示す。」を「を書く（相談役が読む）。」に、iac.md:9 の「承認のときは先頭に示す」を「人に示すなら先頭に置く」に替える。b-agree.md・opus-advisor・コードは変えない。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | templates/spec.md:47 の「を書き、承認で人に示す。」を「を書く（相談役が読む）。」にする | 全部 |
| R2 | fable-advisor の 3 本の `承認:` の欄の最後の文を替え、重なる 1 文を消して字数を上限の中に収める | 全部 |
| R3 | iac.md:9 の「承認のときは先頭に示す」を「人に示すなら先頭に置く」に替える | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の git repo で本物の `CLI init` を回し、できた spec.md の QA の方向性の注釈を grep する | `unverified の承認` の行と `相談役が読む` があり、`承認で人に示す` が 0 件 |
| R2 | 手元で実物 | 3 本の agent の `承認:` の行を取り出して比べ、`代役の理由` を grep する。字数のテストと段の同値のテストを回す | 3 本の行が同じで、どれも `unverified の承認` と `代役の理由` を含む。テストが通る |
| R3 | 手元で実物 | `git grep -n "承認のときは先頭に示す" -- plugins/` と `grep -c "人に示すなら先頭に置く" plugins/spec-autopilot/references/playbooks/iac.md` を回す | 前者が 0 件、後者が 1 |

- 目的の確かめ: R2

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: bug-fix
- 想定する脅威: 事故だけ（main が自分で書いた理由の行が、中身を誰も判断しないまま承認を通る）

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
