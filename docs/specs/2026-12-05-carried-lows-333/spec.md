# PR #333 で持ち越した low 2 件を直す

- ADR: docs/adr/2026-12-05-carried-lows-333.md

## 目的
PR #333 は、評価役の low 2 件を PR 本文の「やっていないこと」に残してマージした。人の発言「lowを修正して」を受けて、その 2 件を直す。直すと、approve --goal が done になった親を承認したと言わなくなり、問いの種類の値の写しが Stop hook の押し返しの文でもずれなくなる。

## 要件
- R1: goal --satisfied がロックを持つ間に approve --goal を打ち、ロックの中で親が done になったとき、approve --goal は goal の記録を書き直さず、rc 1 で phase が discovery でないので承認しないと出す（done と satisfied_elsewhere は残る）。
- R2: Stop hook が問いの形の不足で押し返すとき、押し返しの文に書く問いの種類の値は hooks/stop.py の QUESTION_KINDS から組み、QUESTION_KINDS を変えると押し返しの文の値も変わる。

## 非目標
- approve --goal の、ロックの外での discovery の確かめと、人の発言の門・lint を変えること
- 問いの形の判定（question_demand が通す・止める）を変えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/goal.py:40-49（record）
- 変える: plugins/spec-autopilot/scripts/goal.py:121-133（approve）
- 変える: plugins/spec-autopilot/hooks/stop.py:528-530（question_demand）
- 変える: plugins/spec-autopilot/tests/test_goal_carried_lows.py:90-118（test_approve_goal_cli_waits_for_the_lock_of_the_spec_directory_and_keeps_the_done_the_lock_holder_wrote）
  - メモ: 今は rc 0 と goal.by の書き直しを見ている。R1 で rc 1 と書き直さないことを見る形に変える
- 変える: plugins/spec-autopilot/tests/test_goal_carried_lows.py:71-87（test_goal_record_waits_for_the_lock_of_the_spec_directory_and_keeps_what_the_lock_holder_wrote）
  - メモ: 今はロックの間に phase=done を書き、外れた後に goal が書かれることを見ている。done の期待は R1 のテストへ移し、ここはロックの間に別のキーを書いて、discovery のまま goal と別のキーが両方残ることを見る形に変える
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1099
  - メモ: approve --goal が goal.approve を呼ぶ
- 手本: plugins/spec-autopilot/scripts/goal.py:322-333
  - メモ: goal.cmd がロックの中で state.json を読み直して判定する
- 同じ入力: phase、QUESTION_KINDS
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_goal.py plugins/spec-autopilot/tests/test_goal_carried_lows.py plugins/spec-autopilot/tests/test_goal_satisfied.py plugins/spec-autopilot/tests/test_goal_stop.py plugins/spec-autopilot/tests/test_question_shape.py -q -n auto

## 変えない挙動
- 目的として承認した親は discovery のまま goal の記録を持つ: plugins/spec-autopilot/tests/test_goal.py::test_approve_goal_records_the_goal_and_keeps_discovery_for_a_large_spec
- 問いの種類の 3 つの値は、それぞれ Stop hook が通す: plugins/spec-autopilot/tests/test_question_shape.py::test_stop_accepts_each_of_the_three_kinds

## 前提
- 目的に届く: 2 件とも PR #333 の本文の「やっていないこと」に書いた中身をそのまま直す。R1 は 2 つのコマンドを同時に打ったときだけ起き、実際の run で観測した失敗ではない
- 運用: なし（approve --goal と Stop hook の中の直しで、人の手順は増えない）
- 普通のやり方: なし（この plugin の中の書き込みの順と文の組み立ての直し）
- 過去: PR #333 の本文の「やっていないこと」と評価役の low が出どころ（`gh pr view 333 --json body` で読んだ）。Issue の番号は無い
- 前提: approve --goal は phase=discovery の確かめをロックの外で行い、record はロックの中で phase を見ずに goal を書く
  - path: plugins/spec-autopilot/scripts/goal.py:121-133、plugins/spec-autopilot/scripts/goal.py:40-49
- 前提: 押し返しの文は、問いの種類の 3 つの値を文字で書いている
  - path: plugins/spec-autopilot/hooks/stop.py:530、plugins/spec-autopilot/hooks/stop.py:499（QUESTION_KINDS）
- 前提: 今のテストは、ロックの間に打った approve --goal が rc 0 で goal を書き直すことを見ている
  - path: plugins/spec-autopilot/tests/test_goal_carried_lows.py:90-118

## 作り方
record をロックの中で phase を読み直す形にし、discovery でなければ書かずに知らせ、approve はそれを受けて rc 1 で断る（文はロックの外の確かめと同じ「--goal は壁打ち中（discovery）の spec だけ受ける」）。押し返しの文は "・".join(QUESTION_KINDS) で組む。今のテストの期待を R1 に合わせ、押し返しの文が QUESTION_KINDS に従うことを見るテストを足す。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | record がロックの中で phase を読み直し、discovery でなければ書かず、approve が rc 1 で断る | 全部 |
| R2 | 押し返しの文の値を "・".join(QUESTION_KINDS) で組む | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 別のプロセスが spec のディレクトリのロックを持つ間に approve --goal の CLI を打ち、ロックの中で done と satisfied_elsewhere を書いて外す | base では rc 0 で goal を書き直し、tip では rc 1 で書き直さず、done と satisfied_elsewhere が残る |
| R2 | 手元で実物 | QUESTION_KINDS を差し替えて、問いの形が足りない返事を Stop hook に通す | 押し返しの文の値が差し替えた値になる |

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
