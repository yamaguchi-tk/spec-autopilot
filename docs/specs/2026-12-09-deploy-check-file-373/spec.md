# デプロイの確かめの lint で、workflow のファイル名を受け、2 つ以上のファイルに当たる表示名を止める

- ADR: docs/adr/2026-12-09-deploy-check-file-373.md

## 目的
人の発言（順に）:「Issueを順次対応して」「直す中身が決まっているものはHITL不要で順次マージして良い」。直す Issue は #373 と #374（本文の写し: docs/specs/2026-12-09-deploy-check-file-373/evidence/issue-373.md・issue-374.md）。#374 は、2 つを合わせて閉じられると書いている。

観測した事実: PR 390 の後、await --kind deploy は、`.yml`/`.yaml` で終わる名前を workflow の ID で照らす。ところが承認の lint はファイル名を ERROR にして表示名（`name:` の値）へ誘導し、表示名で書くと、表示名の同じ別のファイルの run も await が成功に数える。

できあがったら、spec にファイル名を書けば 1 つの workflow の run だけを待ち、1 つに決まらない表示名は承認の前に止まる。

## 要件
- R1: spec の repo の `.github/workflows` に `<file>`（`.yml`/`.yaml`）があり、`- デプロイの確かめ:` に `<file>` か `.github/workflows/<file>` を書いたとき、`autopilot.py lint` はその名前を ERROR にしない。
- R2: `- デプロイの確かめ:` の名前が `.github/workflows` の 2 つ以上のファイルの `name:` の値と同じとき、`autopilot.py lint` は、その名前と当たったファイル名を挙げ、ファイル名で書くよう案内する ERROR を出す。
- R3: `- デプロイの確かめ:` の名前が、`.yml`/`.yaml` で終わり `.github/workflows` のどのファイル名・パスにも当たらないとき、`autopilot.py lint` は、同じ値の `name:` を持つ workflow があっても ERROR を出す（await はその名前をファイルとして照らし、1 つに決められない）。
- R4: `- デプロイの確かめ:` の名前が、どのファイル名・パスにも `name:` の値にも当たらないとき、`autopilot.py lint` は今までどおり ERROR を出し、その文は「await は gh の workflowName で照らす」と言わない。名前がファイル名の拡張子を除いた形と同じなら、そのファイル名を案内する。

## 非目標
- await（overnight.py の poll・workflow_ids）の照合を変えること
- 承認の後に workflow のファイルが増えて表示名が重なったときに、await で止めること
- 1 つのファイルにだけ当たる表示名を止めること
- 版数を上げること（ほかの直しと合わせて、最後に版数だけの PR で上げる）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/deploy.py:87-112（workflow_names、deploy_check_lint）
  - メモ: 表示名ごとに当たるファイルを持ち、ファイル名とパスを受け、2 つ以上のファイルに当たる表示名を ERROR にする。`.yml`/`.yaml` で終わる名前はファイル名・パスとしてだけ照らす。103-104 行の docstring の「await --kind deploy は gh の workflowName で照らし」も直す
- 変える: plugins/spec-autopilot/tests/test_deploy_equivalence.py（全体）
  - メモ: 前の実装の出力を固定した EXPECTED の workflow_file_name_given・workflow_names_mixed・workflow_name_missing の期待値を、新しい判定と文に直す（workflow_names_mixed の幹 `d` は ERROR のままで、案内がファイル名 `d.yml` に変わる）
- 変える: plugins/spec-autopilot/tests/test_overnight.py:180-187（test_lint_rejects_a_deploy_check_that_names_the_workflow_file）
  - メモ: このテストの入力は幹 `lambda-deploy`（拡張子なし）で、R4 でも ERROR のまま。コメント「ファイル名を書くと await が照合できず」と、186 行の assert の案内（`lambda deploy`）をファイル名（`lambda-deploy.yaml`）に直す。ファイル名とパスを受けるテストは別に足す
- 変える: plugins/spec-autopilot/scripts/overnight.py:140-142（WORKFLOW_FILE）
  - メモ: コメントだけを直す。141 行の「やらないこと: lint（deploy.py の deploy_check_lint）の判定は変えない」は PR 390 の範囲の記録で、この spec の後は事実と合わない。照合（poll・workflow_ids）は変えない
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:581
  - メモ: lint・approve の scope_lint の呼び出し。deploy.py の _full_errors（154 行）が deploy_check_lint を呼ぶ
- 別の実装: plugins/spec-autopilot/scripts/overnight.py:142-179
  - メモ: 同じ `- デプロイの確かめ:` の行を読み、`.yml`/`.yaml` で終わる名前をファイル名として ID で照らす。R1 が受ける形（`<file>` と `.github/workflows/<file>`）は、この判定が受ける形の中に入る。照合は変えない
- 同じ入力: なし
- 手本: plugins/spec-autopilot/tests/test_overnight.py:171-195
  - メモ: workflows(repo, …) で workflow のファイルを置き、lint を回すテストの形を借りる
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_deploy_equivalence.py plugins/spec-autopilot/tests/test_deploy_failure.py plugins/spec-autopilot/tests/test_merge_qa.py plugins/spec-autopilot/tests/test_rollback.py -q -n auto

## 変えない挙動
- 1 つのファイルにだけ当たる表示名は lint を通る: plugins/spec-autopilot/tests/test_overnight.py::test_lint_accepts_a_deploy_check_that_names_the_workflow
- どの workflow にも当たらない名前は ERROR にする: plugins/spec-autopilot/tests/test_overnight.py::test_lint_rejects_a_deploy_check_that_names_no_workflow
- await はファイル名を ID で照らし、表示名を workflowName で照らす: plugins/spec-autopilot/tests/test_overnight.py::test_await_deploy_matches_the_workflow_by_its_name_or_its_file

## 前提
- 目的に届く: 承認の前にファイル名で書けば、await は 1 つの workflow の run だけを待つ。承認の後に workflow のファイルが増えて表示名が重なった spec は、今までどおり両方の run を数える
- 運用: なし（lint の判定を直すだけで、人や main が続けて行う作業は無い）
- 普通のやり方: なし（この plugin の spec の書式の中の決まりで、外の慣行は当たらない）
- 前提: 今の lint は、表示名が 2 つのファイルに当たっても通し、ファイル名とパスを ERROR にする
  - コマンド: `python3 -I -c '<.github/workflows に name: apply の apply-stg.yaml・apply-prd.yaml を置き、deploy.deploy_check_lint に「- デプロイの確かめ: <名前>」を渡す>'` → `apply` は []、`apply-stg.yaml` と `.github/workflows/apply-stg.yaml` は「workflow の名前に無い（await は gh の workflowName〔`name:` の値〕で照らす）」の ERROR
- 前提: await は `.yml`/`.yaml` で終わる名前を gh workflow list のパスの末尾で 1 つの workflow に決めて ID で照らし、ほかの名前は workflowName で照らす
  - path: plugins/spec-autopilot/scripts/overnight.py:145-180
- 前提: lint が `- デプロイの確かめ:` の名前を照らすのは、範囲が「マージ・デプロイ・QA まで」で、spec の repo の root に `.github/workflows` があるときだけ
  - path: plugins/spec-autopilot/scripts/deploy.py:157-171（_scope_needs は範囲が PR・マージまでなら早く返し、名前を照らす _full_errors を呼ばない）
  - path: plugins/spec-autopilot/scripts/deploy.py:87-108（workflow_names は .github/workflows が無ければ None で、照らさない）
- 前提: tests/test_deploy_equivalence.py は、複雑度を下げる前の実装の出力を EXPECTED に固定し、scope_lint の戻り値と完全一致で比べる
  - path: plugins/spec-autopilot/tests/test_deploy_equivalence.py:1-2
- 過去: #373・#374 を直す PR・spec は無かった（gh pr list --search は PR 232・390 だけで、どちらも直していない。docs/specs の git grep は 0 件）。PR 390 が await のファイル名の照合を入れたときに、lint の判定は範囲の外にした（overnight.py:141 の「やらないこと」）

## 作り方
workflow_names が、表示名ごとに当たるファイル名の一覧と、受けるファイル名・パス（`<file>` と `.github/workflows/<file>`）を返す形にする。deploy_check_lint は、名前がファイル名・パスなら通し、`.yml`/`.yaml` で終わるのにファイル名・パスに無ければ止め（await はファイルとして照らすため）、表示名なら当たるファイルが 1 つのときだけ通し、2 つ以上なら当たったファイル名を挙げてファイル名で書くよう案内する ERROR を返す。どれにも当たらない名前は ERROR にし、文から「await は gh の workflowName で照らす」を外し、拡張子を除いた形が一致するファイルがあればそのファイル名を案内する（docs/adr/2026-12-09-deploy-check-file-373.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | workflow_names がファイル名とパスの集合を返し、deploy_check_lint がその集合の名前を通す | 全部 |
| R2 | 表示名ごとのファイルの一覧で 2 つ以上なら、名前とファイル名を挙げる ERROR を返す | 全部 |
| R3 | `.yml`/`.yaml` で終わる名前は表示名の集合と比べず、ファイル名・パスに無ければ ERROR にする | 全部 |
| R4 | どれにも当たらない名前の ERROR の文を直し、拡張子を除いた形が一致するファイル名を案内する | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 範囲が「マージ・デプロイ・QA まで」の spec で、一時の git repo に `.github/workflows/apply-stg.yaml`（`name: apply`）を置き、spec の `- デプロイの確かめ:` に `apply-stg.yaml` と `.github/workflows/apply-stg.yaml` を書いて `autopilot.py lint` を回す | base では「workflow の名前に無い」の ERROR が出て、tip では出ない |
| R2 | 手元で実物 | 同じ範囲の spec で、同じ repo に `apply-prd.yaml`（`name: apply`）を足し、`- デプロイの確かめ: apply` で lint を回す | base では通り、tip では `apply` と 2 つのファイル名を挙げる ERROR が出て exit 1 |
| R3 | 手元で実物 | 同じ範囲の spec で、`name: deploy.yml` を持つ x.yaml を置き、`- デプロイの確かめ: deploy.yml` で lint を回す | base では通り、tip では ERROR が出て exit 1 |
| R4 | 手元で実物 | 同じ範囲の spec で、`- デプロイの確かめ:` に `nope` と `apply-stg`（拡張子なし）を書いて lint を回す | tip で両方に ERROR が出て、文に「workflowName で照らす」が無く、`apply-stg` には `apply-stg.yaml` の案内が付く |

- 目的の確かめ: R2

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: bug-fix
- 想定する脅威: lint の判定を変える。受ける形（ファイル名・パス）を足し、止める形（2 つ以上のファイルに当たる表示名）を足す。事故（書き間違い・表示名の重なり）だけを想定し、spec は人か相談役が承認したものとする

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
