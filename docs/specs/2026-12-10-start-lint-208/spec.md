# 依る spec の着手で、依る spec の先端との突き合わせで初めて出る lint の ERROR を止めずに NOTE にする

- ADR: docs/adr/2026-12-10-start-lint-208.md

## 目的
まとめて承認した spec のうち、前の spec のブランチの上に積む spec（「## 制約」に `- 依る spec:` の行がある spec）は、承認の時点では影響範囲と前提の path を突き合わせず、着手のとき（`lineup.py next`）に依る spec の先端と突き合わせる。ここで名前・パスが無いと、lineup.py は「着手の時点で lint が通らない」で spec を block にする。

Issue #208 の 2 は、これを仕組み由来の block として挙げ、PR 289 の後に数え直すと決めていた。12/05〜12/10 の runs.jsonl では、手元の plugin が 0.1.37 以降でも、着手の時点の lint の block が 6 件（4 本）あり、うち 5 件はこの突き合わせだった（前の子が作るはずのファイル・親の目的の spec の handoff.md が、依る spec の先端に無い）。止めた 4 本はどれも後で done になった。前の spec（2026-12-06-dep-start-l-note）の人の言葉は「完了までに時間がかかるのと、ちょいちょい止まるので体験が悪い」。

できあがると、依る spec は、依る spec の先端との突き合わせで初めて出る ERROR では止まらずに着手し、その ERROR を NOTE として出力に残す。main と評価役は、着手の出力でずれを知ったうえで進める。

## 要件
- R1: 既存の repo で、`- 依る spec:` を書いた queued の spec を `lineup.py next` で着手するとき、着手の時点の lint の ERROR が、どれも承認の時点と同じ lint（依る spec の先端と突き合わせない lint）では出ないものなら、lineup.py はその spec を block にせずに着手し（phase が building になる）、その ERROR を 1 件ずつ `NOTE: 着手の時点の照合: <ERROR の文>` の行で標準出力に出す。
- R2: R1 と同じ着手で、着手の時点の lint の ERROR のうち、承認の時点と同じ lint でも出るものが 1 件でもあれば、lineup.py は今までどおりその spec を block にし、理由を「着手の時点で lint が通らない: 」とその ERROR の並びにする。

## 非目標
- 承認の時点の lint（`lint`・`approve`・`lint --queue`・`approve --queue`）の判定（今のまま）
- 着手の時点で、承認し直した spec の申告 L を初回の合意として止めること（12/05 以降で 1 件。承認の時点と同じ lint でも出るので、R2 のとおり今のまま止める）
- 依る spec の無い spec の着手（承認の時点と同じ照合の起点なので、出る ERROR は承認の時点と同じ。今のまま止める）
- 着手の時点で数えた大きさ L の NOTE（2026-12-06-dep-start-l-note の挙動のまま）
- spec.md か ADR の先頭が承認の後に変わったときの block と、依る spec の先端が読めないときの block（今のまま）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/lineup.py:160-185（start）
- 呼び出し元: plugins/spec-autopilot/scripts/lineup.py:348
- 別の実装: plugins/spec-autopilot/scripts/autopilot.py:1020-1030
  - メモ: 依る spec の承認は `lint(d, at_approve=True, base=False)` で回す。着手の時点の「承認の時点と同じ lint」は同じ引数で回す
- 変える: plugins/spec-autopilot/tests/test_lineup.py:1280-1297（test_next_still_blocks_a_dependent_spec_counted_large_when_another_lint_error_remains、test_next_blocks_a_dependent_spec_counted_large_when_a_premise_path_is_not_on_the_tip_of_the_dependency）
  - メモ: 2 本は R1 で振る舞いが変わる（block せずに着手し NOTE を出す）。R1 のテストに直す
- 手本: plugins/spec-autopilot/tests/test_lineup.py:1247-1278
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_consent_adr.py plugins/spec-autopilot/tests/test_origin_wording.py plugins/spec-autopilot/tests/test_goal.py -q -n auto

## 変えない挙動
- 承認の後に ADR の本文の段の行が欠けた queued の spec は、着手のときに block になる: plugins/spec-autopilot/tests/test_consent_adr.py::test_a_queued_spec_whose_adr_lacks_the_lines_is_blocked_at_start
- 依る spec の着手で数えた大きさ L は止めず、NOTE で PR の分け方を知らせる: plugins/spec-autopilot/tests/test_lineup.py::test_next_starts_a_dependent_spec_counted_large_at_start_and_says_to_split_the_pr_in_a_note
- 依る spec は、着手のときに依る spec の先端へ載せ替えて始まる: plugins/spec-autopilot/tests/test_lineup.py::test_next_starts_a_dependent_spec_on_top_of_its_dependency
- 依る spec の承認の lint は、init の時点の commit でパスを突き合わせない: plugins/spec-autopilot/tests/test_lineup.py::test_lint_of_a_dependent_spec_does_not_match_paths_against_the_init_commit

## 前提
- 目的に届く: 12/05 以降の着手の時点の lint の block 6 件のうち、依る spec の先端との突き合わせによる 5 件は止まらなくなる。申告 L の 1 件は残る（非目標）
- 運用: /autopilot の main が、まとめて承認の spec を `lineup.py next` で 1 本ずつ着手し、着手の出力の NOTE を読んで C の手順で進める
  - path: plugins/spec-autopilot/references/stages/b-agree.md:19
- 普通のやり方: なし（この plugin の固有の検査）
- 過去: 2026-12-06-dep-start-l-note は着手の時点の L だけを NOTE にし、ほかの ERROR は非目標として今のまま止めた。Issue #208 のコメント（12/04）は、PR 289 の後に数え直し、まだ出るなら着手の時点の判定を外す案から検討すると決めた。12/10 のコメントで数え直しの結果を書いた
- 前提: 着手のとき lineup.py は `lint(d, at_approve=True, base=True)` を回し、ERROR があれば「着手の時点で lint が通らない」で block にする
  - path: plugins/spec-autopilot/scripts/lineup.py:174-177
- 前提: 依る spec の承認の lint は `base=False` で回り、影響範囲と前提の path を照合の起点と突き合わせない
  - path: plugins/spec-autopilot/scripts/autopilot.py:1027
  - path: plugins/spec-autopilot/scripts/autopilot.py:554-561
  - path: plugins/spec-autopilot/scripts/autopilot.py:522-527
- 前提: 12/05〜12/10 の着手の時点の lint の block は 6 件で、5 件の理由に「依る spec の先端」がある
  - コマンド: `runs.jsonl の at が 12/05 以降で kind が block の行から、blocks の reason に「着手」を含むものを数える` → 6 件（前提の path 4・別の実装の名前 1・大きさ L 1）

## 作り方
lineup.py の start で、着手の時点の lint（`base=True`）に ERROR があるときだけ、承認の時点と同じ lint（`base=False`）も回す。両方に出る ERROR があれば、それだけを理由に block にする。どれも `base=False` で出ないなら、block にせずに着手し、ERROR を `NOTE: 着手の時点の照合: ` を付けて着手の出力に出す（docs/adr/2026-12-10-start-lint-208.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | base=False で出ない ERROR は NOTE にして着手する | 全部 |
| R2 | base=False でも出る ERROR だけで block にする | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の既存の repo で a を承認し、b を `- 依る spec: a` で queue に入れ、b の `- 前提:` に a の先端に無い path を書いて a を done にし、`lineup.py next` を回す | base では b が blocked で理由に「依る spec の先端」。tip では b が building で、標準出力に `NOTE: 着手の時点の照合:` の行があり、rc 0 |
| R2 | 手元で実物 | R1 の repo で、b の ADR の本文から段の行を承認の後に消して `lineup.py next` を回す | base・tip とも b が blocked で、理由に「着手の時点で lint が通らない」がある |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: feature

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
