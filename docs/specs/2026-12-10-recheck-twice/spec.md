# 確かめ直しの巡で止まった spec を承認し直したとき、もう一度確かめ直しの巡を作る

- ADR: docs/adr/2026-12-10-recheck-twice.md

## 目的
実装の済んだ spec を承認し直すと、承認し直しは承認の時点の HEAD を残し、dispatch なしで評価役に確かめ直させる（確かめ直しの巡。ADR 2026-12-05-reapproval-recheck）。ところが、確かめ直しの巡の中で止まった spec をもう一度承認し直すと、確かめ直しの巡が作られず、評価役を起動できない。12/06 の 1 本は、1 回目の承認し直しを別のブランチの HEAD で打ったため確かめ直しの巡に入れず、HEAD を正しくして承認し直しても巡が作られなかった。実装はマージ済みで、dispatch から handoff の道も通らず、state.json を手で直すかを人に戻した（Issue #208 の 4）。

人の発言は「無駄な停止となっている箇所を修正できない？　シュッと修正したいんだが」と「その順で直して」と「許さず #208 の 4 へ」。できあがると、確かめ直しの巡で止まった spec も、承認し直せば評価役から始められる。

## 要件
- R1: 前の phase が blocked で、今の巡に dispatch が無く、今の巡が確かめ直しの巡（承認の時点の HEAD が残っている）で、tasks.md のタスクが 1 つ以上あり全部 [x] のとき、承認し直しは承認の時点の HEAD を新しく残し、確かめ直しの巡の行を出す。
- R2: 今の巡に dispatch が無く、確かめ直しの巡でもないとき、承認し直しは今までどおり確かめ直しの巡を作らない。
- R3: 今の巡に dispatch があるときと、tasks.md に [x] でないタスクがあるときの扱いは変えない。

## 非目標
- 承認し直しを別のブランチの HEAD で打つことを止めること（打った後でも、もう一度承認し直せば巡に入れるようにするのがこの直し）
- 前の巡の dispatch を持ち越す条件（ADR 2026-11-28-reapproval-carry-dispatch）を変えること
- 閉じた確かめ直しの巡と閉じていない巡を見分け、閉じた巡では作り直さないこと（12/06 の形が閉じた巡なので、見分けて止めると目的に届かない）
- 同じ worktree で順に回した記録のずれ（PR #431 で直した）と、ADR の番号が変わり handoff が拒む件（Issue #436）
- Issue #208 の 4 の残り（承認し直しで `awaits` が approved_at より後だけを読み、前の巡のマージ・デプロイの記録が数えられない件）。この直しは「確かめ直しの巡が作られない」部分だけで、#208 の 4 を閉じない（commit に `fix: #208` を書かない）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/building.py:35-49（recheck_plan）
  - メモ: 今の巡に dispatch が無くても、今の巡の recheck が残っていれば、前の巡の dispatch を閉じたことを引き継いだとみなす。同じファイルの RECHECK_NOTE（building.py:31）と docstring（building.py:36-37）は、2 回目の巡では「前の巡の dispatch を handoff が閉じた」が事実と違うので、文を合わせる（行頭の `確かめ直しの巡: ` は c-build.md:13 とテストが読むので変えない）
- 変える: plugins/spec-autopilot/tests/test_carry.py:482-489（test_next_reapproval_moves_the_recheck_head_to_history_and_counts_again）
  - メモ: 今は確かめ直しの巡の後の承認し直しで `recheck` が無く行も出ないことを assert していて、R1 と食い違う。history に前の recheck が移る半分は残し、今の巡に新しい recheck ができて行が出る形に書き換える
- 呼び出し元: plugins/spec-autopilot/scripts/building.py:67
- 別の実装: なし
- 同じ入力: recheck、dispatches、handoffs
- 手本: plugins/spec-autopilot/tests/test_carry.py:369
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_carry.py plugins/spec-autopilot/tests/test_stages.py plugins/spec-autopilot/tests/test_autopilot_cli.py -q -n auto

## 変えない挙動
- 実装の済んだ spec の最初の承認し直しは、承認の時点の HEAD を残す: plugins/spec-autopilot/tests/test_carry.py::test_reapproval_of_a_finished_spec_prints_the_recheck_line_and_keeps_the_head_at_approval
- 条件が欠けたら確かめ直しの巡を作らない: plugins/spec-autopilot/tests/test_carry.py::test_reapproval_prints_no_recheck_line_and_keeps_no_head_when_a_condition_is_missing
- 承認し直さない限り、置き場の外の commit で閉じた確かめ直しの巡は閉じたままで、評価役を止める: plugins/spec-autopilot/tests/test_carry.py::test_recheck_round_stops_the_reviewer_and_review_after_a_commit_outside_the_spec_and_says_the_round_closed
- dispatch を持ち越す承認し直しでは作らない: plugins/spec-autopilot/tests/test_carry.py::test_reapproval_that_carries_the_dispatch_prints_no_recheck_line

## 前提
- 目的に届く: 12/06 の 1 本は、2 回目の承認し直しの時点で、今の巡に dispatch が無く、1 回目の承認し直しが残した recheck があった。R1 でこの形は確かめ直しの巡になり、評価役を起動できる
- 前提: 12/06 の 1 本の state.json は、2 回目の承認し直しの時点で今の巡の recheck（tip 10cf7067…）を持っていた（1 回目の承認し直しが作ったもので、2 回目の承認し直しが history[1] に移した）
  - コマンド: `python3 -c 'import json;print(json.load(open("<12/06 の spec>/state.json"))["history"][1]["recheck"])'` → {'tip': '10cf7067…'}（その repo の worktree は repo の外の記録）
- 運用: block の後に、main が `autopilot.py approve <dir> --by-advisor`（または人の返事で `approve`）を打って承認し直す
  - path: plugins/spec-autopilot/references/stages/return.md:18-31
- 前提: recheck_plan は、前の巡の最後の dispatch を handoff が閉じていないと None を返す（今の巡に dispatch が無ければ None）
  - path: plugins/spec-autopilot/scripts/building.py:41-43
- 前提: begin は recheck_plan を呼んだ後に、recheck を含む前の巡の鍵を消す
  - path: plugins/spec-autopilot/scripts/building.py:67-70
- 前提: block と resume は recheck を消さない（消すのは begin が前の巡の鍵を pop するときだけ）
  - path: plugins/spec-autopilot/scripts/deploy.py:20-21
- 前提: 確かめ直しの巡は、承認の後に spec の置き場の外が変わったら閉じ、dispatch を打ったら handoff の道に戻る
  - path: plugins/spec-autopilot/scripts/review_rules.py:176-183
- 普通のやり方: 既にある recheck_plan の条件に、1 つ前の確かめ直しの巡を引き継ぐ分岐を足すだけで、手本は ADR 2026-12-05-reapproval-recheck の選択肢 1
- 運用: 人が決めた直す順の中で「#208 の 4」と呼んだ件は、承認し直しを別のブランチで打つと評価役を起動できない件（この spec の範囲）
  - path: docs/specs/2026-12-10-deploy-not-triggered/spec.md:26
- 過去: ADR 2026-12-05-reapproval-recheck は 4 本の同じ形を直したが、確かめ直しの巡の中で止まった spec の承認し直しは、観測が無いことを理由に非目標にし、テストで固定した（docs/specs/2026-12-05-reapproval-recheck/spec.md:22）。今回は観測があり、人が #208 の 4 へ進むよう言ったので覆す

## 作り方
recheck_plan で、今の巡に dispatch が無いときは、今の巡の recheck が残っていれば（前の確かめ直しの巡が、前の巡の dispatch を閉じたことを確かめて作ったもの）、handoff の条件を満たしたとみなし、tasks.md の条件だけを見て新しい HEAD を残す。新しい巡も、評価役が今の HEAD の全体を見ることと、承認の後に置き場の外が変われば閉じることで守られる。ただし、置き場の外の commit で閉じた巡も、block して承認し直すと、閉じた原因の commit を含む HEAD が新しい起点になり、dispatch・handoff を通らずに評価役へ戻れる（今は戻れない）。12/06 の形がこの閉じた巡なので、閉じた巡を除くと目的に届かない（docs/adr/2026-12-10-recheck-twice.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | recheck_plan が、今の巡の recheck を、閉じた dispatch の代わりに受ける | 全部 |
| R2 | recheck が無く dispatch も無ければ今までどおり None | 全部 |
| R3 | dispatch がある分岐と tasks.md の分岐は変えない | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の git repo で、実装の済んだ spec を block して承認し直し（確かめ直しの巡）、もう一度 block して HEAD を、置き場の外のファイルを変える commit で進めてから承認し直す。base と tip で approve を回し、その後に評価役の review を記録する | base は確かめ直しの行が出ず review が handoff を求めて断られ、tip は行が出て、recheck の tip が今の HEAD で、review が通り、手本（test_carry.py:426-442）と同じく merged・check・done まで進む |
| R2 | 手元で実物 | 確かめ直しの巡でない（recheck の無い）巡で、dispatch を消してから block して承認し直す | base と tip で、どちらも確かめ直しの行が出ない |
| R3 | 手元で実物 | R1 の形で、2 回目の承認し直しの前に tasks.md のタスクを [ ] にする。別に、確かめ直しの巡で dispatch を打ってから block して承認し直す | どちらも tip で確かめ直しの行が出ない（dispatch を打った巡は、handoff で閉じていなければ作らない） |

- 目的の確かめ: R1

## 制約
- 予算: 45 分
- 大きさ: M
- 想定する脅威: 事故だけ。置き場の外の commit で閉じた確かめ直しの巡は、今は dispatch・handoff を通らないと評価役へ戻れないが、この直しの後は、block して承認し直すと、閉じた原因の commit を含む HEAD が新しい起点になり、実装役を通さずに評価役へ渡る。12/06 の形を通すために要る。残る守りは、承認し直しの門（相談役 2 段か人）、評価役が今の HEAD の全体を見ること、新しい巡も承認の後に外が変われば閉じること。前の巡の間（building と blocked）に main が置き場の外へ書いた commit が見分けられないのは、最初の確かめ直しの巡でも今と同じ
- playbook: bug-fix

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
