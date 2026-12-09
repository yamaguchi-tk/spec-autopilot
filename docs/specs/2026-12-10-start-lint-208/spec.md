# 依る spec の着手で、依る spec の先端との突き合わせで初めて出る lint の ERROR を止めずに NOTE にする

- ADR: docs/adr/2026-12-10-start-lint-208.md

## 目的
まとめて承認した spec のうち、前の spec のブランチの上に積む spec（「## 制約」に `- 依る spec:` の行がある spec）は、承認の時点では影響範囲と前提の path を突き合わせず、着手のとき（`lineup.py next`）に依る spec の先端と突き合わせる。ここで名前・パスが無いと、lineup.py は「着手の時点で lint が通らない」で spec を block にする。

Issue #208 の 2 は、これを仕組み由来の block として挙げ、PR 289 の後に数え直すと決めていた。12/05〜12/10 の runs.jsonl では、手元の plugin が 0.1.37 以降でも、着手の時点の lint の block が 6 件（4 本）あり、うち 5 件はこの突き合わせだった（前の子が作るはずのファイル・親の目的の spec の handoff.md が、依る spec の先端に無い）。止めた 4 本はどれも後で done になった。前の spec（2026-12-06-dep-start-l-note）の人の言葉は「完了までに時間がかかるのと、ちょいちょい止まるので体験が悪い」。

できあがると、依る spec は、依る spec の先端との突き合わせで初めて出る ERROR では止まらずに着手し、その ERROR を NOTE として出力に残す。main と評価役は、着手の出力でずれを知ったうえで進める。

## 要件
- R1: `- 依る spec:` を書いた queued の spec を `lineup.py next` で着手するとき、着手の時点の lint の ERROR が、どれも文に起点の言い方「照合の起点の commit <sha12>（依る spec の先端）」を含むもの（依る spec の先端に名前・path が無い、`- 新規:` の path が先端にもうある）なら（既存の repo でも新しく作る repo でも）、lineup.py はその spec を block にせずに着手し（phase が building になる）、その ERROR を 1 件ずつ `NOTE: 着手の時点の照合: <ERROR の文>（依る spec の先端と合わない。tasks.md のタスクのメモに写す）` の行で標準出力に出す。
- R2: R1 と同じ着手で、着手の時点の lint の ERROR のうち、R1 に当たらないもの（文に R1 の起点の言い方を含まないもの。承認の後に ADR の本文の段の行が欠けた、git の失敗・起点の欠け・大きさの食い違いなど）が 1 件でもあれば、lineup.py は今までどおりその spec を block にし、理由を「着手の時点で lint が通らない: 」と R1 に当たらない ERROR の並びにする。

## 非目標
- 承認の時点の lint（`lint`・`approve`・`lint --queue`・`approve --queue`）の判定（今のまま）
- 着手の時点で、承認し直した spec の申告 L を初回の合意として止めること（12/05 以降で 1 件。承認の時点と同じ lint でも出るので、R2 のとおり今のまま止める）
- 依る spec の無い spec の着手（承認の時点と同じ照合の起点なので、出る ERROR は承認の時点と同じ。今のまま止める）
- 着手の時点で数えた大きさ L の NOTE（2026-12-06-dep-start-l-note の挙動のまま）。影響範囲の ERROR を R1 で NOTE にした着手では、lint が大きさを数えないので、大きさ L の NOTE は出ない（PR の分け方は、今までどおり done と `check --stage pr` の NOTE で知る）
- 着手の NOTE を state.json や記録に残すこと（main が NOTE の行の指示どおり tasks.md のメモに写し、実装役と評価役は tasks.md で読む）
- `autopilot.py lint` の判定と README.md の lint の説明（lint は今までどおり ERROR を出す。止めるかを変えるのは lineup.py の着手だけ）
- spec.md か ADR の先頭が承認の後に変わったときの block と、依る spec の先端が読めないときの block（今のまま）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/lineup.py:160-185（start）
- 呼び出し元: plugins/spec-autopilot/scripts/lineup.py:348
- 別の実装: plugins/spec-autopilot/scripts/autopilot.py:1020-1030
  - メモ: 依る spec の承認は `lint(d, at_approve=True, base=False)` で回し、先端との照合を回さない。起点の言い方を含む ERROR は、この照合でだけ出る
- 変える: plugins/spec-autopilot/tests/test_origin_wording.py:24-31（test_next_names_the_dependency_tip_when_a_changed_name_is_not_there）
  - メモ: R1 で block しなくなる。NOTE の行に起点の commit の sha と「依る spec の先端」があることを確かめる形に直す
- 変える: plugins/spec-autopilot/tests/test_origin_wording.py:56-65（test_next_names_the_dependency_tip_for_a_premise_path_in_a_new_repo）
  - メモ: 同上
- 変える: plugins/spec-autopilot/references/existing-repo.md:7（全体）
  - メモ: 「依る spec の先端に置き換わる」の後に、合わなくても着手は止めず NOTE にすることを括弧で足す。tests/context-budget.json の上限を足した字数だけ上げる
- 変える: plugins/spec-autopilot/tests/context-budget.json:29（全体）
- 変える: CLAUDE.md:17（全体）
- 変える: plugins/spec-autopilot/references/stages/prepare-a.md:42（全体）
  - メモ: 「載せ替えられない・lint が通らないなら、その spec を block にして次へ進む」を、先端との照合の ERROR は NOTE で着手することに合わせて直す。字数が増えるなら tests/context-budget.json の上限も同じだけ上げる
- 変える: plugins/spec-autopilot/tests/context-budget.json:40（全体）
  - メモ: 「影響範囲に書いたテストの名前は依る spec の先端への着手で lint に止められ」を、着手では NOTE になることに合わせて直す。版数を spec に書かない規則そのものは変えない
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
  - path: plugins/spec-autopilot/scripts/lineup.py:180-182（着手の出力に NOTE の行を並べる。R1 の NOTE の行は、写す先を行の中で言う）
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
lineup.py の start で、依る spec の着手（`dep is not None`）のとき、着手の時点の lint（`base=True`）の ERROR のうち、文に起点の言い方 `premises.origin(<着手の start>, premises.ORIGIN_TIP)` の全文を含む ERROR（名前・path が先端に無い、`- 新規:` の path が先端にもうある）を NOTE に回し、残りの ERROR が 1 件でもあれば、それだけを理由に block にする。残りが無ければ着手し、NOTE に回した ERROR を `NOTE: 着手の時点の照合: ` と写す先の案内を付けて着手の出力に出す。依る spec の無い着手は今のまま全部の ERROR で block にする（docs/adr/2026-12-10-start-lint-208.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 依る spec の着手で、起点の言い方が依る spec の先端の ERROR を NOTE にして着手する（repo の種類で分けない） | 全部 |
| R2 | R1 に当たらない ERROR だけで block にする | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の既存の repo で a を承認し、b を `- 依る spec: a` で queue に入れ、b の `- 前提:` に a の先端に無い path を書いて a を done にし、`lineup.py next` を回す | base では b が blocked で理由に「依る spec の先端」。tip では b が building で、標準出力に `NOTE: 着手の時点の照合:` の行があり、rc 0 |
| R2 | 手元で実物 | R1 の repo で、b の ADR の本文から段の行を承認の後に消して `lineup.py next` を回す | base・tip とも b が blocked で、理由に「着手の時点で lint が通らない」がある |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- 想定する脅威: 事故だけ。依る spec の影響範囲・前提の path と名前の書き誤りは、承認（先端と照合しない）でも着手（NOTE）でも止まらなくなり、NOTE と評価役だけが拾う。承認の後の spec.md・ADR の変更を止める検査は弱めない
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
