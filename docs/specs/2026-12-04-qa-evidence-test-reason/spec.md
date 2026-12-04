# デプロイより前の証拠を断るテストが、断った理由まで確かめる

- ADR: docs/adr/2026-12-04-qa-evidence-test-reason.md

## 目的
`overnight.py qa` は、デプロイの成功より前に書いた証拠のファイルを断る。これを確かめるテスト `test_qa_refuses_evidence_from_before_the_deploy` は、終了コードが 0 でないことだけを見ている（Issue #45）。そのため、phase の断り・空のファイルの断り・捕まらない例外など、ほかの理由で 0 でなく終わっても通り、時刻の比べ（`cmd_qa` の `f.stat().st_mtime <= max(deployed)`）が壊れても気づけない。

できあがると、このテストは時刻の比べで断ったときだけ通り、比べが壊れれば落ちる。デプロイの起動「なし」の側のテスト（test_merge_qa.py）と同じ確かめ方にそろう。

## 要件
- R1: デプロイの成功より前に書いた証拠で `overnight.py qa` を回したとき、`test_qa_refuses_evidence_from_before_the_deploy` は、終了コードが 1 で、標準エラーにデプロイの時刻の断りの文（「最後に終わったデプロイの待ち」）があることを確かめる。
- R2: `overnight.py qa` がデプロイより前の証拠を受けるように壊れたコードでは、`test_qa_refuses_evidence_from_before_the_deploy` が落ちる。

## 非目標
- `overnight.py qa` の判定や文を変えること（テストだけを直す）
- ほかのテストの確かめ方を洗い直すこと（観測した失敗はこの 1 本）

## 影響範囲
- 変える: plugins/spec-autopilot/tests/test_overnight.py:293-303（test_qa_refuses_evidence_from_before_the_deploy）
- 呼び出し元: なし
- 手本: plugins/spec-autopilot/tests/test_merge_qa.py:90（終了コードと断りの文を一緒に確かめる形）
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_overnight.py -q -n auto

## 変えない挙動
- デプロイの起動「なし」の spec で、マージより前の証拠を断る: plugins/spec-autopilot/tests/test_merge_qa.py

## 前提
- 目的に届く: この 1 本のテストが時刻の比べの壊れに気づくようになる。ほかのテストが終了コードだけで確かめている箇所は残る
- 運用: なし（テストだけの直しで、CI が回す）
- 普通のやり方: 断る理由が複数ある関数のテストは、終了コードに加えて断りの文で理由を確かめる（この repo の test_merge_qa.py の形）
- 過去: デプロイの起動「なし」を足した PR の独立レビューで見つけた（Issue #45）。gh pr list と git grep で、#45 を直す PR・spec がほかに無いことを確かめた（当たったのは関係の無い PR #164 と #46）
- 前提: qa が時刻の比べで断るときの文は「証拠のファイルが、最後に終わったデプロイの待ち（デプロイの起動が「なし」なら最後のマージ）より後に書かれていない。…」で、終了コードは 1（sys.exit に文を渡す）。`fresh_evidence_mtime` は rolled-back だけが呼ぶ別の比べ
  - path: plugins/spec-autopilot/scripts/overnight.py:737-739
  - path: plugins/spec-autopilot/scripts/overnight.py:765
- 前提: 今のテストは終了コードが 0 でないことだけを確かめる
  - path: plugins/spec-autopilot/tests/test_overnight.py:303

## 作り方
`night(...)` の結果を受け、`r.returncode == 1 and "最後に終わったデプロイの待ち" in r.stderr` を確かめる（test_merge_qa.py:90 と同じ形。文は qa の断りだけに当たる語を選び、rolled-back の文〔「最後のマージ・デプロイ・smoke の fail」〕と分ける）。R2 の変異は `cmd_qa` の時刻の比べ（overnight.py:737 の `f.stat().st_mtime <= max(deployed)`）を外すもの。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 結果を受けて、終了コードと断りの文を確かめる | 全部 |
| R2 | 時刻の比べを外すと終了コードが 1 でなくなるか文が出ないので、R1 の assert が落ちる | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 直した後のテストを回す | 通る |
| R2 | 手元で実物 | `cmd_qa` の時刻の比べ（overnight.py:737）を外す変異を当てて、直す前と後のテストを回し、変異を戻す | 直した後のテストは変異で落ちる |

- 目的の確かめ: R2

## 制約
- 予算: 30 分
- 大きさ: S
- playbook: bug-fix

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時の git repo
- QA の書き込み先: なし
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
