# 問いの種類の数を文字で書かない

- ADR: docs/adr/2026-12-05-kinds-count.md

## 目的
PR #336 は、Stop hook の押し返しの文に書く問いの種類の値を QUESTION_KINDS から組むようにしたが、値の数の「3 つの種類」は文字のまま残し、評価役の low として PR 本文の「やっていないこと」に書いた。人の発言「lowを修正して」を受けて、これを直す。直すと、QUESTION_KINDS の値の数を変えても、押し返しの文と、同じ数を書いた写しが値の数と食い違わなくなる。

## 要件
- R1: QUESTION_KINDS の値の数を変えたとき、Stop hook が問いの形の不足で押し返す文は、元の数「3 つの種類」を書かない。
- R2: 問いの種類の値の数を文字で書いた写し（hooks/stop.py の docstring、hooks/session_start.py の ADVISE、commands/spec.md の問いの書き方の 7）は、数を書かずに、挙げた値を指す言い方にする。

## 非目標
- 問いの形の判定（question_demand が通す・止める）を変えること
- 問いの種類の値と、値を挙げた写しの文を変えること
- session_start.py の ADVISE の「(a)〜(c) の 3 つだけ」（人に問う範囲を (a)〜(c) で挙げた文）を変えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/hooks/stop.py:528-530（question_demand）
  - メモ: 同じ数を書いたモジュールの docstring（stop.py:13）も直す
- 変える: plugins/spec-autopilot/hooks/session_start.py:51-55（ADVISE）
- 変える: plugins/spec-autopilot/commands/spec.md（全体）
  - メモ: 直すのは 37 行の問いの書き方の 7 だけ
- 呼び出し元: plugins/spec-autopilot/hooks/stop.py:436
  - メモ: Stop hook の本体が question_demand を呼ぶ
- 手本: plugins/spec-autopilot/tests/test_goal_carried_lows.py:176-190
  - メモ: QUESTION_KINDS を差し替えて押し返しの文を見るテスト
- 同じ入力: QUESTION_KINDS
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_goal_carried_lows.py plugins/spec-autopilot/tests/test_question_shape.py plugins/spec-autopilot/tests/test_context_budget.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py -q -n auto

## 変えない挙動
- 問いの種類の 3 つの値は、それぞれ Stop hook が通す: plugins/spec-autopilot/tests/test_question_shape.py::test_stop_accepts_each_of_the_three_kinds
- 押し返しの文の値は QUESTION_KINDS から組む: plugins/spec-autopilot/tests/test_goal_carried_lows.py::test_stop_pushback_writes_the_question_kinds_from_stop_question_kinds

## 前提
- 目的に届く: PR #336 の本文の「やっていないこと」に書いた low をそのまま直す。QUESTION_KINDS の値の数を変えたときだけ表に出る食い違いで、実際の run で観測した失敗ではない
- 運用: なし（文の直しで、人の手順は増えない）
- 普通のやり方: なし（この plugin の中の文の直し）
- 過去: PR #336 の本文の「やっていないこと」と評価役の low が出どころ。Issue の番号は無い
- 前提: 押し返しの文は、値を QUESTION_KINDS から組み、数を「3 つの種類」と文字で書いている
  - path: plugins/spec-autopilot/hooks/stop.py:530
- 前提: 同じ数を文字で書いた写しが、stop.py の docstring、session_start.py の ADVISE、commands/spec.md の問いの書き方の 7 にある
  - path: plugins/spec-autopilot/hooks/stop.py:13、plugins/spec-autopilot/hooks/session_start.py:55、plugins/spec-autopilot/commands/spec.md:37

## 作り方
4 か所から値の数を外し、挙げた値を指す言い方（「どの種類にも当たらない」など）にする。押し返しの文は、QUESTION_KINDS を 4 つの値に差し替えたときに「3 つの種類」を書かないことをテストで見る。文書の写しは語を見るテストを足さない（repo の CLAUDE.md の規則）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 押し返しの文から「3 つの」を外す | 全部 |
| R2 | 3 つの写しから値の数を外す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | QUESTION_KINDS を 4 つの値に差し替えて、問いの形が足りない返事を Stop hook に通す | base では押し返しの文に「3 つの種類」があり、tip では無く、4 つの値は出る |
| R2 | 手元で実物 | tip の 3 つの写しを読み、値の数を書いた言い方が残っていないか、文の意味が変わっていないかを見る | 値の数を書いた言い方が無く、値の写しは R6 のテストを通る |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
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
