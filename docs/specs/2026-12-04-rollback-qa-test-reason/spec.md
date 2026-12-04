# 戻しの後の qa の断りを確かめる 2 本のテストが、断った理由まで確かめる

- ADR: docs/adr/2026-12-04-rollback-qa-test-reason.md

## 目的
`overnight.py qa` は、最後に終わったデプロイの待ちより前に書いた証拠を断る。`test_rollback.py` の 2 本のテストは、この断りを終了コードが 0 でないことだけで確かめている（Issue #323）。そのため、phase の断り・空のファイルの断り・捕まらない例外など、ほかの理由で 0 でなく終わっても通り、時刻の比べが壊れても気づけない。Issue #45 で同じ形の 1 本（test_overnight.py）を直したときに、評価役が見つけた。

できあがると、2 本は時刻の比べで断ったときだけ通り、比べが壊れれば落ちる。

## 要件
- R1: 戻した後のデプロイの待ちより前に書いた証拠で qa を回したとき（`test_rollback.py` の 1006 行目）と、待ちの記録に読めない行があり、記録のファイルの更新より前に書いた証拠で qa を回したとき（1034 行目）、2 本のテストは、終了コードが 1 で、標準エラーにデプロイの時刻の断りの文（「最後に終わったデプロイの待ち」）があることを確かめる。
- R2: `overnight.py qa` がデプロイの待ちより前の証拠を受けるように壊れたコードでは、2 本のテストが落ちる。

## 非目標
- `overnight.py qa` の判定や文を変えること（テストだけを直す）
- `test_rollback.py` の 56 行目（`--smoke` を省いたときの argparse の断り。時刻の断りとは別の種類）
- ほかのテストの確かめ方を洗い直すこと

## 影響範囲
- 変える: plugins/spec-autopilot/tests/test_rollback.py:986-1010（test_an_unreadable_await_row_still_lets_the_rollback_run_to_the_end）
- 変える: plugins/spec-autopilot/tests/test_rollback.py:1028-1036（test_with_an_unreadable_await_row_qa_takes_only_evidence_newer_than_the_record_file）
- 呼び出し元: なし
- 手本: plugins/spec-autopilot/tests/test_merge_qa.py:90（終了コードと断りの文を一緒に確かめる形）
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_rollback.py -q -n auto

## 変えない挙動
- 戻した後の qa と、読めない行のある待ちの記録の扱い: plugins/spec-autopilot/tests/test_rollback.py

## 前提
- 目的に届く: この 2 本が時刻の比べの壊れに気づくようになる。#45 で直した 1 本と合わせ、qa の時刻の断りを確かめるテストは全部が理由まで見る
- 運用: なし（テストだけの直しで、CI が回す）
- 普通のやり方: 断る理由が複数ある関数のテストは、終了コードに加えて断りの文で理由を確かめる（この repo の test_merge_qa.py の形）
- 過去: Issue #45 の PR #324 の評価役の指摘（low）から Issue #323 にした。gh pr list で、#323 を直す PR がほかに無いことを確かめた（当たったのは指摘の元の PR #324 だけ）
- 前提: qa が時刻の比べで断るときの文は「証拠のファイルが、最後に終わったデプロイの待ち（デプロイの起動が「なし」なら最後のマージ）より後に書かれていない。…」で、終了コードは 1。比べの時刻には、戻しの記録と、待ちの記録に読めない行があるときの記録のファイルの更新の時刻も入る
  - path: plugins/spec-autopilot/scripts/overnight.py:733-739
  - path: plugins/spec-autopilot/scripts/deploy.py:596-604
- 前提: #45 の 1 本（test_overnight.py の test_qa_refuses_evidence_from_before_the_deploy）は、PR #324 のマージで終了コード 1 と「最後に終わったデプロイの待ち」を確かめる形に直っている
  - path: plugins/spec-autopilot/tests/test_overnight.py:304
- 前提: 今の 2 本は終了コードが 0 でないことだけを確かめる
  - path: plugins/spec-autopilot/tests/test_rollback.py:1006
  - path: plugins/spec-autopilot/tests/test_rollback.py:1034

## 作り方
2 本とも `night(...)` の結果を受け、`r.returncode == 1 and "最後に終わったデプロイの待ち" in r.stderr` を確かめる（#45 の直しと同じ語。rolled-back の断りの文と分かれる）。R2 の変異は `cmd_qa` の時刻の比べ（overnight.py:737 の `f.stat().st_mtime <= max(deployed)`）を外すもの。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 2 本とも結果を受けて、終了コードと断りの文を確かめる | 全部 |
| R2 | 時刻の比べを外すと qa が 0 を返すので、R1 の assert が落ちる | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 直した後の 2 本を回す | 通る |
| R2 | 手元で実物 | `cmd_qa` の時刻の比べ（overnight.py:737）を外す変異を当てて 2 本を回し、変異を戻す | 2 本とも落ちる |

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
