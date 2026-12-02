# 承認の要約（approved_by）から手元のパスを伏せる（#254）

- ADR: docs/adr/2026-12-02-mask-approved-by.md

## 目的
人の発言:「#254 も直して」。

#250 の直しで、state.json に CLI の引数の自由文を書く入口は手元のパスを伏せるようになったが、承認の要約（`approved_by`）だけは伏せずに書く。state.json は、利用する repo では git が追ったままなら commit されうる。できあがったら、承認の要約に repo の root・git の dir・ホームの下のパスが入っても、state.json には `<repo>`・`<git-dir>`・`~` に替えた文が残る。承認者の見分け（人・相談役・軽量フロー）は今までどおり。

## 要件
- R1: `CLI approve` の `--by` に repo の root かホームの下の絶対パスを含む文を渡したとき、state.json の `approved_by` は、そのパスを `<repo>`・`~` に替えた文になる。`--queue` で承認したときの `approved_by` と、`--goal` で承認したときの `goal` の `by` も同じく替えた文になる。
- R2: `CLI approve --by-advisor` に repo の下の絶対パスを含む `--by` を渡したとき、state.json の `approved_by` は相談役の印で始まり、印の後ろの文はパスを `<repo>` に替えた文になる。`autopilot.py status` の承認者の行は今までどおり相談役と出る。
- R3: `light.py approve` の `--source` に repo の root かホームの下の絶対パスを含む文を渡したとき、state.json の `approved_by` は今までどおり軽量フローの印（M では相談役の印と軽量フローの印）で始まり、印の後ろの文はパスを `<repo>`・`~` に替えた文になる。

## 非目標
- state.json に書くほかの欄を伏せること
- repo・ホーム・git の dir の外の絶対パス（/tmp・/var/folders の下など）を伏せること
- 前から state.json にある伏せていない `approved_by` を書き直すこと
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1080-1108（cmd_approve）
  - メモ: 1101 の `by` を作る所で `a.by` を伏せる。begin・enqueue・goal.approve はこの `by` を書く
- 変える: plugins/spec-autopilot/scripts/light.py:50-88（cmd_approve）
  - メモ: 81 の `by` を作る所で `a.source` を伏せる
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1487
- 呼び出し元: plugins/spec-autopilot/scripts/light.py:98
- 手本: plugins/spec-autopilot/scripts/autopilot.py:1172（cmd_block の stages.masked）
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_goal.py plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_mask_state_paths.py -q -n auto

## 変えない挙動
- 承認者の行が approved_by の頭の印で人・相談役・軽量フローを見分ける: plugins/spec-autopilot/tests/test_autopilot.py::test_status_shows_the_approver_kind_right_after_the_phase_line
- 相談役の承認し直しで軽量フローの印が残る: plugins/spec-autopilot/tests/test_light.py::test_light_block_reapproved_by_advisor_keeps_the_light_mark
- パスを含まない要約はそのまま書く: plugins/spec-autopilot/tests/test_autopilot.py
- テストの全量: plugins/spec-autopilot/tests/

## 前提
- 目的に届く: 伏せるのは repo の root・git の dir・ホームの下だけ。/tmp などのパスは残る（非目標）
- 運用: main が /autopilot の手順で approve・light.py approve を打つ。人の手順は変わらない
  - path: plugins/spec-autopilot/commands/autopilot.md:86（approve の手順）
- 普通のやり方: 記録に残す前に、利用者の環境のパスを置き換える（stages.masked がこの repo の既存のやり方）
  - メモ: plugins/spec-autopilot/scripts/stages.py:76
- 過去: #250 の直し（PR 253）で block・wait・fail・qa・rolled-back・park・merged --rollback を伏せ、その評価役が approved_by を low で残した（#254）。gh pr list --state all --search "254" は 0 件、docs/specs の git grep も 0 件だった
  - メモ: https://github.com/yamaguchi-tk/spec-autopilot/issues/254
- 前提: `CLI approve` は `--by` の文を伏せずに `by` にし、begin・enqueue・goal.approve がその `by` を書く
  - path: plugins/spec-autopilot/scripts/autopilot.py:1101、plugins/spec-autopilot/scripts/autopilot.py:1036、plugins/spec-autopilot/scripts/building.py:49、plugins/spec-autopilot/scripts/goal.py:35
- 前提: `light.py approve` は `--source` の文を伏せずに印の後ろに付ける
  - path: plugins/spec-autopilot/scripts/light.py:81
- 前提: 承認者の見分けは approved_by の頭の印だけを見る
  - path: plugins/spec-autopilot/scripts/state.py:11-16
- 前提: `lineup.py next` は queued の spec の approved_by を state.json から読んで begin に渡す
  - path: plugins/spec-autopilot/scripts/lineup.py:171

## 作り方
この spec の ADR のとおり、2 つの cmd_approve で、渡された要約を `stages.masked(d, …)` で伏せてから印を前に付けて `by` を作る。

- R1: autopilot.py の cmd_approve で `a.by` を伏せる。begin・enqueue・goal.approve は伏せた `by` を書く
- R2: 相談役の印は伏せた文の前に付けるので、頭の印は変わらない
- R3: light.py の cmd_approve で `a.source` を伏せてから、軽量フローの印（M では相談役の印も）を前に付ける

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | cmd_approve が a.by を stages.masked で伏せてから by を作る | 全部 |
| R2 | 相談役の印を伏せた文の前に付ける | 全部 |
| R3 | light.py の cmd_approve が a.source を伏せてから印を前に付ける | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の repo で、repo の下とホームの下の絶対パスを含む `--by` を渡して approve・approve --queue・approve --goal を回すテスト | base で落ち、tip で通る。approved_by と goal の by に repo とホームの絶対パスが無く、`<repo>`・`~` がある |
| R2 | 手元で実物 | block した spec を、repo の下の絶対パスを含む `--by` で approve --by-advisor し直すテスト | base で落ち、tip で通る。approved_by が相談役の印で始まり、repo の絶対パスが無く、status の承認者の行が相談役 |
| R3 | 手元で実物 | 一時の repo で、repo の下とホームの下の絶対パスを含む `--source` を渡して light.py approve を回すテスト | base で落ち、tip で通る。approved_by が軽量フローの印で始まり、repo とホームの絶対パスが無い |

- 目的の確かめ: R1

## 制約
- 予算: 45 分
- 大きさ: M
- playbook: bug-fix
- autopilot.py は 1496 行なので、1500 行を超えない（行を増やすなら同じ変更で減らす）
- 想定する脅威: 事故（利用する repo で、追ったままの state.json に手元のパスが入り、公開の repo に commit される）。敵対的に作ったパスで伏せを外す入力は扱わない

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境:
- QA の書き込み先:
- デプロイの起動:
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
