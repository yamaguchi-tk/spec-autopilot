# /autopilot の評価役の巡を、要件によらず数えて止める

- ADR: docs/adr/2026-12-02-autopilot-round-cap.md

## 目的
/autopilot の評価役のレビューが何巡も続くのを、文の決まりではなく script で止める（依頼の文「レビューが何巡も続くのを、文の決まりではなく仕組み（script・hook）で止める」）。今の梯子（references/dead-end.md）は要件ごとに数えるので、high が巡ごとに別の要件に出ると、どの要件も 3 巡に届かず止まらない。手元の 199 本の spec では、1 回の承認の中で評価役の巡が 13 回（high の巡 5 つ）続いた spec があり、どの要件も梯子の 3 巡に届かず止まらなかった。あわせて、debug-and-review の pre-pr-review の hook（独立レビューを起動していないセッションの PR 作成を止める）に、/autopilot の PR 作成が止められないようにする。

## 要件
- R1: 最後の承認の後に記録した評価役の巡のうち、high のあった巡が、要件によらず 4 つに届いたとき、`autopilot.py review` はその巡を記録した後に、上限に届いたことと、打つ `autopilot.py block` のコマンドを出す。
- R2: R1 の上限に届いた spec では、`overnight.py dispatch` と `autopilot.py check` は断り、`autopilot.py block` を打つよう言う。
- R3: R1 の上限に届いた spec は、`autopilot.py approve --by-advisor`（相談役 2 段の承認し直し）が断り、人の発言つきの `autopilot.py approve` だけで自走に戻る。人の承認し直しの後は、R1 の数えを 0 から数え直す。
- R4: /autopilot の手順で PR を作るとき（C の 5 の PR と、マージの後の後続の PR）、手順書は、PR を作るコマンドの直前に `PRE_PR_REVIEW_SKIP=autopilot` を置くよう書く。

## 非目標
- 要件ごとの梯子（失敗が累計 2 巡で調べる・3 巡で作り方を変える）と、実装役・評価役の段の上げの数え方は変えない。ただし high の巡が 4 つに届けば、梯子の段（2 回目の作り直し・Fable の段）が残っていても上限で止める（同じ要件に high が続くと、3 巡目の作り直しを確かめる巡は 1 つだけ残る）
- 上限を spec ごとに変える設定は作らない（足すなら: spec の `## 制約` に上限の行）
- debug-and-review の hook の側は変えない（語を絞る判定の直しを含め、coding-agent-plugins の PR 780 でマージ済み）
- 版数は上げない（CLAUDE.md のとおり、マージの後に 1 段目で上げる）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1370（cmd_review）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:733（ladder_errors）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1061（human_errors）
- 変える: plugins/spec-autopilot/scripts/overnight.py:289（cmd_dispatch）
- 変える: plugins/spec-autopilot/scripts/review_rules.py:145（全体）
  - メモ: 数えの関数を新しく足す。review_gate は変えない
- 変える: plugins/spec-autopilot/commands/autopilot.md:109（全体）
  - メモ: 109 行目（止めるのは梯子と予算の 2 倍だけ）に上限を足し、111 行目（C の 5）に印の文を足す
- 変える: plugins/spec-autopilot/references/dead-end.md:51（全体）
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:728
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1092
- 手本: plugins/spec-autopilot/scripts/autopilot.py:749（ladder_errors の作り直しの段の ERROR）
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_ladder.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_import_layers.py -q -n auto

## 変えない挙動
- 要件ごとの梯子で段を上げる: plugins/spec-autopilot/tests/test_ladder.py::test_the_dead_end_ladder_raises_without_main_calling_anything
- 1 巡に 1 段だけ上げる: plugins/spec-autopilot/tests/test_ladder.py::test_one_round_raises_one_rung_even_with_several_signals
- 梯子の一番上を超えた要件だけを積み、ほかは進む: plugins/spec-autopilot/tests/test_ladder.py::test_park_names_only_the_requirement_past_the_top_and_the_rest_goes_on
- 相談役 2 段で block の spec を自走に戻す: plugins/spec-autopilot/tests/test_advisor_approval.py::test_approve_by_advisor_returns_a_blocked_spec_to_building
- 人の承認は相談役の否の後でも通る: plugins/spec-autopilot/tests/test_advisor_approval.py::test_human_approval_is_accepted_even_after_a_no_about_the_same_spec

## 前提
- 目的に届く: R1〜R3 で、high が別の要件に移りながら続く巡は 4 つで止まり、人が見るまで再開しない。high の無い巡が続くこと（評価役が通しても直しを回す）は数えない
- 運用: /autopilot の main が、`autopilot.py review` の出力と dispatch・check の拒否に従って block を打ち、人が朝の報告を読んで承認し直すか spec を直す
  - 人の発言: 「レビューが何巡も続くのを、文の決まりではなく仕組み（script・hook）で止める」
  - path: plugins/spec-autopilot/references/dead-end.md:51（どの要件も進められないときに block で人に戻る）
- 普通のやり方: 別の repo の debug-and-review の pre-pr-review の hook は、high の出た巡が 4 つで次の独立レビューを止める（https://github.com/yamaguchi-tk/coding-agent-plugins/pull/780）
- 過去: 同じ場所の過去の取り組みは、要件ごとの梯子（累計 2 巡で調べ、3 巡で作り方を変える。autopilot.py の LADDER_INVESTIGATE・LADDER_REWORK）だけで、要件によらない上限は無い（git log と grep で確かめた）
- 前提: 評価役の巡は state.json の `reviews` に 1 巡 1 行で、high を受けた要件の番号の列を持ち、承認し直しで空になる（前の巡は `history` に移る）
  - path: plugins/spec-autopilot/scripts/autopilot.py:1386（reviews.append で high と at と sha を書く）
  - path: plugins/spec-autopilot/references/dead-end.md:5（承認し直しで数えが全部空になり、前の記録は history に残る）
- 前提: 手元の spec のうち、1 回の承認の中で high の巡が 4 つ以上だったのは 199 本中 6 本
  - コマンド: `find ~/repository -path '*/docs/specs/*/state.json'` → 199 本の state.json の reviews と history を数え、high の巡が 4 つが 5 本、5 つが 1 本
- 前提: debug-and-review の hook は、PR を作るコマンドの直前の `PRE_PR_REVIEW_SKIP=<理由>` で、独立レビューの記録が無いセッションの PR 作成を通す
  - URL: https://github.com/yamaguchi-tk/coding-agent-plugins/pull/780

## 作り方
- 上限の数え（最後の承認の後の reviews のうち high のある巡の数）と、上限に届いたときの文を review_rules.py に 1 つの関数として置き、review・check（ladder_errors）・dispatch・相談役の承認し直し（human_errors）から呼ぶ
- review は巡を記録した後に、届いたことと block のコマンドを出す。check と dispatch は ERROR にして block を言う。相談役の承認し直しは、人の返事が要る形として断る
- 人の承認し直しは今の仕組みで reviews を history に移すので、数えは 0 から始まる（新しい記録は持たない）
- 上限で止めた後は、要件ごとの park ではなく block にする。上限は要件によらない数えなので、積む要件を 1 つに決められない
- autopilot.py は 1500 行あるので、行を増やさない（増やすなら同じ変更で減らす）
- 手順書は commands/autopilot.md の C の 5 に印の文を足し、references/dead-end.md の 4 に上限の行を足す

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | review_rules.py の数えの関数を cmd_review が巡の記録の後に呼び、届いたら文と block のコマンドを出す | 全部 |
| R2 | 同じ関数を ladder_errors と cmd_dispatch が呼び、届いたら ERROR・拒否にして block を言う | 全部 |
| R3 | 同じ関数を human_errors が呼び、届いたら相談役の承認し直しを断る。人の承認し直しは reviews を history に移す今の仕組みで 0 に戻る | 全部 |
| R4 | commands/autopilot.md の C の 5 に、この流れで PR を作るコマンド（後続の PR を含む）の直前に印を置く文を足す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の repo で、high を別々の要件に受けた巡を 4 つ review で記録するテスト | base で落ち、tip で通る。3 巡目までは上限の文が出ず、4 巡目の出力に上限の文と block のコマンドがある |
| R2 | 手元で実物 | R1 の後に dispatch と check を回すテスト | base で落ち、tip で通る。dispatch が rc≠0 で block を言い、check が上限の ERROR を出す。high の巡が 3 つなら dispatch は通る |
| R3 | 手元で実物 | R1 の後に block し、相談役 2 段の記録を揃えて approve --by-advisor を回すテストと、人の発言つきの approve の後に review を 1 巡記録するテスト | base で落ち、tip で通る。--by-advisor が rc≠0 で人の返事が要ると言い、人の approve は通って、その後の 1 巡では上限の文が出ない |
| R4 | 手元で実物 | commands/autopilot.md の C の 5 を読み、PR を作るコマンドの直前に `PRE_PR_REVIEW_SKIP=autopilot` を置く文が、C の 5 の PR と後続の PR の両方に当たるかを見る | 文がある。後続の PR（references/after-pr.md の 3・6）を含むと読める |

- 目的の確かめ: R2

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: feature
- autopilot.py は 1500 行なので、1500 行を超えない（行を増やすなら同じ変更で減らす）
- 印 `PRE_PR_REVIEW_SKIP=autopilot` は、C の 5 で `autopilot.py check --stage pr` が通った後の PR 作成と、references/after-pr.md の後続の PR の作成にだけ付ける（評価役のレビューを記録した PR だけが、独立レビューの門を通る）
- 想定する脅威: 事故（main が文の決まりを読み落として評価役の巡を続ける）。agent が state.json を手で書き換えて数えを消す操作は扱わない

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
