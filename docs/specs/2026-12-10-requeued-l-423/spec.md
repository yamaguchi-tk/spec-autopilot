# block の後に承認し直して queue に入れた spec を、着手の lint で初回の合意として止めない

- ADR: docs/adr/2026-12-10-requeued-l-423.md

## 目的
block の後に `approve --queue` で承認し直した spec は、承認の lint では phase が blocked なので初回の合意に数えず、申告 L でも止まらない。ところが queue に入ると phase が queued になり、`lineup.py next` の着手の lint は初回の合意として「大きさ L の spec は 1 本のまま合意しない」で block にする（Issue #423）。#208 の数え直しで、12/05〜12/10 の着手の時点の lint の block 6 件のうち 1 件がこの形で、止めた spec は約 1 時間後に done になった。

できあがると、承認し直して queue に入れた spec は、承認のときと同じく初回の合意として扱われずに着手する。

## 要件
- R1: block の後に承認し直して queue に入った spec（`approve --queue` か、ほかの spec が自走中で `approve` が queue に入れたもの）を `lineup.py next` で着手するとき、申告が L でも、lineup.py は「大きさ L の spec は 1 本のまま合意しない」で block にせずに着手する（phase が building になる）。
- R2: 壁打ち中（discovery）から `approve --queue` で queue に入れた spec を `autopilot.py lint` か `lineup.py next` にかけるとき、申告が L なら今までどおり「大きさ L の spec は 1 本のまま合意しない」の ERROR を出す（着手では block にする）。

## 非目標
- 承認の時点の lint の判定（承認し直しの phase は blocked で、今のまま初回の合意に数えない）
- 申告 L を初回の合意で止める規則そのもの
- 着手の時点の lint のほかの ERROR（依る spec の先端との照合は #208 の 2 で NOTE にした）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:601（lint）
  - メモ: first_agreement を、phase が discovery か、phase が queued で `queued_from`（無ければ discovery）が discovery のときだけ真にする。1 行のまま直す
- 呼び出し元: plugins/spec-autopilot/scripts/lineup.py:175
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:977
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1026-1027
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1092
- 呼び出し元: plugins/spec-autopilot/scripts/light.py:60
- 別の実装: plugins/spec-autopilot/scripts/lineup.py:47
  - メモ: 同じく `queued_from`（無ければ discovery）で承認し直しを見分ける
- 別の実装: plugins/spec-autopilot/scripts/lineup.py:182
- 手本: plugins/spec-autopilot/tests/test_goal.py:95-103
- 同じ入力: queued_from、phase
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_goal.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_consent_adr.py plugins/spec-autopilot/tests/test_size.py -q -n auto

## 変えない挙動
- queued の spec（壁打ちから queue に入れたもの）の L の ERROR は --goal を案内しない: plugins/spec-autopilot/tests/test_goal.py::test_lint_l_error_does_not_name_the_goal_approval_for_a_queued_spec
- 承認の後に ADR の本文の段の行が欠けた queued の spec は、着手のときに block になる: plugins/spec-autopilot/tests/test_consent_adr.py::test_a_queued_spec_whose_adr_lacks_the_lines_is_blocked_at_start

## 前提
- 目的に届く: 12/05〜12/10 の着手の時点の lint の block のうち、承認し直した spec の申告 L の 1 件は止まらなくなる
- 運用: /autopilot の main が、block の後に `approve --queue --by-advisor` で承認し直し、`lineup.py next` で着手する
  - path: plugins/spec-autopilot/scripts/lineup.py:170-185
- 普通のやり方: なし（この plugin の固有の検査）
- 過去: Issue #423 に、承認し直しの phase は blocked なので承認の lint は L で止めず、queue に入ると phase が queued になって着手の lint が止める、と書いた。#208 の 2 の spec（2026-12-10-start-lint-208）は、この件を非目標にした
- 前提: approve --queue は、queue に入れる前の phase を `queued_from` に残す
  - path: plugins/spec-autopilot/scripts/autopilot.py:1037
- 前提: lint は phase が discovery か queued のときを初回の合意とみなし、初回の合意でだけ申告 L を止める
  - path: plugins/spec-autopilot/scripts/autopilot.py:601
  - path: plugins/spec-autopilot/scripts/autopilot.py:560
- 前提: 着手の begin は `queued_from` を読んで承認し直しを見分ける
  - path: plugins/spec-autopilot/scripts/lineup.py:47
  - path: plugins/spec-autopilot/scripts/lineup.py:182

## 作り方
lint の first_agreement を、phase が discovery のとき、または phase が queued で `queued_from`（無ければ discovery）が discovery のときだけ真にする。承認し直して queue に入れた spec は、承認のとき（phase が blocked）と同じく初回の合意に数えない（docs/adr/2026-12-10-requeued-l-423.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | first_agreement が `queued_from` を見る | 全部 |
| R2 | `queued_from` が discovery か無いときは今のまま | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の既存の repo で、申告 L・変えるファイル 6 つの spec の state.json を blocked にし、`approve --queue` で承認し直して `lineup.py next` を回す | base では blocked で理由に「大きさ L の spec は 1 本のまま合意しない」。tip では building |
| R2 | 手元で実物 | 同じ spec を discovery から `approve --queue` に通した形（queued_from が discovery）で `autopilot.py lint` を回す | base・tip とも ERROR に「大きさ L の spec は 1 本のまま合意しない」がある |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- 想定する脅威: 事故だけ。承認し直した spec では、着手の lint の初回の合意の検査（申告 L・合意の ADR の段の行・依る spec の S）を回さなくなる。どれも承認し直しの承認の lint でも回していない
- playbook: feature

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時の git repo
- QA の書き込み先:
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
