# 問いの種類を通すテストの値を QUESTION_KINDS から読む

- ADR: docs/adr/2026-12-05-kinds-from-source.md

## 目的
PR #338 の評価役は、問いの種類の値を 1 つずつ Stop hook が通すことを見るテストが、値を QUESTION_KINDS から読まずに文字で写していることを low として残した（PR 本文の「やっていないこと」）。人の発言「lowを修正して」を受けて、これを直す。直すと、QUESTION_KINDS に値を足したとき、足した値も Stop hook が通すことをこのテストが確かめる。

## 要件
- R1: QUESTION_KINDS の値を変えたとき、問いの種類の値を 1 つずつ Stop hook に通すテストは、変えた後の QUESTION_KINDS の値をすべて確かめる（値を文字で写さない）。

## 非目標
- Stop hook と問いの形の判定を変えること
- QUESTION_KINDS の値と、値を挙げた文書の写しを変えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/tests/test_question_shape.py:93-95（test_stop_accepts_each_of_the_three_kinds）
  - メモ: parametrize を QUESTION_KINDS から組み、名前から three を外す
- 呼び出し元: なし
- 手本: plugins/spec-autopilot/tests/test_goal_carried_lows.py:164-167
  - メモ: QUESTION_KINDS を stop.py から読んで文書の写しと突き合わせるテスト
- 同じ入力: QUESTION_KINDS
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_question_shape.py plugins/spec-autopilot/tests/test_goal_carried_lows.py -q -n auto

## 変えない挙動
- 問いの形の不足で押し返す文の値は QUESTION_KINDS から組む: plugins/spec-autopilot/tests/test_goal_carried_lows.py::test_stop_pushback_writes_the_question_kinds_from_stop_question_kinds

## 前提
- 目的に届く: PR #338 の本文の「やっていないこと」に書いた low をそのまま直す。QUESTION_KINDS の値を変えたときだけ表に出る抜けで、実際の run で観測した失敗ではない
- 運用: なし（テストの直しで、人の手順は増えない）
- 普通のやり方: なし（pytest の parametrize に、テストが確かめる側の値を渡す）
- 過去: PR #338 の本文の「やっていないこと」と評価役の low が出どころ。Issue の番号は無い
- 前提: テストは 3 つの値を parametrize に文字で写している
  - path: plugins/spec-autopilot/tests/test_question_shape.py:93-94

## 作り方
test_question_shape.py で hooks/stop.py の QUESTION_KINDS を読み、parametrize に渡す。テストの名前を test_stop_accepts_each_of_the_question_kinds にする。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | parametrize を QUESTION_KINDS から組む | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | QUESTION_KINDS に値を 1 つ足した stop.py でテストを集め、回す | base では足した値のテストが集まらず、tip では集まって、足した値でも問いを通すかを見る |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: S
- playbook: bug-fix

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境:
- QA の書き込み先:
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: なし
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
