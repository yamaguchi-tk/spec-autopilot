# 依る spec の着手で数えた大きさが L でも止めず、NOTE で PR の分け方を知らせる

- ADR: docs/adr/2026-12-06-dep-start-l-note.md

## 目的
まとめて承認した spec のうち、前の spec のブランチの上に積む spec（「## 制約」に `- 依る spec:` の行がある spec）は、着手のとき（`lineup.py next`）に、前の spec の先端の上で大きさを数え直す。ここで L と数えると、lint が「大きさ L の spec は 1 本のまま合意しない」の ERROR を出し、その spec を block にする。

直近 7 日（2026-11-28〜12-05）の runs.jsonl では、これが block の理由で最も多い 16 件だった（業務の repo の block 66 件のうち）。止めた 16 本のうち 14 本はその後 done になり、3 本は L のまま done になった。止めても spec は分かれず、承認し直しの 1 往復と、朝まで止まる時間だけが増えた。人の言葉では「完了までに時間がかかるのと、ちょいちょい止まるので体験が悪い」。

できあがると、依る spec は着手の時点で L と数えても止まらずに進む。PR は、今も done と `check --stage pr` が出す「大きさが L になった。PR は 1 本にせず…stacked PR に分ける」の NOTE のとおり、C の 5 で分ける。着手のときにも同じ NOTE を出すので、main は実装の前から分け方を知れる。

## 要件
- R1: 既存の repo で、`- 依る spec:` と `- 大きさ: M` を書いた queued の spec を `lineup.py next` で着手するとき、依る spec の先端の上で数えた大きさが L で、ほかの lint の ERROR が無ければ、lineup.py はその spec を block にせずに着手し（phase が building になる）、標準出力に `NOTE: 大きさが L になった。PR は 1 本にせず、呼び出しの関係でまとまるファイルの塊ごとに stacked PR に分ける（申告 M・数えた大きさ L（…））` の行を出す。
- R2: R1 と同じ spec の着手で、L のほかに lint の ERROR（例: `- 変える:` のパスが依る spec の先端に無い）があるとき、lineup.py はその spec を今までどおり block にし、block の理由に「大きさ L の spec は 1 本のまま合意しない」を含めない。

## 非目標
- 依る spec の無い spec の初回の合意（discovery の `lint`・`approve`・`lint --queue`・`approve --queue`）で、数えた大きさか申告が L のときの ERROR（今のまま止める。spec を分けられる時点だから）
- 依る spec の承認（discovery の `lint --queue`・`approve --queue`）で、申告が L のときの ERROR（今のまま）
- 着手の時点で、申告の大きさを L に書き換えること・予算を L に合わせて変えること（spec.md を変えると承認し直しが要る。予算は申告のまま）
- 着手の時点のほかの lint の ERROR（`- 変える:` の名前・パスが無いなど。今のまま止める）
- done と `check --stage pr` が出す、大きさ L の NOTE（今のまま）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:461-479（size_errors）
  - メモ: 着手の時点で L と数えたら、ERROR を返さず、SPLIT_PR の NOTE を返す
- 変える: plugins/spec-autopilot/scripts/autopilot.py:538-551（_existing_repo_lint）
  - メモ: 着手の時点かどうかを size_errors に渡す
- 変える: plugins/spec-autopilot/scripts/autopilot.py:577-608（lint）
  - メモ: 着手の時点（phase が queued・`- 依る spec:` の行がある・base が真）を見分ける
- 変える: plugins/spec-autopilot/scripts/lineup.py:161-186（start）
  - メモ: lint の NOTE のうち、大きさ L の NOTE を着手の出力に出す
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:967
  - メモ: cmd_lint
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1016-1017
  - メモ: queue_lint
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1078
  - メモ: cmd_approve
- 呼び出し元: plugins/spec-autopilot/scripts/light.py:59
  - メモ: 軽量フローの承認
- 呼び出し元: plugins/spec-autopilot/tests/autopilot_before.py:122
  - メモ: 前の版の写し（直さない）が size_errors を 6 引数で呼び、test_autopilot_equivalence.py が今の lint と突き合わせる。新しい引数は既定値付きにして、この呼び出しを壊さない
- 変える: plugins/spec-autopilot/tests/test_lineup.py:929-972（dependent）
  - メモ: 手本の dependent と test_a_dependent_spec_with_a_good_format_is_queued の隣に、R1・R2 のテストを足す
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_goal.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_autopilot_equivalence.py plugins/spec-autopilot/tests/test_size.py -q -n auto

## 変えない挙動
- 依る spec の承認の lint は、init の時点の commit でパスを突き合わせない: plugins/spec-autopilot/tests/test_lineup.py::test_lint_of_a_dependent_spec_does_not_match_paths_against_the_init_commit
- 依る spec は、書式の壊れた spec を queue に入れない: plugins/spec-autopilot/tests/test_lineup.py::test_a_dependent_spec_is_not_queued_with_a_broken_format
- 依る spec は、着手のときに依る spec の先端へ載せ替えて始まる: plugins/spec-autopilot/tests/test_lineup.py::test_next_starts_a_dependent_spec_on_top_of_its_dependency
- 着手のときに origin を fetch し、main に入ったファイルを大きさに数えない: plugins/spec-autopilot/tests/test_lineup.py::test_next_fetches_origin_so_files_already_merged_into_main_are_not_counted_into_the_size
- 初回の合意の lint は、既存の repo の大きさ L を ERROR にする: plugins/spec-autopilot/tests/test_goal.py::test_lint_of_a_large_goal_spec_in_an_existing_repo_leaves_only_the_split_l_error
- 合意し直しでは L を理由に止めず、申告が数えた大きさより小さければ上げさせる: plugins/spec-autopilot/tests/test_size.py::test_a_reapproval_does_not_look_at_the_size_and_done_says_to_split_the_pr
- approve --queue は依る spec のある S の spec を断る: plugins/spec-autopilot/tests/test_lineup.py::test_queue_refuses_a_small_spec_that_depends_on_another

## 前提
- 目的に届く: 依る spec の着手の時点の L の block は 0 件になる。止めずに進んだ L の spec は、予算（申告 M の予算）を超えやすい。予算の 2 倍を過ぎたら、今までどおり Stop hook が block を求める
- 運用: /autopilot の main が、まとめて承認の spec を `lineup.py next` で 1 本ずつ着手する。着手の出力の NOTE を読み、C の 5 で PR を分ける
  - path: plugins/spec-autopilot/references/stages/b-agree.md:19（まとめて承認と lineup.py next）
  - path: plugins/spec-autopilot/references/stages/c-build.md:22（C の 5 の PR の分け方）
- 普通のやり方: なし（この plugin の固有の検査）
- 過去: 2026-12-03 のセッションで同じ直し（依る spec の着手で L を NOTE にする）を推奨したが、spec にしていなかった。Issue #208 の 2 が「依る spec の大きさの検査が着手まで遅れる」を挙げている。gh pr list（「依る spec 大きさ L 着手」「SPLIT_L」）と git grep で、この直しの PR・spec がほかに無いことを確かめた（当たった 2026-11-29-hidden-deps は別の直し）
- 前提: 着手のとき lineup.py は `lint(d, at_approve=True, base=True)` を回し、ERROR があれば「着手の時点で lint が通らない」で block にし、NOTE は捨てる
  - path: plugins/spec-autopilot/scripts/lineup.py:175-178
- 前提: 着手のときの lint は phase が queued なので初回の合意として扱い、既存の repo で数えた大きさか申告が L なら SPLIT_L の ERROR を返す
  - path: plugins/spec-autopilot/scripts/autopilot.py:592
  - path: plugins/spec-autopilot/scripts/autopilot.py:471-472
- 前提: 初回の合意でない lint（合意し直し）は、申告が数えた大きさより小さいと「大きさ M は…より小さい」の ERROR を返す（着手の時点に当てると、L を NOTE にしても M の申告で止まる）
  - path: plugins/spec-autopilot/scripts/autopilot.py:477-479
- 前提: done と `check --stage pr` は、申告か数えた大きさが L なら SPLIT_PR の NOTE を出す
  - path: plugins/spec-autopilot/scripts/autopilot.py:441-458
- 前提: 直近 7 日の block の理由で、着手の時点の大きさ L は 16 件で最も多く、止めた spec のうち 14 本は done になり、3 本は L のまま done になった
  - コマンド: `runs.jsonl の at が直近 7 日で kind が block の行から、理由に「大きさ L の spec」を含む spec を集め、同じ spec の done の行の size を引く` → 16 本。done 14 本（L 3・M 11）、done で無い 2 本

## 作り方
lint が着手の時点（phase が queued、「## 制約」に `- 依る spec:` の行、base が真）を見分け、size_errors に既定値付きの引数で渡す（前の版の写し tests/autopilot_before.py の 6 引数の呼び出しは直さずに通る）。size_errors は、着手の時点で申告か数えた大きさが L なら、ERROR を返さず、SPLIT_PR の文に申告と数えた大きさを添えた NOTE を返す（申告が数えた大きさより小さいときの ERROR も、L のときは出さない）。lineup.py の start は、lint の NOTE のうち SPLIT_PR で始まる行を、着手の出力に `NOTE: ` を付けて出す。ほかの ERROR は今までどおり block にする（docs/adr/2026-12-06-dep-start-l-note.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 着手の時点の L を size_errors が NOTE にし、start が NOTE を出力に出す | 全部 |
| R2 | L のほかの ERROR は今までどおり返り、start が block にする。L の文は ERROR に入らない | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の既存の repo で a を承認し、b を `- 依る spec: a`・`- 大きさ: M` で queue に入れ、a の上で b の呼び出し元が 6 つ以上になる変更を commit して a を done にし、`lineup.py next` を回す | base では b が blocked で理由に「大きさ L の spec は 1 本のまま合意しない」。tip では b が building で、標準出力に `NOTE: 大きさが L になった` の行があり、rc 0 |
| R2 | 手元で実物 | R1 の repo で、b の `- 変える:` に a の先端に無いパスも書いて `lineup.py next` を回す | base・tip とも b が blocked。tip の理由に「着手の時点で lint が通らない」があり、「大きさ L の spec は 1 本のまま合意しない」が無い |

- 目的の確かめ: R1

## 制約
- 予算: 90 分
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
