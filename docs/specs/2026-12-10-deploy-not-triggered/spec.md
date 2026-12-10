# デプロイの workflow がその commit で起動しなかったとき、待ち続けずに起動しなかったと記録する

- ADR: docs/adr/2026-12-10-deploy-not-triggered.md

## 目的
spec の `- デプロイの確かめ:` に並べた workflow のうち、マージの commit が変えた path では起動しないもの（GitHub の workflow の `paths` で外れるもの）があると、`overnight.py await --kind deploy` はその workflow を「まだ起きていない」として上限（60 分）まで待ち、積む。その後は、デプロイの成功が揃わないので完了の検査が通らず、spec が block になる。12/06〜12/09 の runs.jsonl では、4 本の spec がこの形で block になった（並べた 2 つの workflow の片方が起動しない 3 本、docs とテストだけの PR で全部が起動しない 1 本）。どれも本番は壊れておらず、人が spec の自走の範囲を直して承認し直すか、手で記録を足した。

人の発言は「無駄な停止となっている箇所を修正できない？　シュッと修正したいんだが」と「その順で直して」。できあがると、起動しなかった workflow は待たずに「起動しなかった」と記録し、起動したものが全部通ればデプロイの成功として扱うので、この形では止まらなくなる。

## 要件
- R1: spec の `- デプロイの起動:` が「マージで自動」のとき、`overnight.py await --kind deploy` は、待つマージの記録の時刻から 10 分たち、待つ commit の run（並べていない workflow のものも含む）が全部終わってから 5 分たっても、spec に並べた workflow の run がその commit で 1 本も無いとき、その workflow を「起動しなかった」とし、それ以上待たない（CI の後に workflow_run で起動するデプロイを、起動前に「起動しなかった」と数えないため）。その commit の run が 0 本なら 5 分の条件は無く、10 分だけで決まる。run の終わりの時刻が読めない run があるときは「起動しなかった」にせず待つ。
- R2: R1 の後、起動した workflow が全部通れば（skip だけの run は通ったと数えない）、await は結果を success とし、出力に、起動しなかった workflow の名前を「<名前>: 起動しなかった」と出し、待ちの記録に起動しなかった名前の配列の欄を足す。
- R3: spec に並べた workflow が全部「起動しなかった」とき、await は結果を success とし、出力と待ちの記録の欄に全部の名前を出す。
- R4: R1 の条件を満たす前と、`- デプロイの起動:` が「マージで自動」でない spec（コマンドで起動するもの）と、待つ commit より前のこの spec のマージでその workflow の最後の結果が failure のままのとき（workflow ごとに、待ちの記録の落ちた名前の欄で見る。欄の無い古い記録は failure のままとみなす）は、run の無い workflow を今までどおり待つ。run が 1 本でもある workflow は、今までどおり、その run の結果で決める（落ちれば failure、走っていれば待つ）。
- R5: `--kind ci` と `--kind review` の待ちの判定は変えない。
- R6: R3 で success にした（全部が起動しなかった）commit では、朝の報告の「本番:」を「デプロイは起動しなかった（この commit の run が無い）」にする。待ちの記録の欄で読み、detail の文は読まない。

## 非目標
- workflow の `paths`・`paths-ignore` を読んで、起動するかを先に決めること（ADR 2026-12-06-records-merge-343 が退けた）
- spec の lint で `- デプロイの確かめ:` を直させること
- 起動しなかった workflow のデプロイを手で起動すること（本番のデプロイは範囲の外）
- 10 分・5 分を spec ごとに変えられるようにすること
- `- デプロイの起動:` がコマンドの spec で、並べた workflow がその commit で起動しない形（今までどおり上限まで待って積む）
- 「マージで自動」の spec に、schedule だけで起動する workflow を並べた形（R3 で success になりうる。想定する脅威に書く）
- main の取り込みの衝突の解消で、閉じた tip の後にテストの ADR の番号が変わり handoff が拒む件（12/06 の 1 本。観測 1 件。Issue #436）
- ほかの無駄な停止（main にもとからある不具合のテストで止まる件〔Issue #430〕、承認し直しを別のブランチで打つと評価役を起動できない件〔Issue #208 の 4〕）。人が決めた順で、別の spec で直す

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/overnight.py:145-164（poll）
  - メモ: deploy で run の無い workflow を、R1 の条件を満たしたら「起動しなかった」にする。gh run list の --json に updatedAt を足す。マージの記録の時刻・起動の種類・前のマージの failure は deploy_target で取って渡す。usage（15・17 行）と deploy_target の文（188 行）と all_passed の docstring（218 行）の文も合わせて直す
- 変える: plugins/spec-autopilot/references/after-pr.md（全体）
  - メモ: `--kind deploy` が起動しなかった workflow を待たないことと、exit 0 の意味を、今の文の置き換えで直す（tests/context-budget.json の上限のため字数を増やさない）
- 変える: plugins/spec-autopilot/scripts/deploy.py:419-433（deploy_view）
  - メモ: R6。待ちの記録の detail が全部「起動しなかった」の success なら、その語を返す
- 変える: plugins/spec-autopilot/scripts/overnight.py:217-233（all_passed、await_round）
  - メモ: _state（123-130 行。変えない）の skip〔GitHub が起動して skipped にした run〕と「起動しなかった」は別に扱う。起動しなかったものを ok と同じに数えず、起動したものが全部 ok か全部起動しなかったなら success にする。detail に起動しなかった名前を出す
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:235-246
- 同じ入力: databaseId、workflowName、workflowDatabaseId、updatedAt
- 手本: plugins/spec-autopilot/tests/test_records_merge.py:78
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_records_merge.py plugins/spec-autopilot/tests/test_deploy_failure.py plugins/spec-autopilot/tests/test_overnight_equivalence.py plugins/spec-autopilot/tests/test_merge_qa.py plugins/spec-autopilot/tests/test_rollback.py plugins/spec-autopilot/tests/test_carry.py plugins/spec-autopilot/tests/test_stages.py plugins/spec-autopilot/tests/test_batch_wait_readers.py -q -n auto

## 変えない挙動
- デプロイの workflow が落ちたら、await は failure を返す: plugins/spec-autopilot/tests/test_deploy_failure.py
- マージの直後に run が無いうちは、上限で timeout になる: plugins/spec-autopilot/tests/test_rollback.py
- 名前かファイル名で workflow を照らし、別の workflow の run を取らない: plugins/spec-autopilot/tests/test_overnight.py::test_await_deploy_does_not_take_a_run_of_another_workflow_file
- 記録だけのマージの前のマージの commit を待つ: plugins/spec-autopilot/tests/test_records_merge.py::test_await_deploy_waits_for_the_merge_before_a_records_only_merge

## 前提
- 目的に届く: 12/06〜12/09 の 4 本は、どれも並べた workflow のどれか（または全部）が、その commit で run を 1 本も作らなかった形で、デプロイの待ちの部分は R1〜R3 で success になる。ただし 4 本のうち 1 本は、main の取り込みの衝突の解消で ADR の番号が変わり handoff が拒んだ別の原因も持っていて、その分はこの spec では閉じない。もう 1 本に残る承認し直しの別のブランチの件は Issue #208 の 4（非目標）。workflow が起動して落ちた形・起動が R1 の時間より遅れる形は今までどおり
- 運用: /autopilot の main が、マージの後に `overnight.py await <dir> --kind deploy` を background で起動し、終わりの通知で結果を読む
  - path: plugins/spec-autopilot/references/after-pr.md:9
- 普通のやり方: GitHub は push で起動する workflow の run を、push の直後に queued か waiting の状態で作る。paths で外れた workflow は run を作らない（GitHub Docs の「Workflow syntax for GitHub Actions」の on.push.paths の節）
- 過去: ADR 2026-12-06-records-merge-343 は、記録だけの PR（docs/specs・docs/adr だけ）のマージをデプロイの確かめに数えないと決め、paths を読む案を退けた。その後の 4 本は記録だけでない PR で、この直しの外だった。gh と git grep で、起動しない workflow を扱う PR・spec は無かった
- 前提: `- デプロイの確かめ:` に並べる workflow は、マージの push か、その commit の別の workflow の後の workflow_run で起動するもの
  - 未確認: 業務の repo の spec の `- デプロイの確かめ:` に、schedule・workflow_dispatch だけで起動する workflow が並んでいないか
- 前提: deploy の待ちは、gh run list --commit で待つ commit の run を読み、並べた workflow に run が無ければ pending として待つ
  - path: plugins/spec-autopilot/scripts/overnight.py:158-164
- 前提: 待ちは、1 本は ok で残りが ok か skip なら success、上限を過ぎたら timeout
  - path: plugins/spec-autopilot/scripts/overnight.py:217-233
- 前提: 完了の検査は、待ちの記録の result が success の commit をデプロイの成功として数える
  - path: plugins/spec-autopilot/scripts/deploy.py:446

## 作り方
poll の deploy の分岐で、並べた workflow のうち run の無いものを、マージの記録の時刻から 10 分たち、その commit の run が全部終わってから 5 分たったら「起動しなかった」の状態にする。run の一覧は今も commit の全部の run を 1 回で読んでいるので、gh の呼び出しは増えない（10 分は、GitHub が push の直後に run を作るのにかかる時間より十分長く、上限の 60 分より十分短い。5 分は workflow_run が上流の終わりの後に run を作るまでの余裕）。await_round は、起動しなかったものを除いた run が全部 ok か、全部が起動しなかったなら success にし、detail に起動しなかった名前を足す。待ちの記録には、起動しなかった名前と落ちた名前の配列の欄を足し（detail の文は読まない）、完了の検査は result の success をそのまま読む（docs/adr/2026-12-10-deploy-not-triggered.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | poll が、マージから 10 分・commit の run が全部終わって 5 分を過ぎて run の無い workflow を「起動しなかった」にする | 全部 |
| R2 | await_round が、起動したものが全部 ok なら success にし、detail に名前を出す | 全部 |
| R3 | await_round が、全部起動しなかったなら success にする | 全部 |
| R4 | R1 の条件の前・起動がコマンドの spec・前のマージで failure のままの workflow・run のある workflow は今の判定のまま | 全部 |
| R5 | ci・review の分岐は変えない | 全部 |
| R6 | deploy_view が、detail が全部「起動しなかった」の success を読み分ける | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の git repo で spec のマージを記録し、記録の時刻を 11 分前に書き換える。2 つの workflow を並べ、gh の差し替えで 1 つだけ run（6 分前に終わったもの）を返して `overnight.py await --kind deploy` を回す（gh の差し替えは前の spec の QA と同じ形。GitHub の本物の run は手元で作れない） | base は timeout（--timeout-min を短く渡す）で終わり、tip はすぐ終わる |
| R2 | 手元で実物 | R1 の形で、返す 1 本の run を success にする | tip の結果が success で、detail にもう 1 つの名前と「起動しなかった」がある |
| R3 | 手元で実物 | マージの記録を 11 分前にし、run を 1 本も返さずに回す | tip の結果が success で、detail に全部の名前と「起動しなかった」がある |
| R4 | 手元で実物 | マージの記録を今にして run を返さずに回す（--timeout-min 0）。マージを 11 分前にし、ほかの workflow の run が in_progress か 1 分前に終わったものでも回す。並べた workflow の run が in_progress・failure のものでも回す。`- デプロイの起動:` をコマンドにした spec と、前のマージでその workflow が failure の spec でも、マージを 11 分前にして run を返さずに回す | run の無いものは timeout、failure は failure、in_progress は待つ。コマンドの spec と前の failure の spec は timeout |
| R6 | 手元で実物 | R3 の後に `overnight.py report <dir>` を回す | 「本番:」の行が「デプロイは起動しなかった（この commit の run が無い）」 |
| R5 | 手元で実物 | この repo の実際の PR で読み取りだけの `gh pr checks <n> --json name,bucket,link` を回し、その答えで --kind ci の await を回す | base と tip で結果が同じ |

- 目的の確かめ: R2

## 制約
- 予算: 60 分
- 大きさ: M
- 想定する脅威: 事故だけ。workflow_run で起動した run が、待つ commit でなく既定ブランチの先端の sha に付き（間に別のマージが入ったとき）、`gh run list --commit` に出ずに「起動しなかった」と数える形もある（未測）。「マージで自動」の spec に schedule だけで起動する workflow を並べたときと、GitHub の run の作成が R1 の時間より遅れたときは、起動したのに「起動しなかった」と数えてデプロイを待たずに進む。その後の check と smoke は、デプロイの後の本番を確かめないまま通りうる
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
