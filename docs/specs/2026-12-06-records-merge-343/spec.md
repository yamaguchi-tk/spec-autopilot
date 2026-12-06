# 記録だけの PR のマージを、デプロイの確かめの「最後のマージ」に数えない

- ADR: docs/adr/2026-12-06-records-merge-343.md

## 目的
人の発言（順に）:「3は判定の不具合と不安定なテストを実施」「順次実施して」「特段予定通りだったら自律で進めて」。直す Issue は #343。

観測した事実: 2026-11-28〜12-05 に、範囲が「マージ・デプロイ・QA まで」の spec が、デプロイの確かめを数えられずに block になった（業務の repo の 3 本で 4 件。Issue #343）。実装の PR のマージでデプロイが成功していても、その後に記録だけの PR（spec・qa.md・証拠だけを変える PR）をマージすると、デプロイの確かめが見る「最後のマージ」が記録の PR に移る。記録の PR ではデプロイの workflow が paths の条件で起動しないので、確かめが「分からない」のまま done に届かない。

できあがったら、記録だけの PR をマージしても、デプロイの確かめは、その前のデプロイの対象を変えたマージの commit のデプロイを数える。

## 要件
- R1: `overnight.py merged <dir> --pr <n>` で記録するマージのうち、PR の変更したファイルが全部 `docs/specs/` か `docs/adr/` の下にあり、移動（rename）を含まないと確かめられたものを、`overnight.py merged` は記録だけのマージとして扱う。確かめられないマージは、今のとおり普通のマージとして扱う。
- R2: 記録だけのマージより前に、記録だけでないマージがあるとき、デプロイの確かめ（`overnight.py await <dir> --kind deploy` が待つ commit、`autopilot.py check` の「最後のマージの commit のデプロイの成功」、段がデプロイ後の要件の証拠の `- commit:` に求める sha、デプロイの待ちの上限で段を免除するときの commit、deploy の park で段を免除するときの「最後のマージの後に積んだか」、朝の報告のデプロイの記録）は、記録だけでない最後のマージの commit を使う。本番の状態（smoke で確かめたか・戻した後か）は、記録だけのマージで「分からない」に戻らない。マージが全部記録だけのときと、記録だけのマージが無いときは、今のとおり最後のマージの commit を使う。

## 非目標
- 「今の HEAD を含むマージを確かめた」の判定を変えること（最後のマージのままにする）
- デプロイの起動が「なし（マージした commit で QA）」の spec の QA の起点を変えること
- デプロイの workflow の paths の条件を読むこと
- deploy 以外（merge・qa）の park の「最後のマージの後に積んだか」の数え方を変えること
- 記録だけかを決める置き場を `docs/specs/`・`docs/adr/` の外に広げること
- 版数を上げること（ほかの直しと合わせて、最後に版数だけの PR で上げる）
- 不安定なテストを直すこと（Issue #210・#28 は別の spec で扱う。#249 は main で直っている）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/overnight.py:713-760（cmd_merged）
  - メモ: 730 行で gh から files と changedFiles をもう読んでいる。entry に記録だけかを足す
- 変える: plugins/spec-autopilot/scripts/overnight.py:159-171（deploy_target）
- 変える: plugins/spec-autopilot/scripts/deploy.py:335-363（deploy_view、deploys_of_last_merge）
- 変える: plugins/spec-autopilot/scripts/deploy.py:365-376（stage_errors）
  - メモ: デプロイの段がある spec だけ、stages.check に渡す sha を記録だけでない最後のマージにする。no_deploy の spec は今のまま
- 変える: plugins/spec-autopilot/scripts/deploy.py:379-397（going_back、_merge_events）
  - メモ: 記録だけのマージを、本番の中身を変えた記録に数えない
- 変える: plugins/spec-autopilot/scripts/deploy.py:651-662（exempt_kinds）
  - メモ: deploy の待ちの上限の sha の比べ方と、deploy の park の比べ方（記録だけでない最後のマージの位置）を変える。merge・qa の park は変えない
- 呼び出し元: plugins/spec-autopilot/scripts/deploy.py:237-253
  - メモ: _after_deploy_errors が deploys_of_last_merge を読む。qa_origins（282-287 行）は stage_errors（368 行）が読む
- 同じ入力: merges
- 手本: plugins/spec-autopilot/tests/test_deploy_failure.py:55-84（test_check_rejects_a_failed_deploy_of_the_last_merge）
  - メモ: 偽の gh でマージとデプロイの待ちを記録して check を回すテストの形を借りる
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_deploy_failure.py plugins/spec-autopilot/tests/test_merge_qa.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_deploy_equivalence.py plugins/spec-autopilot/tests/test_carry.py plugins/spec-autopilot/tests/test_small_fixes_2.py plugins/spec-autopilot/tests/test_rollback.py plugins/spec-autopilot/tests/test_consent.py plugins/spec-autopilot/tests/test_overnight_equivalence.py plugins/spec-autopilot/tests/test_batch_wait_readers.py -q -n auto

## 変えない挙動
- 最後のマージの commit のデプロイが失敗したら check が落ちる: plugins/spec-autopilot/tests/test_deploy_failure.py::test_check_rejects_a_failed_deploy_of_the_last_merge
- デプロイの起動が「なし」の spec は、最後のマージの記録を QA の起点にする: plugins/spec-autopilot/tests/test_merge_qa.py
- 今の HEAD を含むマージを確かめないと check が落ちる: plugins/spec-autopilot/tests/test_carry.py::test_check_of_a_spec_that_carried_nothing_still_asks_for_the_merge_after_a_spec_only_commit

## 前提
- 目的に届く: 観測した 4 件のうち、最後のマージが記録だけの PR だった件はこの直しで数えられるようになる。デプロイの確かめに並べた workflow が、spec が変えた path で起動しない件（Issue の 2 つ目の要旨）は、記録だけの PR が原因でなければ残る
- 運用: なし（判定を直すだけで、人や main が続けて行う作業は増えない）
- 普通のやり方: なし（この plugin の state.json の中の決まりで、外の慣行は当たらない）
- 前提: 今のデプロイの確かめは、最後のマージの sha と同じ sha のデプロイの成功だけを数える。実装の PR のマージでデプロイが成功しても、その後に記録だけの PR をマージすると数えない
  - コマンド: `python3 -I - <一時のディレクトリ>` → `[]`
  - メモ: PR 10 のマージの sha でデプロイの成功を awaits.jsonl に書き、merges に PR 10 と PR 11 を並べて deploy.deploys_of_last_merge を呼んだ
- 前提: merged は gh pr view で files と changedFiles を読んでいる。gh の files は件数に上限があるので、changedFiles と数が違えば記録だけとは決めない
  - path: plugins/spec-autopilot/scripts/overnight.py:730
- 前提: 記録だけかは state.json のマージの記録に残せば、デプロイの確かめの読み手（deploy.py・overnight.py）が gh を呼ばずに読める。check は gh を呼ばない
  - path: plugins/spec-autopilot/scripts/deploy.py:256-257
- 前提: 段がデプロイ後の要件の証拠は、頭の `- commit:` が最後のマージの sha と同じことを求められる。記録だけのマージが最後に来ると、実装のマージの sha で書いた証拠が落ちる
  - path: plugins/spec-autopilot/scripts/deploy.py:365-371
  - path: plugins/spec-autopilot/scripts/stages.py:471-472
- 前提: 本番の状態は、マージの記録が 1 件増えるごとに「分からない」に戻る。記録だけのマージの後は「本番を smoke で確かめていない」が出る
  - path: plugins/spec-autopilot/scripts/deploy.py:391-396
  - path: plugins/spec-autopilot/scripts/deploy.py:422-426
- 前提: 範囲がマージ以上の spec は、記録の PR も自走の中（building）で `overnight.py merged` に記録する。done の後のマージの記録は、範囲が「PR まで」の spec だけが受ける
  - path: plugins/spec-autopilot/scripts/overnight.py:716-721
- 前提: gh の files は、ファイルごとに移動先の path と changeType（RENAMED など）を返し、移動元の path は返さない。`src/x` を `docs/specs/x` に移す PR は、path だけを見ると記録だけに見える
  - コマンド: `gh pr view 354 --json files,changedFiles` → files の各行に path・additions・deletions・changeType がある
- 前提: deploy の park は、積んだ時点のマージの数を持ち、段を免除するのは今のマージの数と同じときだけ。park の後に記録だけの PR をマージすると、免除が外れる
  - path: plugins/spec-autopilot/scripts/deploy.py:656
- 過去: Issue #343 を直す PR・spec は無かった（gh pr list --search 343、docs/specs の git grep で確かめた）

## 作り方
cmd_merged が、gh から読んだ files の path が全部 `docs/specs/` か `docs/adr/` の下で、files に changeType が RENAMED のものが無く、files の数が changedFiles と同じなら、state.json のマージの記録に `"records_only": true` を足す（files が欠けたら足さない）。deploy.py に、記録だけでない最後のマージを返す関数（無ければ最後のマージ）を足し、deploy_target・deploys_of_last_merge・deploy_view・stage_errors（デプロイの段がある spec だけ）・exempt_kinds のデプロイの待ちの上限の sha の比べ方で、merges[-1] の代わりに使う。exempt_kinds の deploy の park は、積んだ時点のマージの数が、記録だけでない最後のマージの位置以上なら免除する。_merge_events と going_back は、記録だけのマージを数えない。今の HEAD を含むかの確かめ・no_deploy の QA の起点・park の数え方は merges[-1] のままにする（docs/adr/2026-12-06-records-merge-343.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | cmd_merged が files と changedFiles から記録だけかを決め、マージの記録に足す | 全部 |
| R2 | 記録だけでない最後のマージを返す関数を足し、デプロイの確かめの 5 か所で使い、本番の状態の読み手から記録だけのマージを外す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 実物の `gh pr view --json files,changedFiles` で、この repo のマージ済みの docs/specs だけの PR とコードを含む PR の形を読む。その形をまねた偽の gh で、docs/specs の下だけを変えた PR、docs/specs とコードを変えた PR、コードを docs/specs の下へ移した PR、files が changedFiles より少ない PR をマージ済みにして、`overnight.py merged` を回し、state.json のマージの記録を読む | docs/specs の下だけの PR だけが記録だけになり、ほかの 3 つはならない |
| R2 | 手元で実物 | 偽の gh で、実装の PR のマージとそのデプロイの成功を記録し、続けて記録だけの PR をマージして、`overnight.py await --kind deploy` の待つ commit と `autopilot.py check` を回す。マージが記録だけの PR 1 本だけのときと、記録だけの PR が無いときも回す | base では check が「最後のマージの commit のデプロイの成功を確かめていない」で落ち、tip では実装の PR のマージの commit を待ち、その成功を数えて通る。記録だけの PR 1 本だけ・記録だけの PR が無いときは、今のとおり最後のマージの commit を使う。デプロイ後の要件の証拠を実装の PR のマージの sha で書き、smoke を記録してから記録だけの PR をマージしても、check は証拠と本番の確かめで落ちない。deploy を park で積んだ後に記録だけの PR をマージしても、段の免除は外れない |

- 目的の確かめ: マージ後（業務の repo で、範囲が「マージ・デプロイ・QA まで」の spec が記録だけの PR をマージした後、デプロイの確かめで block にならないことを runs.jsonl の block の理由で見る）

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: bug-fix
- 想定する脅威: デプロイの確かめの判定を変える。記録だけのマージを外すのは、変えたファイルが全部 spec と ADR の置き場の下にあるときだけで、gh の files が欠けたら外さない（止める側）。本番に出る変更を含むマージを記録だけと読むと、デプロイを確かめずに通るので、置き場を広げない

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時の git repo・偽の gh と、この worktree の plugin
- QA の書き込み先: 手元の一時の repo と、spec のディレクトリの evidence だけ
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
