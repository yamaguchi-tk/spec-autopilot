# 振り分け役を表と原則の索引だけにし、「規則は仕組みにする」の原則を置く

- ADR: docs/adr/2026-12-02-handbook-router.md

## 目的
目的の spec「/autopilot の手順書を、振り分け役・段ごとのファイル・原則に分ける」（docs/specs/2026-12-02-handbook-router）の子。親の目的は、175 行・約 93KB の `commands/autopilot.md` を、main が今の段のファイルだけを読めばよい形に分けることで、利用者は合格の条件に「Fable の形で」（対応表・新版での実走・マージ後の 5 本の比較）を選び、マージ後は「悪化時だけ戻す」と決めた。この子は、振り分け役を phase の表と原則の索引への 1 行にし、原則の索引と、利用者が「作る」と決めた「規則は仕組みにする」の原則のファイルを置き、問いの書き方を読む規則を原則へ動かす。

## 要件
- R1: `commands/autopilot.md` が、頭の CLI の書き方・工程の表（段・人・成果物・機械の検査）・利用者の CLAUDE.md の安全規則を優先する 1 文と、phase（discovery・queued・building・wait・blocked・done）と軽量フローごとに次に読む段のファイルを示す表と、原則の索引への 1 行と、前の子が残した段の見出しとその下の「読む」の 1 行だけを持ち、150 行以下・16,000 バイト以下になる。
- R2: 原則の索引（`references/principles/index.md`）が、原則のファイル 3 本（asking.md・no-waiting.md・rules-as-code.md）と `references/advisor-rule.md` と `commands/spec.md` の「## 問いの書き方」を 1 行ずつ指し、振り分け役の「人に問う・示す文は…『問いの書き方』を読んで従う」の文は asking.md へ中身を変えずに動く。
- R3: `references/principles/rules-as-code.md` が、script・hook が止める・通すを判定している規則は判定のコード（plugin の scripts・hooks）が正本で手順書には写さず、main は CLI と hook の ERROR・NOTE の文に従う旨を、plugin の中だけで読める 1〜2 文で書く。どの規則がどこで判定されるかを辿る対応表は plugin の外（この repo の `docs/specs/2026-12-02-handbook-router/map.md`）にあり、この repo で手順書を直す人向けと明記して指す。
- R4: `references/stages/` と `references/principles/` のどのファイルも、振り分け役か原則の索引から名指しされ（名指しされないファイルは 0 件）、references/playbooks/iac.md が `commands/autopilot.md` の「C の安全規則」を名前で名指ししていた文は、自走の段のファイル（references/stages/c-build.md）を名指しし、回帰テストが通る。

## 非目標
- 親 spec のほかの要件。ほかの子が受け持つ
- 原則の文の中身を変えること（rules-as-code.md は、親の目的の文「script と hook が検査している規則は script と hook に任せる」を原則の形に書くだけで、止める・通すの判定・問う範囲・手順の順番を変えない）
- 段のファイルに重なる規則を原則へ寄せること（hr-6-principles が受け持つ）
- 前の子が残した段の見出しを消すこと（root の CLAUDE.md の「C の 5」や scripts の案内が見出しから辿るため残す）
- `commands/spec.md` の「## 問いの書き方」を動かすこと（hooks/session_start.py の ASK_FILE・ASK_HEADING が読む。索引から指すだけにする）
- `autopilot.py status` の出力（後の子が受け持つ）
- SessionStart の相談役の規則の文と hooks/session_start.py（利用者が「外して後に回す」と決め、shorten-advise で縮め済み）
- マージ後の 5 本の比較と revert の判定（親 spec の目的の確かめが受け持つ）
- 「## 自走の範囲」の QA の環境・書き込み先（親と同じ文にする決まりで写した。この子の QA は使わない）

## 影響範囲
- 変える: plugins/spec-autopilot/commands/autopilot.md:1-22（全体）
  - メモ: 親 spec の対応表 docs/specs/2026-12-02-handbook-router/map.md（docs の下なので大きさに数えない）に、動かした文の行を書き足す
- 変える: plugins/spec-autopilot/references/principles/asking.md:1-10（全体）
  - メモ: hr-6-principles が作る。振り分け役の問いの書き方を読む規則を受け取る
- 新規: plugins/spec-autopilot/references/principles/index.md
- 新規: plugins/spec-autopilot/references/principles/rules-as-code.md
- 変える: plugins/spec-autopilot/references/playbooks/iac.md:10（全体）
- 呼び出し元: なし
- 別の実装: plugins/spec-autopilot/hooks/session_start.py:48-50
  - メモ: ASK_FILE・ASK_HEADING で commands/spec.md の「## 問いの書き方」を読む。動かさないので変えない
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py plugins/spec-autopilot/tests/test_goal_command.py plugins/spec-autopilot/tests/test_spec_command.py plugins/spec-autopilot/tests/test_playbook_sources.py -q -n auto

## 変えない挙動
- commands/*.md が指す references のファイルが実在する: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_referenced_files_exist
- 目的の spec の手順の呼び出しが CLI の argparse で通る: plugins/spec-autopilot/tests/test_goal_command.py::test_goal_procedure_invocations_parse_with_the_real_argparse
- CLI の案内が指す /autopilot の節が実在する: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_cli_messages_point_to_existing_command_sections

## 前提
- 目的に届く: 親の R1・R3 の振り分け役と原則の分、R7 の iac.md の分を満たす。status の行は後の子
- 運用: 利用者が /autopilot を回すと、main が振り分け役の phase の表から今の段のファイルを読み、段をまたぐ規則は原則の索引から読む。plugin だけを入れた別の repo の main は、rules-as-code.md の 1〜2 文だけで足り、map.md は読まない（plugin の外で届かない）。この repo で手順書を直す人は、判定を足したら判定のコードを正本にし、対応表の行を書く。最後の子（hr-8-status）のマージの後、この repo で 5 本目の spec が done になったら、利用者が main に頼んで親 spec の measure.py after を回させ、悪化なら revert の PR を作らせる
  - 人の発言: 「Fable の形で」
  - 人の発言: 「悪化時だけ戻す」
  - 人の発言: 「作る」
- 普通のやり方: 長い手順書は、入口（索引）と段ごとのページに分け、入口から今の段のページへ導く。この plugin でも、playbook・existing-repo・small-prototype を references に置き、要るときだけ読ませている（commands/autopilot.md:48、commands/autopilot.md:53）
- 過去: 親 spec の承認で、原則を 3 本（問いの書き方・人を待って止まらない・規則は仕組みにする）と決めた。最初の hr-6-principles は「規則は仕組みにする」を外していたが、相談役が親の範囲を狭めると指摘し、利用者が「作る」と決めた。変えるファイルが 5 本を超えるので、hr-6-principles から振り分け役の分をこの子に分けた
- 前提: 手順書の頭（1〜22 行）は、CLI の書き方（10 行）・工程の表（12-17 行）・安全規則の優先（19 行）・問いの書き方を読む規則（21 行）を持つ
  - path: plugins/spec-autopilot/commands/autopilot.md:1-22
- 前提: 親の目的の文は「script と hook が検査している規則は script と hook に任せる」と書いている
  - path: docs/specs/2026-12-02-handbook-router/spec.md:8
- 前提: 問いの書き方の実体は commands/spec.md の「## 問いの書き方」で、SessionStart の hook がその見出しを読む
  - path: plugins/spec-autopilot/hooks/session_start.py:48-50
- 前提: references/playbooks/iac.md は commands/autopilot.md の「C の安全規則」を名指ししている
  - path: plugins/spec-autopilot/references/playbooks/iac.md:10

## 作り方
1. 振り分け役の 21 行の「人に問う・示す文は…読んで従う」を asking.md の頭へ中身を変えずに動かす
2. 原則の索引 index.md に、asking.md・no-waiting.md・rules-as-code.md・references/advisor-rule.md・commands/spec.md の「## 問いの書き方」を 1 行ずつ載せる
3. rules-as-code.md に、判定のコードが正本で手順書に写さず、CLI と hook の ERROR・NOTE に従うことを 1〜2 文で書き、map.md はこの repo で手順書を直す人向けと明記して repo の中のパスを指す
4. 振り分け役に phase と軽量フローごとの次に読む段のファイルの表と、原則の索引への 1 行を書き、ほかの文が残っていないことを確かめる（工程の表・CLI の書き方・安全規則の 1 文・段の見出しと読む 1 行は残す）
5. iac.md の名指しを c-build.md に直し、親 spec の対応表を書き換える

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 振り分け役に phase の表と索引の 1 行を書き、問いの書き方を読む規則を原則へ動かす | 全部 |
| R2 | 索引に 5 つを載せ、振り分け役の文を asking.md へ動かす | 全部 |
| R3 | rules-as-code.md に plugin の中で読める 1〜2 文と、直す人向けの map.md のパスを書く | 全部 |
| R4 | 振り分け役の表と索引に全ファイルを載せ、iac.md の名指しを直す | 全部 |
## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | `wc -l -c` を振り分け役に回し、表のパスを `ls` する | 150 行以下・16,000 バイト以下で phase 6 つと軽量フローの行があり、表のパスが実在する |
| R2 | 手元で実物 | 索引のパスを `ls` し、振り分け役と asking.md で「問いの書き方」を grep する | 索引の 5 つが実在し、読む規則の文は asking.md にだけある |
| R3 | 手元で実物 | rules-as-code.md を Read し、指す map.md のパスを repo の root から `ls` する | 本文は map.md を読まずに意味が通る 1〜2 文で、map.md は直す人向けと書かれ、実在する |
| R4 | 手元で実物 | stages と principles のファイルごとに振り分け役か索引に名前があるかを grep し、`- 回帰テスト:` のコマンドを回し（全量は CI）、iac.md:10 を Read する | 名指しされないファイルが 0 件、テストが通り、iac.md が c-build.md を指す |
- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: refactor
- 親 spec: 2026-12-02-handbook-router
- 親の要件: R1、R2、R3、R7
- 依る spec: 2026-12-02-hr-6-principles
- 想定する脅威: 振り分け役を縮めるときに、表に無い文が段にも原則にも無いまま消える（対応表の行で確かめる）
- マージ後の予算: 30 分

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の Mac で、`claude --plugin-dir <worktree>/plugins/spec-autopilot` を起動する
- QA の書き込み先: `mktemp -d` で作る使い捨ての git repo（R8 の後に消す）
- デプロイの起動:
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
