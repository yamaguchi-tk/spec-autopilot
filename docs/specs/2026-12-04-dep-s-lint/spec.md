# 依る spec のある S の spec を、lint も approve と同じく断る

- ADR: docs/adr/2026-12-04-dep-s-lint.md

## 目的
まとめて承認（`approve --queue`）で、前の spec のブランチの上に積む spec（「## 制約」に `- 依る spec:` の行がある spec）を大きさ S で書くと、`lint --queue` は通り、人が承認した後の `approve --queue` が「承認の時点で S の試作を作れない」で断る。lint が通した spec を人に示して承認をもらっても、その承認はむだになり、人の返事が 1 往復増える（Issue #246）。

できあがると、`lint` の時点で同じ ERROR が出るので、人に示す前に大きさを M 以上に直せる。

Issue #246 は、試作の無い S の spec を全部 `lint --queue` で ERROR にする案を書いている。しかし依る spec の無い S の spec は、まとめて承認でも承認の前に試作を作れる（作れないのは依る spec のある spec だけ）。依る spec の無い S の spec で lint が NOTE・approve が ERROR になるのは、`--queue` の無い承認と同じ「試作を作ったら lint を回し直す」流れなので、今のまま残す。

## 要件
- R1: 「## 制約」に `- 依る spec:` と `- 大きさ: S` を書いた discovery の spec に `autopilot.py lint <dir> --queue` を回したとき、lint は ERROR「依る spec のある spec は、承認の時点で S の試作を作れない。大きさを M 以上にする」を出し、終了コード 1 を返す。
- R2: 「## 制約」に `- 依る spec:` と `- 大きさ: M` を書いた discovery の spec に `autopilot.py lint <dir> --queue` を回したとき、lint は R1 の ERROR を出さない。

## 非目標
- 依る spec の無い S の spec の lint（試作の差分が無ければ NOTE で通る。今のまま）
- approve --queue の判定と文（今のまま。同じ検査を lint と共有するだけ）
- `--goal` の lint（依る spec のある spec はもう断る。今のまま）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:577-608（lint）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1008-1022（queue_lint）
  - メモ: 依る spec の S の検査を queue_lint から lint へ移す（queue_lint は lint を呼ぶので、approve --queue の判定は変わらない）
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:965
  - メモ: cmd_lint が lint を呼ぶ
- 呼び出し元: plugins/spec-autopilot/scripts/lineup.py:175
  - メモ: 着手のときの lint の当て直し
- 呼び出し元: plugins/spec-autopilot/scripts/light.py:59
  - メモ: 軽量フローの承認
- 変える: plugins/spec-autopilot/tests/test_lineup.py:138-144（test_queue_refuses_a_small_spec_that_depends_on_another）
  - メモ: 手本の test_queue_refuses_a_small_spec_that_depends_on_another の隣に、lint --queue の R1・R2 のテストを足す
- 変える: plugins/spec-autopilot/tests/test_autopilot_equivalence.py:66（after_spec_declared）
- 変える: plugins/spec-autopilot/tests/test_autopilot_equivalence.py:91-97（test_lint_with_an_after_spec_reads_the_phase_the_same）
  - メモ: 前の版の写し（autopilot_before.py）と lint を突き合わせる入力が、大きさ S のまま依る spec の行を足しているので、R1 の ERROR で食い違う。入力の大きさを M にする（写しは変えない。突き合わせるのは複雑度を下げた直しの同値で、R1 の挙動ではない）
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_goal.py plugins/spec-autopilot/tests/test_autopilot_equivalence.py -q -n auto

## 変えない挙動
- approve --queue は依る spec のある S の spec を断る: plugins/spec-autopilot/tests/test_lineup.py::test_queue_refuses_a_small_spec_that_depends_on_another
- lint --queue は前に並ぶ spec の予算を足して夜の NOTE を出す: plugins/spec-autopilot/tests/test_lineup.py::test_lint_queue_gives_the_night_notes_when_the_specs_ahead_push_the_end_past_an_hour
- lint --goal は依る spec のある spec を approve --goal と同じく断る: plugins/spec-autopilot/tests/test_goal.py::test_lint_goal_errors_for_a_dependent_spec_like_approve_and_passes_once_the_line_is_removed
- 依る spec のある M の spec は、着手のときに依る spec の先端へ載せ替えて始まる: plugins/spec-autopilot/tests/test_lineup.py::test_next_starts_a_dependent_spec_on_top_of_its_dependency

## 前提
- 目的に届く: 依る spec のある S の spec は、人に示す前の lint で止まる。依る spec の無い S の spec は、今と同じく試作を作ってから lint を回し直す
- 運用: /autopilot の main が、まとめて承認の spec を人に示す前に `autopilot.py lint <dir> --queue` を回す
  - path: plugins/spec-autopilot/references/stages/b-agree.md:14
- 普通のやり方: なし（この plugin の固有の検査）
- 過去: gh pr list と git grep で、#246 を直す PR・spec がほかに無いことを確かめた（0 件）
- 前提: 依る spec の S の ERROR は queue_lint だけが足し、lint --queue の CLI が呼ぶ lint は足さない
  - path: plugins/spec-autopilot/scripts/autopilot.py:1008-1022
  - path: plugins/spec-autopilot/scripts/autopilot.py:958-978
- 前提: 依る spec のある spec は、承認の時点で試作を作れない（前の spec の変更がまだ載っていない木に書くことになる）
  - path: plugins/spec-autopilot/references/stages/prepare-a.md:43
- 前提: origin/main で、依る spec のある S の spec は lint --queue を通り、approve --queue で断られる
  - コマンド: `一時のテスト（test_lineup の spec・queue で a を承認し、b を after=a・size=S で作って lint --queue と approve --queue を回す）` → lint は rc 0「lint: OK」、approve は rc 1「ERROR: 依る spec のある spec は、承認の時点で S の試作を作れない。大きさを M 以上にする」

## 作り方
queue_lint にある「依る spec のある S は断る」の検査を lint へ移す。lint は、spec が初回の合意（phase が discovery・queued）で、「## 制約」に `- 依る spec:` の行があり、申告の大きさが S なら、同じ文の ERROR を足す。queue_lint は lint を呼ぶので、approve --queue は同じ ERROR を 1 回だけ出す。検査を 1 か所にまとめ、lint と approve のずれを無くす（docs/adr/2026-12-04-dep-s-lint.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | lint が、初回の合意の依る spec のある S に ERROR を足す | 全部 |
| R2 | 大きさが S のときだけ足す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の repo で a を承認し、b を `- 依る spec: a`・`- 大きさ: S` で作って `autopilot.py lint <b> --queue` と `approve <b> --queue` を回す | base で lint が rc 0、tip で lint が rc 1 で R1 の文を出す。approve は base・tip とも rc 1 で、tip でも文は 1 回だけ |
| R2 | 手元で実物 | 同じ repo で b を `- 大きさ: M` にして `autopilot.py lint <b> --queue` を回す | base・tip とも R1 の文が出ない |

- 目的の確かめ: R1

## 制約
- 予算: 90 分
- 大きさ: M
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
