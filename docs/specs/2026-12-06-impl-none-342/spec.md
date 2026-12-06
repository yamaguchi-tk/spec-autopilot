# 影響範囲の `- 別の実装: なし` を、パスではなく「無い」として受ける

- ADR: docs/adr/2026-12-06-impl-none-342.md

## 目的
人の発言（順に）:「3は判定の不具合と不安定なテストを実施」「順次実施して」「特段予定通りだったら自律で進めて」。直す Issue は #342。

観測した事実: 2026-11-28〜12-05 に、依る spec の着手の時点の lint で、`- 別の実装: なし` を「なし」というパスとして読み、照合の起点の commit に無いと ERROR にしたことで、業務の repo の spec が 2 本 block になった（Issue #342）。同じ節の `- 呼び出し元:` と `- 同じ入力:` は `なし` を受けるので、同じ書き方で書くと落ちる。依る spec の承認（`--queue`）ではパスの突き合わせを外すので、着手の時点まで分からず、承認→block→直す→承認し直しの 1 往復が人に増える。

できあがったら、影響範囲に `- 別の実装: なし` と書いた spec は、lint で ERROR にならず、別の実装の数にも数えない。

## 要件
- R1: 既存の repo の spec の「## 影響範囲」に `- 別の実装: なし` の行があるとき、`autopilot.py lint` はその行を ERROR にせず、大きさの別の実装の数にも数えない。
- R2: 同じ spec に `- 別の実装: なし` と `- 別の実装: <path>` の行を両方書いたとき、`autopilot.py lint` は、どちらかにするよう ERROR を出す（`- 呼び出し元:` の両方書きと同じ扱い）。

## 非目標
- `- 別の実装:` の行を必須にすること（今のとおり書かなくてよい）
- `- 手本:` など、ほかの行の書き方を変えること
- 依る spec の承認（`--queue`）の時点でパスを突き合わせること
- 版数を上げること（ほかの直しと合わせて、最後に版数だけの PR で上げる）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:74-84（IMPACT_KINDS）
  - メモ: `("呼び出し元なし", ...)` と同じく、`_PATH` より先に当てる `("別の実装なし", ^- 別の実装:[ \t]*なし[ \t]*$)` の行を足す
- 変える: plugins/spec-autopilot/scripts/autopilot.py:316-332（_caller_gaps、_impact_gaps）
  - メモ: `なし` とパスの両方書きを ERROR にする関数を、_caller_gaps と同じ形で足すか、_caller_gaps を役の名前で引けるように広げる
- 変える: plugins/spec-autopilot/scripts/autopilot.py:340-358（impact）
  - メモ: 350 行の飛ばす役に `別の実装なし` を足す。345 行の ERROR の文は変えない（tests/autopilot_before.py:20-21 に同じ文の写しがあり、test_autopilot_equivalence.py が戻り値を完全一致で比べる）
- 変える: plugins/spec-autopilot/references/existing-repo.md（全体）
  - メモ: `- 別の実装: <path>:<行>`（無ければ書かないか `なし`）に直す
- 変える: plugins/spec-autopilot/templates/spec.md（全体）
  - メモ: 影響範囲のコメントの `- 別の実装: <path>:<行>` に、無ければ `なし` と足す
- 呼び出し元: plugins/spec-autopilot/scripts/lineup.py:175
  - メモ: 着手の時点の lint（impact を commit ありで呼ぶ）。autopilot.py の lint・approve も impact を呼ぶ
- 変える: plugins/spec-autopilot/tests/context-budget.json（全体）
  - メモ: references/existing-repo.md（1864 字）と templates/spec.md（4556 字）は上限ちょうどなので、`なし` を足す分だけ上限を上げ、PR 本文に理由を書く
- 同じ入力: なし
- 手本: plugins/spec-autopilot/tests/test_size.py:74-92（test_lint_requires_the_caller_line_or_none、test_lint_rejects_none_together_with_caller_paths）
  - メモ: 既存の repo の spec を組んで lint を回すテストの形を借りる
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_size.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_autopilot_equivalence.py plugins/spec-autopilot/tests/test_context_budget.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_ladder.py plugins/spec-autopilot/tests/test_init_models.py -q -n auto

## 変えない挙動
- `- 呼び出し元:` の行が無いと ERROR にする: plugins/spec-autopilot/tests/test_size.py::test_lint_requires_the_caller_line_or_none
- `- 呼び出し元:` に `なし` とパスを両方書くと ERROR にする: plugins/spec-autopilot/tests/test_size.py::test_lint_rejects_none_together_with_caller_paths

## 前提
- 目的に届く: 観測した 2 本の block は、どちらも `- 別の実装: なし` の行が原因だった。直せば同じ原因の block は起きない。ほかの行の書き方の誤りによる block は減らない
- 運用: なし（lint の判定を直すだけで、人や main が続けて行う作業は無い）
- 普通のやり方: なし（この plugin の spec の書式の中の決まりで、外の慣行は当たらない）
- 前提: 今の lint は `- 別の実装: なし` を「なし」というパスとして読み、ERROR にする。`- 呼び出し元: なし` は通す
  - コマンド: `python3 -I -c '<impact に「- 変える: plugins/spec-autopilot/scripts/autopilot.py:74-84（IMPACT_KINDS）」と「- 別の実装: なし」か「- 呼び出し元: なし」を渡す>'` → 別の実装は「`- 別の実装:` の なし が 照合の起点の commit 992b35f0f5f8（init の時点）に無い（新しく作るなら `- 新規:` に書く）」、呼び出し元は []
- 前提: `なし` をパスに読まないための行は、`_PATH` の行より先に当てる必要がある（classify は IMPACT_KINDS の順に当てる）
  - path: plugins/spec-autopilot/scripts/autopilot.py:77
- 前提: test_autopilot_equivalence.py は、複雑度を下げる前の写し（autopilot_before.py）と今の impact の戻り値を突き合わせる。`- 別の実装: なし` を入力に含むなら、写しと結果が変わる
  - path: plugins/spec-autopilot/tests/autopilot_before.py:1
- 過去: Issue #342 を直す PR・spec は無かった（gh pr list --search 342、docs/specs の git grep で確かめた）。`- 呼び出し元: なし` を受ける形は、呼び出し元の行を必須にしたときに入った

## 作り方
IMPACT_KINDS に、`呼び出し元なし` と同じく `_PATH` より先に当てる `別の実装なし` の行を足す。impact の飛ばす役に足し、別の実装の数（decl["others"]）に入れない。`なし` とパスを両方書いたときは、_caller_gaps と同じ形で ERROR を返す。references/existing-repo.md・templates/spec.md の書式の説明に `なし` を足し、字数の上限を足した分だけ上げる。ERROR の文は、古い写しとの等価性のテストがあるので変えない（docs/adr/2026-12-06-impl-none-342.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | IMPACT_KINDS に `別の実装なし` を `_PATH` の行より先に足し、impact で飛ばす | 全部 |
| R2 | _caller_gaps と同じ形で、`別の実装なし` と `別の実装` の両方があれば ERROR を返す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の git repo に既存の repo の spec を作り、「## 影響範囲」に `- 別の実装: なし` を書いて `autopilot.py lint` を回す | base では「`- 別の実装:` の なし が … に無い」の ERROR が出て、tip では出ない。大きさの数え方の別の実装が増えない |
| R2 | 手元で実物 | 同じ spec に `- 別の実装: なし` と、起点の commit にある path の `- 別の実装:` を両方書いて lint を回す | tip で、両方書きを指す ERROR が出る |

- 目的の確かめ: マージ後（次に業務の repo で依る spec に `- 別の実装: なし` を書いたとき、着手で block にならないことを runs.jsonl の block の理由で見る）

## 制約
- 予算: 45 分
- 大きさ: M
- playbook: bug-fix
- 想定する脅威: lint の判定を変える。受ける形を 1 つ足すだけで、パスの突き合わせを外すものではない。`なし` 以外の語をパスとして読む今の扱いは変えない

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時の git repo と、この worktree の plugin
- QA の書き込み先: 手元の一時の repo と、spec のディレクトリの evidence だけ
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
