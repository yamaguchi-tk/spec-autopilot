# stacked PR を順にマージできるようにする（Issue #445）

- ADR: docs/adr/2026-12-11-stacked-pr-merge-445.md

## 目的
範囲がマージ以上の L の spec で、C の 5 が求める stacked PR を、自走のまま順にマージできるようにする。今は ready が 1 本目を必ず断り、マージを park に積んで人に戻る（Issue #445）。clear-prompt-entry の #451・#452 では、ready が #451 を断り、PR を分けるために足した commit で done が評価役の回し直しを求め、人が手で 2 本をマージした後は merged がそのマージを記録できなかった。
人は「分けるのは PR の単位（stacked PR）だけ」の決定（docs/specs/2026-12-10-one-spec-no-size-stop）を残したまま、分けた PR を順にマージできるようにする方針を選んだ（人の発言「その方針で進めて」）。

## 要件
- R1: stacked PR の前の PR で、PR の head が今の HEAD（積んだ最後の PR の head）の祖先で、今の HEAD と最後のレビューの違いがテスト・文書だけ（同じも含む）で、その PR が変えた code のファイルの中身が PR の head と今の HEAD で同じ（PR が変えたファイルを全部読めないときは断る）とき、`overnight.py ready <dir> --pr <n>` は評価役の見た HEAD と PR の head の違いで断らない（その head で CI が通った記録と、`autopilot.py check --stage pr` が通ることは今と同じに求める）。
- R2: stacked PR の前の PR の CI を待った後か、マージを記録した後で、その PR の head が今の HEAD の祖先で、今の HEAD と最後のレビューの違いがテスト・文書だけのとき、`autopilot.py check --stage pr` は「最後のレビューの後に、テスト・文書の外のコードが変わった」の ERROR を出さない。後の PR にコードがある stack で、今の HEAD を含む最後の PR のマージを記録していなければ、`autopilot.py done` は今と同じにマージを確かめていない ERROR を出す（前の PR だけのマージでは done にならない）。
- R3: 範囲がマージ以上の spec で、マージを park に積んで done にした後、`overnight.py merged <dir> --pr <n>` は、人が後からマージしたこの spec の PR のマージを記録する（範囲が「PR まで」の spec の done の後の記録と同じ確かめで、別の spec の PR は断る）。マージを park に積まずに done にした spec では、今と同じに断る。
- R4: `references/after-pr.md` の 2 は、stacked PR を前から 1 本ずつ、ready・マージ・merged の順で回し、次の PR の base を既定のブランチに変えて（前の PR のブランチを消す前に変える。付け替えで CI は走り直さないが、同じ head の CI の記録で ready は通る）から同じ順で回す手順を書き、done は最後の PR の merged の後に進むと書く。`references/stages/c-build.md` の C の 5 は、前の PR のブランチを作業ブランチの履歴の中の commit で切り（後の PR の head が前の PR の head を含む）、commit の境目が塊と合わなければ、push の前に作業ブランチを塊ごとの commit の列に組み直す（最後の tree は評価役の見た版と同じことを `git diff --quiet <評価役の sha> HEAD` で確かめる。塊の順は依存される側を先にし、前の PR だけで CI が通る順にする。ready は、前の PR の code のファイルが最後の版と違えば断る）と書き、C の 5 の done の後の merged の文に、マージを park に積んで done にした spec でも人のマージの後に merged を打てると書く。

## 非目標
- PR を 1 本にまとめること（分けるのは PR の単位だけの決定を残す）
- 目的の spec（goal）を戻すこと
- done の後の `overnight.py await` を受けること（R1・R2 で、マージを park に積まずに自走の中で順にマージできるようにする）
- 今の HEAD の祖先でない head の PR を通すこと（clear-prompt-entry の #451 は、作業ブランチの外で作った commit を head にしたので通らない。R4 の組み直しで避ける）
- stacked PR の分け方を機械で決めること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/overnight.py:695-722（cmd_ready）
- 変える: plugins/spec-autopilot/scripts/overnight.py:798-860（cmd_merged）
  - メモ: overnight.py は 1172 行。足す判定は deploy.py か review_rules.py の関数に置き、cmd_* からは呼ぶだけにする
- 変える: plugins/spec-autopilot/scripts/review_rules.py:121-133（sha_errors）
- 変える: plugins/spec-autopilot/scripts/deploy.py:233-266（stacked_head、_merge_confirmed）
- 変える: plugins/spec-autopilot/scripts/overnight.py:22-24（全体）
  - メモ: 先頭の usage の文の ready・merged の説明
- 変える: plugins/spec-autopilot/references/after-pr.md:16-21（全体）
- 変える: plugins/spec-autopilot/references/stages/c-build.md:22-24（全体）
  - メモ: after-pr.md と c-build.md には字数の上限がある（tests/context-budget.json:26・38）。超えるなら文を縮め、上げるなら理由を PR 本文に書く
- 呼び出し元: plugins/spec-autopilot/scripts/deploy.py:316
- 呼び出し元: plugins/spec-autopilot/scripts/review_rules.py:118
- 手本: plugins/spec-autopilot/scripts/deploy.py:219
- 手本: plugins/spec-autopilot/scripts/overnight.py:778
- 同じ入力: reviews、merges、awaits、parked、headRefOid、headRefName、files、changedFiles
- 手本: plugins/spec-autopilot/tests/test_overnight.py:754
- 手本: plugins/spec-autopilot/tests/test_after_done.py:154
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_after_done.py plugins/spec-autopilot/tests/test_merge_qa.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_main_progress.py plugins/spec-autopilot/tests/test_context_budget.py -q -n auto

## 変えない挙動
- 評価役の見た HEAD と PR の head の違いがコードで、PR の head が今の HEAD の祖先でないとき、ready は今と同じに断る: plugins/spec-autopilot/tests/test_overnight.py::test_ready_requires_the_reviewed_head_and_ci_on_it
- 範囲がマージ以上でマージを park に積んでいない spec の done の後の merged は、今と同じに断る: plugins/spec-autopilot/tests/test_after_done.py::test_merged_after_done_is_only_for_a_spec_whose_scope_is_pr
- 同じ worktree で後の spec のブランチに進んだ後、記録した PR の head で判定する check は今のまま通す: plugins/spec-autopilot/tests/test_overnight.py::test_check_judges_a_stacked_spec_by_the_pr_head_from_the_ci_await_record
- 記録した PR の head がレビューの後にコードを変えていれば、check は今と同じに落とす: plugins/spec-autopilot/tests/test_overnight.py::test_check_still_fails_a_stacked_spec_whose_pr_head_changed_code_after_the_review
- 今の HEAD を含むマージを記録していなければ、check は今と同じにマージを確かめていない ERROR を出す: plugins/spec-autopilot/tests/test_overnight.py::test_check_requires_a_merge_that_contains_head
- 記録したブランチのままレビューの後にコードを足せば、check は今と同じに落とす: plugins/spec-autopilot/tests/test_overnight.py::test_check_still_fails_code_committed_after_the_review_on_the_recorded_branch

## 前提
- 目的に届く: 範囲がマージ以上の L の spec は、C の 5 の手順（履歴の中の commit で切る。境目が塊と合わなければ塊ごとの commit の列に組み直す）で作れば、自走のまま stacked PR を順にマージできる。今の HEAD の祖先でない head の PR は、今と同じに断り、park に積んで人に戻る
- 運用: main が /autopilot の C の 5 で stacked PR を作り、after-pr.md の 2 の手順で前から順にマージする
  - 人の発言: 「その方針で進めて」
  - path: plugins/spec-autopilot/references/after-pr.md:16
- 前提: ready は、評価役の見た HEAD と PR の head の違いがコードなら断る
  - path: plugins/spec-autopilot/scripts/overnight.py:709-714
- 前提: check の最後のレビューの判定は、今のブランチが CI を待った PR の head のブランチと違うとき、その PR の head で判定する
  - path: plugins/spec-autopilot/scripts/review_rules.py:121-133、plugins/spec-autopilot/scripts/deploy.py:233-254
- 前提: done の後の merged は、範囲が「PR まで」の spec だけを受ける
  - path: plugins/spec-autopilot/scripts/overnight.py:805-807
- 前提: 分けるのは PR の単位（stacked PR）だけにする決定は、人が合意した
  - path: docs/specs/2026-12-10-one-spec-no-size-stop/spec.md:10
  - path: docs/adr/2026-12-10-one-spec-no-size-stop.md:16-20
- 前提: 後の PR がテスト・文書だけの stack は、前の PR のマージの記録だけで done が通る（_merge_confirmed の stacked の判定。この spec では変えず、手順で最後の PR の merged の後に done へ進ませる。機械で閉じるには stack の PR の列を state に宣言する欄が要り、後続の Issue にする）
  - path: plugins/spec-autopilot/scripts/deploy.py:257-266
- 前提: after-pr.md に stacked PR を順にマージする手順は無い
  - コマンド: `grep -E "stacked|塊|マージの順|1 本目|前の PR" plugins/spec-autopilot/references/after-pr.md` → 0 件
- 普通のやり方: stacked PR は下から順にマージし、マージした PR の上の PR の base を既定のブランチに付け替える（repo の外の運用で、出典は未確認。この repo の手本は docs/specs/2026-12-10-stacked-spec-check-208 の stacked_head）
- 過去: Issue #445 を直す PR・spec は無い（`gh pr list --state all --search 445` は #447・#452 で、どちらも #445 を挙げただけ。docs/specs の git grep は 0 件）。clear-prompt-entry（#451・#452）で、ready が 1 本目を断り、人が手でマージした

## 作り方
「前の PR の head が今の HEAD の祖先で、今の HEAD と最後のレビューの違いがテスト・文書だけ」（check では、今のブランチが記録した PR の head のブランチと違うとき〔stacked_head が PR の head を返すとき〕に当てる）を 1 つの関数（deploy.py に置き、gh を呼ばない。評価役の sha が今の HEAD の祖先かは問わない。組み直した列でも tree の比べで通る）（例: deploy.py の stacked_prefix）にし、ready・sha_errors の通す条件に足す。ready はさらに、前の PR が変えた code のファイルの中身が PR の head と今の HEAD で同じかを、pr_file_verdict と同じ形（gh の files・changedFiles、100 件で切れたら断る、`git --literal-pathspecs diff --quiet`）で確かめる（check は gh を呼ばないので足さない）（_merge_confirmed は、最後のマージが今の HEAD を含まなければ今と同じに落とす）（今の通す条件は残し、足すだけ）。merged は、done の後でも、範囲がマージ以上で park に kind が merge の記録がある spec を、範囲が「PR まで」の spec と同じ pr_file_verdict の確かめで受ける。after-pr.md の 2 と c-build.md の C の 5 に手順を書く。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | cmd_ready の評価役の HEAD の判定に、前の PR の head が今の HEAD の祖先で、今の HEAD と最後のレビューの違いがテスト・文書だけで、前の PR の code のファイルが今の HEAD と同じ中身なら通す条件を足す | 全部 |
| R2 | sha_errors の stacked の判定に同じ条件を足し、_merge_confirmed は変えない | 全部 |
| R3 | cmd_merged の done の後の断りに、範囲がマージ以上で merge を park に積んだ spec を通す条件を足し、pr_file_verdict で確かめる | 全部 |
| R4 | after-pr.md の 2 と c-build.md の C の 5 に手順を書く | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 代役 | 一時の git repo で、作業ブランチの履歴の中の commit で前のブランチを切った 2 本の stacked PR を作り、gh の代役で head を返して、base と tip で `overnight.py ready` を前の PR にかける | base は評価役の HEAD の違いで断り、tip は CI の記録と check が通れば ready。作業ブランチを塊ごとの commit の列に組み直した（評価役の sha は今の HEAD の祖先でなく、tree は同じ）ときも tip は ready。前の PR の head が今の HEAD の祖先でないとき（#451 の作り方）と、祖先でも前の PR の code のファイルを後の commit が変えている列（組み直していない）は tip でも断る |
| R2 | 代役 | R1 の repo で、前の PR の CI の待ちとマージの記録の後に、後の PR のブランチで `autopilot.py check --stage pr` と `done` を回す | base は check が「最後のレビューの後に…」の ERROR、tip は check が通り（組み直した列でも通る）、後の PR にコードがある stack では done は後の PR のマージを記録するまで落ち、記録した後は通る。後の PR がテスト・文書だけの stack は、前の PR のマージの記録で done が通る（今と同じ。限界として測って記録する） |
| R3 | 代役 | 範囲がマージまでで merge を park に積んで done にした spec と、積んでいない spec で、`overnight.py merged` を打つ | 積んだ spec は記録し、積んでいない spec と別の spec の PR は断る |
| R4 | 手元で実物 | after-pr.md の 2 と c-build.md の C の 5 を読む | after-pr.md に、前から順に ready・マージ・merged、前のブランチを消す前に次の PR の base を既定のブランチに変えること、done は最後の PR の merged の後であることが書いてある。c-build.md に、前のブランチを履歴の中の commit で切ること、境目が合わなければ塊ごとの commit の列に組み直し `git diff --quiet` で tree を確かめること、依存される側を先にする順が書いてある |

- 目的の確かめ: R1
- 代役の理由: R1（GitHub の PR を作る一時の repo を書き込み先に持たない。gh の応答は代役で、git・state・CLI は実物）
- 代役の理由: R2（R1 と同じ）
- 代役の理由: R3（R1 と同じ）

## 制約
- 予算: 90 分
- 大きさ: M
- 想定する脅威: 事故だけ（評価役の見ていないコードを、stacked PR の形を取ってマージすること）。最後の PR の head は評価役が見た版とテスト・文書だけ違う版に限る。前の PR は最後の PR の履歴の途中の版で、前の PR の code のファイルは評価役が見た中身と同じことを ready が確かめる（CI が通った版だけをマージし、最後の PR のマージまで done にしない）
- playbook: bug-fix

## モデル
<!-- 書かなければ既定（実装 sonnet-high・評価 opus-high）。始めから上げる役だけ書く。実装: sonnet-high・opus-medium・opus-xhigh・fable、評価: opus-high・opus-xhigh・fable（評価は既定より下げない） -->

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
