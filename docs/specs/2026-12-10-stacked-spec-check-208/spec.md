# 同じ worktree で次の spec のブランチに進んでも、前の spec の完了の検査を PR の head で判定する

- ADR: docs/adr/2026-12-10-stacked-spec-check-208.md

## 目的
目的の spec の子を同じ worktree で順に回すと、HEAD が後の spec のブランチに進む。そのとき、前の spec の `autopilot.py check` は、今の HEAD と最後のレビューを比べ、後の spec の commit を「最後のレビューの後に変わったコード」と数える。範囲がマージを含む spec では、「今の HEAD を含むマージを確かめていない」も出す（Issue #208 の 1）。runs.jsonl では、12/05〜12/07 に 6 本の spec（config-graph の子 4 本〔PR 1752〜1755〕、cloudflare-fetch〔PR 1732〕ほか）が「記録の上のずれ」で block になった。どれも、PR のコードはレビューの後に変わっていなかった。

人の発言は「止まらないハーネスがほしい　が、散文は守られないし、仕組みで強制しないと守られない」で、その後の会話で、検査を harness の記録ではなく git・PR・CI の実際の状態から判定する方針を選んだ。できあがると、後の spec のブランチに進んだ後も、前の spec の check は、その spec の PR に実際に載っているコード（gh の PR の head）で判定し、ずれで止まらなくなる。

## 要件
- R1: spec の PR の記録（PR の head の commit とブランチ）があり、worktree の今のブランチがその PR の head のブランチと違うとき、`autopilot.py check` は「最後のレビューの後に、テスト・文書の外のコードが変わった」を、今の HEAD でなく、記録した PR の head と最後のレビューの比較で判定する（同じか、違いがテスト・文書だけなら、この ERROR を出さない）。
- R2: R1 と同じ条件で、範囲がマージを含む spec の `autopilot.py check` は、最後のマージの記録の head が最後のレビューと同じか、違いがテスト・文書だけなら、「今の HEAD を含むマージを確かめていない」の ERROR を出さない。
- R3: 今のブランチが PR の head のブランチと同じとき、spec の PR の記録が無いとき、記録に PR の head のブランチが無いとき（この直しの前に書いた記録）、HEAD が detached のときは、`autopilot.py check` は今までどおり今の HEAD で判定する。
- R4: R1 の条件で、記録した PR の head と最後のレビューの違いにテスト・文書の外のコードがあるとき、`autopilot.py check` は今までどおり「最後のレビューの後に、テスト・文書の外のコードが変わった」の ERROR を出す。
- R5: R1〜R4 の判定で、`autopilot.py check` は GitHub に問い合わせず、spec の記録と git だけを読む（Stop hook の 20 秒の予算の中で判定が出る）。
- R6: `overnight.py merged` がマージを記録するときと、`overnight.py await --kind ci` が待ちを記録するとき、記録に PR の head のブランチの名前を足す（今までの記録の値は変えない）。

## 非目標
- 承認し直しの確かめ直しの巡（recheck）と、前の巡の記録の持ち越し（Issue #208 の 4。別の spec にする）
- 評価役の起動の門（hooks/agent_gate.py）と handoff の閉じた後の検査（after_close_errors）。R1 で check が通れば、handoff を打ち直す必要が無くなる
- デプロイの workflow が、変更のパスで起動しないときの待ち（ADR 2026-12-06-records-merge-343 が別の判断をした）
- main にもとからある不具合で止まる件
- 子ごとに worktree を分ける手順

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/review_rules.py:121-132（sha_errors）
  - メモ: 比べる相手を、R1 の条件のときだけ記録した PR の head にする。待ちの記録は deploy.awaits で読む（review_rules の import は stages・deploy のまま）
- 変える: plugins/spec-autopilot/scripts/deploy.py:227-229（_merge_confirmed）
  - メモ: R1 の条件のときだけ、最後のマージの head と最後のレビューの比較で通す。scope_errors の docstring の「gh は呼ばず」は守る
- 変える: plugins/spec-autopilot/scripts/overnight.py:196-202（await_target）
  - メモ: --kind ci で、PR の head の commit と一緒にブランチの名前（headRefName）を取り、待ちの記録に残す
- 変える: plugins/spec-autopilot/scripts/overnight.py:757-763（cmd_merged）
  - メモ: マージの記録に head のブランチの名前を足す
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:731
- 呼び出し元: plugins/spec-autopilot/scripts/deploy.py:279
- 呼び出し元: plugins/spec-autopilot/hooks/stop.py:118
- 別の実装: plugins/spec-autopilot/scripts/overnight.py:650-655
  - メモ: ready が、評価役の見た sha と PR の head を、テスト・文書だけの違いまで許して比べる。同じ比べ方を使う
- 手本: plugins/spec-autopilot/scripts/overnight.py:652
- 同じ入力: headRefOid、headRefName
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_carry.py plugins/spec-autopilot/tests/test_rename_gates.py plugins/spec-autopilot/tests/test_deploy_equivalence.py plugins/spec-autopilot/tests/test_import_layers.py -q -n auto

## 変えない挙動
- 同じブランチで、レビューの後にコードを commit したら check が落ちる: plugins/spec-autopilot/tests/test_overnight.py::test_check_requires_a_review_of_the_current_code
- 範囲がマージを含む spec は、今の HEAD を含むマージを記録するまで check が落ち、マージの後の直しをマージしていなければ落ちる: plugins/spec-autopilot/tests/test_overnight.py::test_check_requires_a_merge_that_contains_head

## 前提
- 目的に届く: 「記録の上のずれ」の block のうち、check の 2 つの ERROR で止まった形（12/05〜12/07 の 6 本）は止まらなくなる。承認し直しの巡と評価役の起動の門のずれ（非目標）は残る。待ちの記録は今の巡（承認の後）の分しか読まないので、承認し直した spec で、今の巡に CI の待ちもマージも記録していなければ、今の判定のまま（R3）で止まりうる（Issue #208 の 4）
- 運用: /autopilot の main が、目的の spec の子を同じ worktree で `lineup.py next` で順に回し、前の spec の wait・done の後に check を回す（Stop hook も回す）
  - path: plugins/spec-autopilot/references/stages/prepare-a.md:43（子は親と同じ worktree に置き、ブランチを切り替えて回す）
- 普通のやり方: 変更の検証は、作業ツリーではなく PR の head の commit に結び付ける（GitHub の必須チェックは PR の head の sha で数える。pstack の shipping は判定を git patch-id で patch に結び付ける〔backnotprop/pstack の skills/poteto-mode/playbooks/shipping.md〕）
- 過去: Issue #208 の 1 が、同じ worktree の子で check が後の spec の commit を数える件を挙げた（直し方の案は、ブランチの起点から先だけを数えるか、子ごとに worktree を分ける）。目的の spec 2026-12-01-cut-needless-approvals は、#208 の 1 のうち着手の数え方だけを受け持ち、check の件を非目標にした。gh と git grep で、#208 の 1 の check を直す PR・spec は無かった
- 前提: マージを記録した後に次のブランチへ進むと、check がレビューの後の変更とマージの確認の 2 つの ERROR で落ちる
  - コマンド: `一時の git repo（tests/test_overnight.py の full_spec・make_done）で merged を記録し、別のブランチで commit して autopilot.py check` → rc=1。「最後のレビューの後に、テスト・文書の外のコードが変わった」と「範囲がマージを含むのに、今の HEAD を含むマージを確かめていない」
- 前提: check のレビューの判定は、最後のレビューの sha と今の HEAD を比べ、違いがテスト・文書だけなら通す
  - path: plugins/spec-autopilot/scripts/review_rules.py:121-132
- 前提: マージの確認は、今の HEAD が最後のマージの head に含まれるかを見る
  - path: plugins/spec-autopilot/scripts/deploy.py:227-229
- 前提: merged は、gh の PR の headRefOid をマージの記録の head に残す
  - path: plugins/spec-autopilot/scripts/overnight.py:757-763
- 前提: CI の待ちの記録は PR の番号と、待った PR の head の commit を持つ
  - path: plugins/spec-autopilot/scripts/overnight.py:284
  - path: plugins/spec-autopilot/scripts/overnight.py:200-201
- 前提: check は Stop hook から 20 秒の予算で呼ばれ、判定が出なければ Stop hook は止める側に落ちる
  - path: plugins/spec-autopilot/hooks/stop.py:54
  - path: plugins/spec-autopilot/hooks/stop.py:118
- 前提: review_rules は scripts のうち stages と deploy だけを import し、テストがそれを守らせる。待ちの記録は deploy.awaits で読める
  - path: plugins/spec-autopilot/tests/test_import_layers.py:369-372
  - path: plugins/spec-autopilot/scripts/deploy.py:643
- 前提: scope_errors は gh を呼ばず、state と git と待ちの記録だけを読む
  - path: plugins/spec-autopilot/scripts/deploy.py:273

## 作り方
GitHub に問い合わせるのは、もう gh を呼んでいる記録の時点（`overnight.py merged` と `await --kind ci`）だけにし、そこで PR の head のブランチの名前（gh の headRefName）を記録に足す。spec の PR の記録は、最後のマージの記録、無ければ最後の CI の待ちの記録とする。check の 2 つの判定（レビューの後の変更・マージの確認）は、worktree の今のブランチ（git）が記録したブランチと違うときだけ、今の HEAD の代わりに記録した PR の head（マージの記録の head、無ければ CI の待ちの記録の sha）を見る。ブランチが同じときは今までどおり HEAD を見るので、同じブランチでの未レビューの変更は今までどおり止まる。PR の head と比べる形は、マージの前の ready（overnight.py:652）がすでに使っている（docs/adr/2026-12-10-stacked-spec-check-208.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | sha_errors が、今のブランチが記録したブランチと違うとき、記録した PR の head と比べる | 全部 |
| R2 | _merge_confirmed が、同じ条件で、最後のマージの head と最後のレビューを比べる | 全部 |
| R3 | 条件に当たらないとき・記録にブランチが無いときは今の判定のまま | 全部 |
| R4 | 記録した PR の head との比較でも only_tests_and_docs を使う | 全部 |
| R5 | check は記録（state.json・awaits.jsonl）と git だけを読む | 全部 |
| R6 | merged と await --kind ci が、もう呼んでいる gh pr view で headRefName も取って記録する | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の git repo で spec を done にし、マージを記録せず `overnight.py park --kind merge` で積み、PR の CI の待ちの記録（`await --kind ci`。gh の答えは差し替え）だけを残して、別のブランチで commit して `autopilot.py check` を回す（12/05〜12/07 の 6 本のうち 5 本の形）。マージを記録した形でも回す | base では「最後のレビューの後に…」の ERROR が出て、tip ではどちらの形でも出ず rc=0 |
| R2 | 手元で実物 | R1 のマージを記録した形の repo で `autopilot.py check` を回す | base では「今の HEAD を含むマージを確かめていない」が出て、tip では出ず rc=0 |
| R3 | 手元で実物 | 同じブランチのままレビューの後にコードを commit して check を回す。ブランチの無い旧い形の記録と detached HEAD でも回す | base・tip とも「最後のレビューの後に…」の ERROR が出る |
| R4 | 手元で実物 | 別のブランチに進み、記録した PR の head をレビューの後にコードを変えた commit にして check を回す | tip でも「最後のレビューの後に…」の ERROR が出る |
| R5 | 手元で実物 | R1・R2 の check を、gh を呼ぶと失敗する差し替えで回す | tip で R1・R2 の合格基準を満たし、gh の呼び出しが 0 回 |
| R6 | 手元で実物 | この repo の実際のマージ済みの PR で、読み取りだけの `gh pr view <n> --json headRefName,headRefOid` を 1 回回し、merged と await --kind ci の記録を一時の repo で作る | 実物の gh が headRefName を返し、tip の記録に PR の head のブランチの名前がある |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- 想定する脅威: 事故だけ。main が spec のコードを PR に載せずに別のブランチへ置いても、check は PR の head で判定するので、マージされないコードは数えない（ready も PR の head を見る）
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
