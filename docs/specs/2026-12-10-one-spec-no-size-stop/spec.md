# 大きさで止めず、大きさの行の書き換えで承認し直しにしない

- ADR: docs/adr/2026-12-10-one-spec-no-size-stop.md

## 目的
人が出す要件には最終の形しかなく、それを細かく刻むのはエージェントの都合である。ところが今の仕組みは、大きさ L の spec を初回の合意で止めて子の spec に分けさせ、子ごとに承認を求める。さらに大きさは承認・着手・PR の前・完了の各時点で数え直され、M と L が入れ替わるたびに、大きさの行の 1 行の直しでも承認し直しになる（12/09 の 1 本、12/10 の 1 本）。夜の間はこの承認し直しを人が出せないので、そこで止まる。

人の発言は「複数Specという考え方自体がおかしいのでは？ 人間が出す要件には最終的な形しかない 途中で細かく刻むのはエージェントの都合でしか無い」「MからLに変わったりすると承認し直しになったりした」「pstackみたいに夜にできるだけ進められるようにすることが必須」「その方向で進めて」。

できあがると、人が承認するのは 1 本の spec だけになり、大きさが L でも、M と L が入れ替わっても、止まらず承認し直しも求めない。大きいときに分けるのは PR の単位（stacked PR）だけにする。

## 要件
- R1: 既存の repo で、申告の大きさか数えた大きさが L のとき、lint・approve（初回の合意を含む）・着手（lineup.py next）は大きさを理由に ERROR を出さず、stacked PR に分ける NOTE を出す（R3 の申告 S の例外を除く）。
- R2: 新しく作る repo で、申告の大きさが L のとき、lint と approve は大きさを理由に ERROR を出さず、stacked PR に分ける NOTE を出す。
- R3: 既存の repo で、申告の大きさが数えた大きさより小さいとき、lint・approve・着手は ERROR を出さず、数えた大きさを NOTE に出す。ただし phase が discovery の lint・approve で申告が S のとき（数えた大きさが M でも L でも）は、今までどおり ERROR にする（S は承認の前に試作を書いてよい大きさなので、数えた大きさが大きいまま通すと承認の前に書くコードが広がる）。着手（phase が queued）では申告 S も NOTE にする。
- R4: 承認の後に、「## 制約」の `- 大きさ:` の行だけを書き換えたとき、着手と check は承認の後の spec の変更として止めず、承認し直しも人の返事も求めない。

## 非目標
- 目的の spec（`--goal`）と子の spec の仕組み（goal.py と、`親 spec:`・`親の要件:`・子の承認）を消すこと。進んでいる目的の spec があるかもしれないので残し、消すのは別の Issue にする
- 文書（references/stages/prepare-a.md の A の 3、b-agree.md の B の 5、existing-repo.md の「大きさの数え方」、c-after-done.md:8 の「大きさが上がったときも同じ」）を、L を分けさせない書き方に直すこと。この PR のマージの直後に、CLAUDE.md の 2 段目の PR で直す
- 軽量フローの大きさの門（light_rules.size_errors。S と M だけを通す）を変えること
- 依る spec の S を止める ERROR（DEPENDENT_SMALL）と、S の試作の差分が無いときの ERROR を変えること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:440-722（SPLIT_L、GOAL_WAY、size_errors、_goal_way、_existing_repo_lint、lint）
  - メモ: 大きさ L の ERROR を出す 3 か所を NOTE（SPLIT_PR）にし、申告が小さいときの ERROR を phase が discovery の申告 S だけに絞る。使われなくなる SPLIT_L・GOAL_WAY・_goal_way・at_start の分岐・goal_way の引数は消し、このファイル（今 1507 行）の行を純減にする。720-722 の「直してよいのは…」の文に `- 大きさ:` の行を足す
- 変える: plugins/spec-autopilot/scripts/building.py:22-28（sha）
  - メモ: 本文から、「## 制約」の節の中の大きさの行（stages.py の SIZE_ANY に当たる行）だけを外してハッシュにする。ほかの節の行と予算の行は外さない
- 変える: plugins/spec-autopilot/scripts/consent.py:78-81（content_sha）
  - メモ: building.sha と同じく `- 大きさ:` の行を外す
- 変える: plugins/spec-autopilot/tests/autopilot_before.py:8-9（GOAL_WAY、SPLIT_L）
  - メモ: 旧版の写しが autopilot.py から import している SPLIT_L・GOAL_WAY を、写しの中で自分で定義する
- 変える: plugins/spec-autopilot/tests/test_autopilot_equivalence.py:101（test_lint_size_L_with_a_goal_way_matches_the_original）
  - メモ: L の lint は旧版と食い違うので、新しい挙動を確かめる形にするか、L の事例を外す
- 変える: plugins/spec-autopilot/tests/test_size.py:19-29（test_a_smaller_size_does_not_pass_even_if_the_user_says_it）
- 変える: plugins/spec-autopilot/tests/test_size.py:168-198（test_a_large_count_does_not_pass_the_first_agreement_and_says_to_split、test_a_declared_large_size_does_not_pass_even_when_the_count_is_smaller、test_a_new_repo_spec_declared_large_does_not_pass_lint）
- 変える: plugins/spec-autopilot/tests/test_goal.py:52-142（test_lint_of_a_large_goal_spec_in_an_existing_repo_leaves_only_the_split_l_error、test_lint_l_error_names_the_goal_approval_as_the_way_to_keep_one_spec、test_lint_stops_a_large_spec_queued_from_discovery、test_approve_without_goal_still_stops_a_large_spec）
- 変える: plugins/spec-autopilot/tests/test_lineup.py:371-382（test_next_blocks_a_large_spec_queued_from_discovery）
- 変える: plugins/spec-autopilot/templates/spec.md:55-56（playbook）
  - メモ: コメントの全体を R1〜R3 に合わせる。「数えた大きさより小さくしない（lint が ERROR にする）」は discovery の申告 S だけ ERROR の文に、「L になるなら塊ごとに spec を分ける（初回の合意では lint が L を ERROR にする）」は L は止めず stacked PR に分ける NOTE になる文に、`<S|M>` は `<S|M|L>` に直す。字数の上限（tests/context-budget.json）を超えない。templates/ は CLAUDE.md の 2 段目に入らないので、この spec で直す
- 呼び出し元: plugins/spec-autopilot/scripts/lineup.py:161-186
- 別の実装: なし
- 同じ入力: 大きさ
- 手本: plugins/spec-autopilot/tests/test_size.py:238
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_size.py plugins/spec-autopilot/tests/test_goal.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_consent.py plugins/spec-autopilot/tests/test_autopilot_equivalence.py plugins/spec-autopilot/tests/test_overnight_equivalence.py plugins/spec-autopilot/tests/test_main_progress.py -q -n auto

## 変えない挙動
- 合意し直しでは大きさを見ず、done が PR を分けさせる: plugins/spec-autopilot/tests/test_size.py::test_a_reapproval_does_not_look_at_the_size_and_done_says_to_split_the_pr
- check --stage pr は L のとき PR を分ける NOTE を出す: plugins/spec-autopilot/tests/test_size.py::test_check_stage_pr_says_to_split_the_pr_when_the_counted_size_grew_to_large
- 大きさの行が 2 本あれば既存の repo でも通さない: plugins/spec-autopilot/tests/test_size.py::test_a_repeated_size_line_does_not_pass_in_an_existing_repo
- `- ADR:` 行の連番だけの違いでは承認し直しにしない: plugins/spec-autopilot/tests/test_consent.py::test_content_sha_ignores_only_the_adr_number_digits_in_the_head

## 前提
- 目的に届く: 大きさを理由にした停止（初回の合意の L、着手の L、申告と数えた大きさの食い違い、大きさの行の書き換えによる承認し直し）はなくなる。依る spec の block の連鎖と、目的の spec の子の承認は、この直しでは残る（目的の spec を既定にしない文書の直しは次の PR）
- 運用: 人が spec を 1 本承認し、自走中に L になったら C の 5 のとおり stacked PR に分ける
  - path: plugins/spec-autopilot/references/stages/c-build.md:22
- 前提: 初回の合意の L は size_errors で ERROR になり、着手（依る spec）では NOTE になる
  - path: plugins/spec-autopilot/scripts/autopilot.py:478-481
- 前提: 新しく作る repo の申告 L は lint で ERROR になる
  - path: plugins/spec-autopilot/scripts/autopilot.py:609-610
- 前提: 承認のハッシュは作り方の節と ADR の連番だけを外し、`- 大きさ:` の行を含む
  - path: plugins/spec-autopilot/scripts/building.py:12-28
- 前提: 着手の lint は、queued_from が discovery なら初回の合意として数える（R3 の申告 S の例外は phase で分け、着手には掛けない）
  - path: plugins/spec-autopilot/scripts/autopilot.py:601
  - path: plugins/spec-autopilot/scripts/lineup.py:175
- 前提: 着手は承認のハッシュが変わっていれば block する
  - path: plugins/spec-autopilot/scripts/lineup.py:164-166
- 前提: L を止めても結果が変わらなかった観測がある（L で止めた子をそのまま L で進めても、レビューの high は 0 件）
  - コマンド: `gh issue view 208 --json comments` → 12/04 のコメントに「L で止めた子をそのまま L で進めても、レビューの重い指摘（high）は 0 件で、止めても結果が変わらなかった」
- 普通のやり方: 大きい変更はレビューの単位（PR）で分け、合意は 1 回にする。stacked PR はこの repo の C の 5 にすでにある
- 過去: 12/06 の直し（依る spec の着手では L を止めない）の後も、着手の時点の大きさで 2 本が止まった。ADR 2026-12-01-next-fetch-origin は、承認の後に M から L へ育った spec を着手で止める守りを残すと決めていたが、守るものは PR の大きさで、C の 5 の stacked PR で足りるので覆す（docs/adr/2026-12-01-next-fetch-origin.md:22）

## 作り方
大きさは止める理由に使わず、PR の分け方の目安にだけ使う。size_errors と lint が出していた L の ERROR を、すでにある SPLIT_PR の NOTE に置き換え、申告が小さいときの ERROR を初回の合意の S だけに絞る。承認と人の発言の門のハッシュからは `- 大きさ:` の行を外す（docs/adr/2026-12-10-one-spec-no-size-stop.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | size_errors の first_agreement の L の分岐と、_existing_repo_lint の依る spec の L の ERROR を SPLIT_PR の NOTE にする | 全部 |
| R2 | lint の新しく作る repo の L の ERROR を SPLIT_PR の NOTE にする | 全部 |
| R3 | size_errors の最後の ERROR を、phase が discovery の申告 S だけにし、ほかは NOTE にする | 全部 |
| R4 | 承認のハッシュ（building.sha）と人の発言の門のハッシュ（consent.content_sha）が、本文の「## 制約」の `- 大きさ:` の行を外してハッシュにする | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の git repo で、変えるファイルが 6 つ以上の既存の repo の spec を、申告 M と L で lint・approve し、queue に入れて lineup.py next で着手する。base と tip で比べる | base は ERROR で止まり、tip は ERROR が無く承認・着手でき、stacked PR の NOTE が出る |
| R2 | 手元で実物 | 新しく作る repo の spec を申告 L で lint・approve する | base は ERROR、tip は ERROR が無く承認でき、NOTE が出る |
| R3 | 手元で実物 | 数えた大きさ M の spec を申告 S で初回の合意の lint にかけ、別に承認し直し（blocked から）と着手で申告 M・数えた大きさ L の spec を通す | 申告 S・数えた大きさ M と、申告 S・数えた大きさ L は、discovery の lint で base・tip とも ERROR。M・L の食い違いの着手と承認し直しは base で ERROR、tip で NOTE |
| R4 | 手元で実物 | 承認した spec の `- 大きさ:` の行を M から L に書き換えてから着手し、check を回す。別に、ほかの行を書き換えた形でも回す | 大きさの行だけなら tip は止まらず、ほかの行を変えたら base・tip とも「承認の後に spec.md か ADR の先頭が変わった」で止まる |

- 目的の確かめ: R1

## 制約
- 予算: 90 分
- 大きさ: M
- 想定する脅威: 事故だけ。大きい spec が分けられずに 1 本の PR になり、レビューで見落とす。C の 5 の stacked PR の NOTE と、評価役の観点 8 の大きさが残る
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
