# IaC の spec では、本番を戻す操作を agent にさせず人に回す

- ADR: docs/adr/2026-12-04-iac-human-rollback.md

## 目的
Terraform で既にある資源を取り込む（import する）spec を、agent が丸ごと revert すると、マージで動く apply が取り込んだ本番の資源を消す（Issue #291）。PR #258 では差分の書き方から取り込みを見分けて止めようとしたが、書き方を列挙する検査は抜け道が出続けて閉じなかった。

そこで、差分を見分けるのではなく、どの操作を agent に任せるかで線を引く。IaC の spec では、前に進むマージ（評価役が plan の件数を承認した合格基準と比べてから通るもの）は今のまま agent に任せ、本番を戻す操作（revert の PR のマージ・戻しのコマンド）は agent にさせず、人が spec に書いた手順で戻す。できあがると、夜の間に agent が IaC の本番を戻して資源を消す道が無くなり、本番が壊れたときは戻さずに止まって人に渡る。

## 要件
- R1: spec の「## 自走の範囲」の `- ロールバック:` に `手順: <人が打つ戻し方>` の形の値を書いたとき、`CLI lint` は範囲によらずそれを受ける。
- R2: 「## 制約」の `- playbook:` に iac を含む spec で、範囲がマージ以上（「マージまで」か「マージ・デプロイ・QA まで」）のとき、`- ロールバック:` が `手順:` の形でなければ、`CLI lint` は ERROR を出す。
- R3: `- ロールバック:` が `手順:` の形の spec と、`- playbook:` に iac を含む spec では、範囲によらず、`overnight.py ready --rollback`・`overnight.py merged --rollback`・`overnight.py rolled-back` は断り、ロールバックを記録しない。
- R4: R3 で戻しを断る spec で本番が良くないとき（smoke の fail・unknown、作り直しが尽きた、マージ後の予算を過ぎた、待ちの記録が読めない）、production_errors が作る文（check・Stop hook・ready・block が先頭に出す）は、戻しを求めず、spec の手順を写して `block --no-rollback` で人に渡すよう求める。
- R5: iac の playbook は、取り込みの spec の書き方（合格基準を「取り込む n・作る 0・変える 0・消す 0」にする、ロールバックを `手順:` で removed ブロックの PR にする、Terraform の版が 1.7 以上を前提に書く）を示す。

## 非目標
- 差分の書き方（import ブロック・`terraform import` の行）から取り込みを見分ける検査（PR #258 で閉じなかった）
- 戻す前に plan を回して消す件数で止める仕組み（PR #258 で閉じなかった）
- IaC の spec の範囲を「PR まで」に限ること（人の発言「マージまで任せてよい場面もある」と合わない）
- 前に進むマージと、QA の直しの後続の PR の扱いを変えること（評価役の plan の確かめを通る今のまま）
- 目的の spec の子だけロールバックの行を親と違ってよいとする緩和（子は親と同じ節のまま。Issue #284 はこの緩和が戻らない限り起きない）
- test という名前のディレクトリの IaC を評価の後に変えたときの扱い（Issue #293。別の判定の直し）
- 軽量フローの扱い（保護 path が `*.tf` などを止め、ロールバックは revert の PR だけのまま）
- `gh pr merge` を machine で止める hook（前に進むマージと同じく、ready の門で止める今の作りのまま）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/deploy.py:51-57（REVERT、rollback_cmd）
- 変える: plugins/spec-autopilot/scripts/deploy.py:93-104（SHAPE_CHECKS）
- 変える: plugins/spec-autopilot/scripts/deploy.py:151-156（scope_lint）
- 変える: plugins/spec-autopilot/scripts/deploy.py:456-490（production_errors）
- 変える: plugins/spec-autopilot/scripts/overnight.py:583-596（ready_rollback）
- 変える: plugins/spec-autopilot/scripts/overnight.py:636-643（cmd_merged）
- 変える: plugins/spec-autopilot/scripts/overnight.py:753-763（declared_rollback）
- 変える: plugins/spec-autopilot/references/playbooks/iac.md（全体）
- 変える: plugins/spec-autopilot/templates/spec.md（全体）
- 変える: plugins/spec-autopilot/references/after-pr.md（全体）
- 変える: plugins/spec-autopilot/tests/context-budget.json（全体）
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:580
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1192
- 呼び出し元: plugins/spec-autopilot/hooks/stop.py:90
- 別の実装: plugins/spec-autopilot/scripts/light_rules.py:135
- 手本: plugins/spec-autopilot/scripts/playbooks.py:6（`- playbook:` の行の読み方）
- 同じ入力: ロールバック
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_context_budget.py plugins/spec-autopilot/tests/test_rollback.py plugins/spec-autopilot/tests/test_deploy_equivalence.py plugins/spec-autopilot/tests/test_deploy_failure.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_light.py -q -n auto

## 変えない挙動
- ロールバックが revert の PR の spec は、ready --rollback と merged --rollback で戻せる: plugins/spec-autopilot/tests/test_rollback.py::test_ready_rollback_takes_a_revert_after_another_change_to_the_same_file
- ロールバックがコマンドの spec は、rolled-back で戻しを記録できる: plugins/spec-autopilot/tests/test_rollback.py::test_a_rollback_by_command_restores_after_a_passing_smoke
- 範囲・ロールバックの形の誤りの文は、手順の形を足した分のほかは今のまま（このテストの bad_rollback の期待値は、手順の形を足した文に更新する。ほかの期待値は変えない）: plugins/spec-autopilot/tests/test_deploy_equivalence.py::test_scope_lint_returns_what_it_returned_before_the_split
- 軽量フローは、agent が書いたロールバックのコマンドを受けない: plugins/spec-autopilot/tests/test_light.py::test_approve_refuses_deploy_or_rollback_commands_nobody_has_seen
- iac を含まない spec は、ロールバックの値を今と同じに受け、壊れたときは今と同じく戻しを求める: plugins/spec-autopilot/tests/test_deploy_failure.py

## 前提
- 目的に届く: agent が IaC の spec の本番を戻したと記録する道（ready・merged・rolled-back の 3 つ）は、範囲によらず閉じる。main が iac を playbook に書かずに IaC を変える spec は、承認のときに人が playbook の行を見て止める（機械では見分けない）。ready を通さずに `gh pr merge` を打つ道は、前に進むマージと同じく残る。plan の合格基準を人が unverified で承認した IaC の spec は、前に進むマージも plan を見ずに通る（承認のときに人が先頭で見る今の例外のまま）。IaC の本番が壊れたときは、朝まで壊れたままになりうる（block で人に知らせる）
- 運用: /autopilot の main が、IaC の spec の承認のときに `手順:` のロールバックを書き、本番が壊れたら block で人に渡す。人は朝の報告の先頭の no_rollback を読み、spec の手順で戻す
  - URL: https://github.com/yamaguchi-tk/spec-autopilot/issues/291
  - path: plugins/spec-autopilot/scripts/autopilot.py:1190-1192（block は本番が良くないとき --no-rollback を求める）
- 普通のやり方: Terraform で取り込んだ資源を管理から外すときは、resource を消すのではなく removed ブロック（lifecycle の destroy = false）で state から外す（出典 https://developer.hashicorp.com/terraform/language/resources/syntax#removing-resources ）
- 過去: PR #258 で取り込みの見分け・revert だけを人に回す・戻す前の plan の 3 案を試し、閉じずに外した（Issue #291 に理由がある）。外す前の実装は commit a3cc906c の branch にある。gh pr list と git grep で、Issue #291 を直す PR・spec がほかに無いことを確かめた（当たったのは元の PR #258 だけ）
- 前提: ロールバックの値の形は、revert の PR の既定の文と「コマンド:」の 2 つだけを受ける
  - path: plugins/spec-autopilot/scripts/deploy.py:100-101
- 前提: 範囲が「マージまで」の spec は、マージの後に smoke もロールバックも回さず done に進む
  - path: plugins/spec-autopilot/scripts/deploy.py:440-441（範囲が「マージ・デプロイ・QA まで」でなければ本番の状態を持たない）
- 前提: 本番が良くないときの戻し方の文は production_errors で作り、check・Stop hook・ready・block・wait がそれを読む。ほかに、Stop hook の読めない記録の文・block の断りの文・ready の断りの文・after-pr.md の 5 が、戻しを求める文を自分で持つ
  - path: plugins/spec-autopilot/scripts/deploy.py:456-463
  - path: plugins/spec-autopilot/hooks/stop.py:96
  - path: plugins/spec-autopilot/scripts/autopilot.py:1194
  - path: plugins/spec-autopilot/scripts/overnight.py:559
  - path: plugins/spec-autopilot/references/after-pr.md:24
- 前提: agent が本番を戻したと記録する入口は、ready --rollback・merged --rollback・rolled-back の 3 つ
  - path: plugins/spec-autopilot/scripts/overnight.py:555-556
  - path: plugins/spec-autopilot/scripts/overnight.py:636-643
  - path: plugins/spec-autopilot/scripts/overnight.py:743
- 前提: 軽量フローは *.tf などの変更を保護 path として止め、ロールバックは revert の PR だけを許す
  - path: plugins/spec-autopilot/scripts/light_rules.py:13
  - path: plugins/spec-autopilot/scripts/light_rules.py:135

## 作り方
deploy.py に `手順:` の形（`^手順:[ \t]*(\S.*?)[ \t]*$`）を足し、それを読む関数（human_rollback。値があれば手順の文、無ければ None）を置く。SHAPE_CHECKS のロールバックは 3 つ目の形として受ける。scope_lint は、「## 制約」の `- playbook:` の名前に iac があり、範囲がマージ以上で、ロールバックが手順の形でなければ ERROR を足す（playbook の行の読み方は playbooks.py の LINE に合わせ、名前は `、` で分ける）。戻しを断るかは 1 つの関数（agent が戻せないか: 手順の形か、playbook に iac）で決め、ほかはそれを呼ぶ。

production_errors は、戻しを断る spec では戻し方の文を「戻さずに、spec の手順（<手順>）を `block --no-rollback` に写して人に渡す」にする。本番の状態の判定（壊れた・確かめていない・予算を過ぎた）は変えない。block の門は今のまま --no-rollback で通る。

Stop hook の読めない記録の文・block の断りの文・ready の断りの文は変えない（どれも「戻すか、戻せない理由を --no-rollback に書く」の 2 択か、production_errors の文を先頭に出すだけで、戻しを強いない）。overnight.py の ready_rollback・cmd_merged の --rollback・declared_rollback は、戻しを断る spec なら「ロールバックは人が打つ手順なので、agent は戻さない。block --no-rollback で人に渡す」と言って断る。

iac.md に取り込みの spec の節を足し、テンプレートの spec.md のロールバックの説明と after-pr.md の 5 に手順の形を足す。context-budget.json の上限は、直した後の字数に上げる（PR 本文に理由を書く）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | deploy.py に手順の形を足し、SHAPE_CHECKS が受ける | 全部 |
| R2 | scope_lint が playbook の名前と範囲（マージ以上）とロールバックの形を見て ERROR を足す | 全部 |
| R3 | 戻しを断るかを決める関数を置き、ready_rollback・cmd_merged・declared_rollback がそれで断る | 全部 |
| R4 | production_errors の文を、戻しを断る spec では block --no-rollback を求める文にする | 全部 |
| R5 | iac.md に取り込みの spec の節を足す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の git repo に、範囲が「マージまで」と「マージ・デプロイ・QA まで」で `- ロールバック: 手順: removed ブロックで state から外す PR をマージする` の spec を作り、`CLI lint` を回す | ロールバックの形の ERROR が出ない |
| R2 | 手元で実物 | 一時の git repo に、playbook が iac で、範囲が「マージ・デプロイ・QA まで」「マージまで」「PR まで」、ロールバックが revert の PR・コマンド・手順の spec を作り `CLI lint` を回す。playbook が feature のものも回す | iac かつ範囲がマージ以上で、ロールバックが revert の PR かコマンドのものだけ ERROR が出る |
| R3 | 手元で実物 | 手順の形の spec と、playbook が iac で範囲が「マージまで」の spec を building にし、gh を偽物に替えて ready --rollback・merged --rollback・rolled-back を回す | どちらの spec でも 3 つとも rc が 0 でなく、state.json の merges・rolled_back にロールバックの記録が増えない |
| R4 | 手元で実物 | 手順の形の spec でマージの後に smoke の fail を記録し、`CLI check`・Stop hook・ready（--rollback 無し）を回し、続けて block を --no-rollback 付きと無しで回す | check・Stop hook・ready・block の断りの文の先頭が、戻しを求めず手順と block --no-rollback を言う。block は --no-rollback 付きだけ通る |
| R5 | 手元で実物 | iac.md を読み、R1・R2 の lint の判定と突き合わせる | 合格基準の形・`手順:` のロールバック・版の前提が書いてあり、書いた例の spec が lint を通る |

- 目的の確かめ: R3

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: feature
- 想定する脅威: main が承認の後に revert の PR を作り、ready を通して IaC の本番を戻す（取り込んだ資源を消す）。範囲が「マージまで」の spec でも同じ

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
