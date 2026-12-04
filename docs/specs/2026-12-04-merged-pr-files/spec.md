# done の後の merged は、PR が変えたファイルでこの spec の PR かを見分ける

- ADR: docs/adr/2026-12-04-merged-pr-files.md

## 目的
範囲が「PR まで」の spec は、done の後に人がマージし、`overnight.py merged <dir> --pr <n>` でマージの時刻を記録する（runs.jsonl の「done からマージまでの分」になる）。今の見分け方は「head が評価役の見た commit を含むか、spec の置き場の外が同じか」で、次の 2 つが起きる。

- Issue #285: 後に積んだ別の spec の PR を渡すと、head が評価役の commit を含むので、この spec のマージとして記録してしまう（分が別の PR のマージの時刻に引っ張られる）
- Issue #279: stacked PR に分けたとき、最後でない PR の head はファイルの一部しか持たないので、いつも ERROR になる。しかも文が「この spec の PR か、head を fetch したかを確かめる」と言い、原因を取り違えさせる

できあがると、別の spec の PR は断られ、stacked PR はどの 1 本も記録でき、断るときは本当の理由を言う。

## 要件
- R1: done の後の merged で、PR が変えたファイルに、この spec が起点から評価役の commit までに変えていない code のファイル（テストと `docs/` の下を除く）があるとき、merged は ERROR を出し、そのファイルの名前と「後に積んだ別の spec の PR でないかを確かめる」を言い、記録しない。
- R2: done の後の merged で、PR が変えたファイルに、この spec が起点から評価役の commit までに変えたファイルが 1 つも無いとき、merged は ERROR を出し、記録しない。
- R3: stacked PR の最後でない PR（head が評価役の commit を含まず、この spec が変えたファイルの一部だけを、評価役の commit と同じ中身で変える）を渡したとき、merged はその PR を記録し、unreviewed の印を付けない。
- R4: PR が変えた code のファイルのどれかの中身が、head と評価役の commit で違うとき（done の後の直し・revert）、merged は記録し、unreviewed の印を付ける。Update branch で既定のブランチを取り込んだだけの head（PR が変えたファイルの中身は評価役の commit と同じ）には印を付けない。
- R5: PR が変えたファイルを全部は読めないとき、merged は ERROR を出し、全部を読めないので見分けられないことを言い、記録しない。
- R6: PR の head の中身を確かめられないとき、merged は ERROR を出し、確かめられない理由と打ち直し方を言い、記録しない。

## 非目標
- 自走中（building）の merged の受け方（今のまま）
- 別の spec の PR が、この spec が変えたファイルだけを変える場合を見分けること（R4 の unreviewed の印で残る）
- runs.jsonl の行の形と、stacked PR を最後のマージまでで数える数え方（今のまま）
- gh の 100 件の上限を、ページ送りで取り切ること（R5 で断る）
- done の後の直しで、この spec が変えていない code のファイルを足した PR を記録すること（R1 で断る。人が別の spec の PR でないと分かっていれば、記録せずに進める）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/overnight.py:616-674（cmd_merged）
- 呼び出し元: なし
- 手本: plugins/spec-autopilot/scripts/stages.py:201-206（only_tests_and_docs。is_code でテストと docs を除く）
- 手本: plugins/spec-autopilot/scripts/light.py:74（起点が無ければ空の木から数える）
- 手本: plugins/spec-autopilot/scripts/autopilot.py:377-392（main_only。既定のブランチを取り込んだだけのファイルを除く）
- 変える: plugins/spec-autopilot/tests/test_after_done.py:14-17（merged_after）
  - メモ: 偽の gh の応答に files（`[{"path": ...}]`）と changedFiles を足し、既定でこの spec が変えたファイルを返す。217・264・290 行目のテストは、R6・R4・R3 の形に書き換える
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_after_done.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_rollback.py plugins/spec-autopilot/tests/test_merge_qa.py -q -n auto

## 変えない挙動
- done の前より前にマージした PR は断る: plugins/spec-autopilot/tests/test_after_done.py::test_merged_after_done_refuses_a_merge_before_done
- apply を記録した後のマージは断る: plugins/spec-autopilot/tests/test_after_done.py::test_merged_after_done_refuses_a_merge_after_the_apply_was_recorded
- 範囲が「PR まで」でない spec の done の後のマージは断る: plugins/spec-autopilot/tests/test_after_done.py::test_merged_after_done_is_only_for_a_spec_whose_scope_is_pr
- done の後の merged は runs.jsonl に 1 行書く（偽の gh の応答に files と changedFiles を足した merged_after で回す）: plugins/spec-autopilot/tests/test_after_done.py::test_merged_after_done_writes_a_row
- 自走中の merged は、マージされていない PR を断る: plugins/spec-autopilot/tests/test_overnight.py::test_merged_refuses_an_unmerged_pr
- 自走中の merged は、同じ PR の打ち直しを記録済みとして通す: plugins/spec-autopilot/tests/test_overnight.py::test_merged_is_idempotent

## 前提
- 目的に届く: 別の spec の PR が、この spec が変えた code のファイルだけを変えるときは見分けられず、unreviewed の印を付けて記録する（R4）。100 を超えるファイルを変えた PR は記録できない（R5）
- 運用: 範囲が「PR まで」の spec を人がマージした後、/autopilot の main が `overnight.py merged <dir> --pr <n>` を打つ（stacked PR は全部のマージを記録してから applied を打つ）
  - path: plugins/spec-autopilot/references/stages/c-build.md:24
- 普通のやり方: なし（この plugin の固有の記録）
- 過去: PR #258 の独立レビューで #285・#279 が見つかった。gh pr list と git grep で、#285・#279 を直す PR・spec がほかに無いことを確かめた（#279 の番号で当たったのは、行番号の 237-279 を書いた別の spec と PR #232 だけ）
- 前提: done の後の merged は、評価役の commit を含む head か、spec の置き場の外が同じ head だけを受ける
  - path: plugins/spec-autopilot/scripts/overnight.py:648-655
- 前提: 起点から評価役の commit までに変えたファイルは、state.json の start と reviews の最後の sha で引ける（新しく作る repo では start が無い）
  - path: plugins/spec-autopilot/scripts/autopilot.py:902
  - path: plugins/spec-autopilot/scripts/overnight.py:641
- 前提: 起点から評価役の commit までの差分には、spec のブランチに既定のブランチを取り込んだ分が混ざりうる。main_only がその分を返す
  - path: plugins/spec-autopilot/scripts/autopilot.py:377-392
- 前提: origin/main で、別の spec の commit を積んだ head を渡すと記録し、stacked PR の 1 本目（評価役の commit を含まず、ファイルの一部だけを持つ head）を渡すと原因を取り違える文で断る
  - コマンド: `一時のテスト（test_after_done の done_spec の後に b.js の commit を積み、merged --pr 99）` → rc 0、「merged: PR 99 …（unreviewed）」
  - コマンド: `一時のテスト（core.js と ui.js を変えた spec を done にし、core.js だけの orphan の commit を head にして merged --pr 11）` → rc 1、「head が、評価役が見た commit（…）を含まず、spec の置き場の外も同じでない（この spec の PR か、head を fetch したかを確かめる）」
- 前提: PR の変えたファイルの一覧は、base と head の分岐点からの差分で、Update branch で既定のブランチを取り込んだ後や、stacked PR の base を付け替えた後も、PR 自身の変更だけを返す
  - URL: https://docs.github.com/en/rest/pulls/pulls#list-pull-requests-files
  - 未確認: Update branch の後の PR で files を引いて確かめてはいない（GitHub の PR の差分は三点の比較で、base の変更を含まないことに頼る）
- 前提: `gh pr view --json files` は 100 件で切り、`changedFiles` は全部の数を返す
  - コマンド: `gh pr view 238 --json files -q '.files|length'` → 100（changedFiles は 219）

## 作り方
cmd_merged の done の枝の見分け（head が評価役の commit を含むか・置き場の外が同じか）を、PR が変えたファイルの比べ方に置き換える。この spec が変えたファイルは、spec が統合先に入る前の `overnight.py handoff` で、その時点の HEAD について `git diff --name-only <start か空の木>..HEAD` から autopilot.main_only（取り込んだ・載せ替えた既定のブランチだけが変えたファイル）を除いて引き、handoffs の行に残す。merged は評価役の sha と同じ sha の handoffs の行の記録を使い、記録が無ければ断る（docs/adr/2026-12-04-merged-pr-files-at-handoff.md）。PR が変えたファイルは `gh pr view <n> --json files,changedFiles` の files の path で取り、files の件数が changedFiles より少なければ（gh は 100 件で切る）断る（R5）。PR のファイルのうち code のもの（stages.is_code）がこの spec のファイルに無ければ断り（R1）、PR のファイルとこの spec のファイルに重なりが無ければ断る（R2）。unreviewed は、PR が変えた code のファイルを `git diff --quiet <評価役の sha> <head> -- <ファイル>` で比べ、違えば付ける（R4。R3 は同じなので付かない）。head が手元で読めなければ（rev-parse で引き当てられなければ）、head を fetch するよう言って断る（R6）。git の引数は、今の same_outside_as と同じく rev-parse で引き当てた sha と `--` の後のパスだけを渡し、PR のファイル名は PR の作者が決められるので `git --literal-pathspecs` で渡す（`:(...)` や glob で比べる対象を変えさせない）。test_after_done.py の merged_after は、偽の gh の応答に files と changedFiles を足す。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | PR の code のファイルのうち、この spec のファイルに無いものを集め、あれば名前を出して断る | 全部 |
| R2 | PR のファイルとこの spec のファイルの重なりが空なら断る | 全部 |
| R3 | head が評価役の commit を含むかを見ず、ファイルの比べ方だけで受ける | 全部 |
| R4 | PR の code のファイルを評価役の sha と head で比べ、違えば unreviewed | 全部 |
| R5 | gh の files の件数が changedFiles より少なければ断る | 全部 |
| R6 | head を git cat-file で確かめ、読めなければ断る | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の git repo で spec を done にし、別の code のファイルの commit を積んだ head と、その files を偽の gh に返させて merged を回す | base で rc 0 で記録し、tip で rc 1・ファイル名と別の spec の文が出て、merges が増えない |
| R2 | 手元で実物 | 同じ repo で、この spec と重ならないテストのファイルだけを変えた PR の files を返させて merged を回す | base で rc 0 で記録し、tip で rc 1、merges が増えない |
| R3 | 手元で実物 | spec が 2 つの code のファイルを変えて done にし、片方だけを同じ中身で持つ commit を head と files にして merged を回す | base で rc 1、tip で rc 0・unreviewed が無い |
| R4 | 手元で実物 | 評価の後に spec のファイルを変えた head と、既定のブランチの別のファイルを取り込んだだけの head で merged を回す | 前者は unreviewed が付き、後者は付かない |
| R5 | 手元で実物 | 実物の gh で、マージ済みの PR に `gh pr view 238 --json files,changedFiles` を回して形（`{files:[{path}],changedFiles:n}`）と件数を確かめ、その形で偽の gh に files 2 件・changedFiles 3 を返させて merged を回す | 実物の files が 100 件・changedFiles が 219。偽の gh で rc 1、全部を読めない文が出て、merges が増えない |
| R6 | 手元で実物 | 手元に無い sha を headRefOid に返させて merged を回す | rc 1、fetch の文が出て、merges が増えない |

- 目的の確かめ: R1

## 制約
- 予算: 30 分
- 大きさ: S
- playbook: bug-fix
- 想定する脅威: 別の spec の PR の番号を渡し違えて、この spec の done からマージまでの分を誤って記録する。PR の作者が pathspec の魔法の形（`:(exclude)…`・glob）のファイル名で比べる対象を変え、unreviewed の印を外す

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
