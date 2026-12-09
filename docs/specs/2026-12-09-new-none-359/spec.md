# 影響範囲の `- 新規: なし` を、読めない行として ERROR にする

- ADR: docs/adr/2026-12-09-new-none-359.md

## 目的
人の発言（順に）:「Issueを順次対応して」「直す中身が決まっているものはHITL不要で順次マージして良い」。直す Issue は #359（本文の写し: docs/specs/2026-12-09-new-none-359/evidence/issue-359.md。期待は「`- 新規: なし` は読めない行として ERROR にする（新しいファイルが無いなら行ごと書かない）」）。

観測した事実: #342 の評価役が、同じ種類の箇所を探して、影響範囲の `- 新規: なし` が `なし` という名前の新しいファイルとして数えられることを見つけた（Issue #359）。`- 変える:` の行が無い spec でも、`- 変える:` か `- 新規:` の行を書くよう求める ERROR が出ず、変えるファイルの数が 1 つ増える。

できあがったら、`- 新規: なし` を書いた spec は、lint が読めない行として止め、新しいファイルが無いなら行ごと書かないよう直させる。

## 要件
- R1: 既存の repo の spec の「## 影響範囲」に `- 新規: なし` の行（バッククォートで囲んだ形を含む）があるとき、`autopilot.py lint` はその行を「影響範囲の行の形が読めない」ERROR にし、`なし` を変えるファイルに数えない。
- R2: 同じ spec に `- 変える:` の行も `- 新規: <path>` の行も無いとき、`autopilot.py lint` は `- 変える:` か `- 新規:` の行を書くよう求める ERROR を出す。

## 非目標
- `- 新規: なし` を「無い」として受けること
- ほかの役の行（`- 変える:`・`- 呼び出し元:`・`- 別の実装:`・`- 同じ入力:`）の書き方を変えること
- ERROR の文を変えること
- 版数を上げること（ほかの直しと合わせて、最後に版数だけの PR で上げる）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:74-84（IMPACT_KINDS）
  - メモ: `新規` の行の正規表現に、`なし` だけ（バッククォートの有無を問わない）の行を外す先読みを足す
- 呼び出し元: plugins/spec-autopilot/scripts/lineup.py:179
  - メモ: 着手の時点の lint。autopilot.py の lint・approve も impact を呼ぶ
- 同じ入力: なし
- 手本: plugins/spec-autopilot/tests/test_size.py:94-106（test_lint_accepts_none_for_the_other_implementation_line、test_lint_rejects_none_together_with_other_implementation_paths）
  - メモ: 既存の repo の spec を組んで lint を回すテストの形を借りる
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_size.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_autopilot_equivalence.py -q -n auto

## 変えない挙動
- `- 新規: <path>` は新しいファイルとして数える: plugins/spec-autopilot/tests/test_size.py::test_lint_does_not_count_declared_test_paths_as_changed
- `- 新規: <path>` の path が起点の commit にもうあれば ERROR にする: plugins/spec-autopilot/tests/test_autopilot.py::test_lint_rejects_impact_lines_that_do_not_match_the_start_commit
- `- 別の実装: なし` は ERROR にせず数えない: plugins/spec-autopilot/tests/test_size.py::test_lint_accepts_none_for_the_other_implementation_line

## 前提
- 目的に届く: `- 新規: なし` の数え違いと、`- 変える:` の行の書き漏れの見逃しは無くなる。`なし` 以外の語を書いた誤り（`- 新規: 無し` など）は今のまま数える
- 運用: なし（lint の判定を直すだけで、人や main が続けて行う作業は無い）
- 普通のやり方: なし（この plugin の spec の書式の中の決まりで、外の慣行は当たらない）
- 前提: 今の impact は `- 新規: なし` を `なし` というパスとして数え、ERROR を出さない
  - コマンド: `python3 -I -c '<impact に「- 新規: なし」「- 呼び出し元: なし」「- 同じ入力: なし」を渡す>'` → decl の paths が {'なし'}、ERROR は []
- 前提: classify は IMPACT_KINDS の順に当て、どれにも合わない行を読めない行として返す。読めない行は「影響範囲の行の形が読めない」ERROR になる
  - path: plugins/spec-autopilot/scripts/autopilot.py:350-353
- 前提: `- 変える:` も `- 新規:` も数えるパスが無ければ、_impact_gaps が `- 変える:` か `- 新規:` の行を書く ERROR を出す
  - path: plugins/spec-autopilot/scripts/autopilot.py:335-337
- 過去: Issue #359 を直す PR・spec は無かった（gh pr list --search 359 は #342 の PR 360 だけ、docs/specs の git grep は 0 件）。#342（PR 360）が `- 別の実装: なし` を受けたときに見つかった

## 作り方
IMPACT_KINDS の `新規` の行の正規表現の頭に、`なし` だけ（前後の空白とバッククォートを除く）の行を外す先読みを足す。外れた行はどの役にも当たらず、今の「影響範囲の行の形が読めない」ERROR になる。数えるパスも減るので、`- 変える:` が無い spec では今の書き漏れの ERROR も出る（docs/adr/2026-12-09-new-none-359.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | `新規` の正規表現に `なし` だけの行を外す先読みを足し、読めない行にする | 全部 |
| R2 | `なし` を数えなくなるので、今の _impact_gaps の書き漏れの ERROR が出る | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の git repo に既存の repo の spec を作り、「## 影響範囲」に `- 新規: なし` と `- 新規: ` + バッククォートで囲んだ `なし` を書いて `autopilot.py lint` を回す | base では exit 0 で `なし` が変えるファイルに数えられ、tip では両方の行に「影響範囲の行の形が読めない」ERROR が出て exit 1 |
| R2 | 手元で実物 | `- 変える:` の行を消し、`- 新規: なし` だけを書いて lint を回す | tip で `- 変える:` か `- 新規:` の行を書く ERROR が出る |

- 目的の確かめ: R1

## 制約
- 予算: 45 分
- 大きさ: M
- playbook: bug-fix
- 想定する脅威: lint の判定を変える。受ける形を 1 つ減らすだけで、止める側に寄る。事故（書き間違い）だけを想定する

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
