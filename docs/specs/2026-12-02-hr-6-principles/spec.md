# 段をまたぐ原則を原則のファイルに置き、振り分け役を表だけにする

- ADR: docs/adr/2026-12-02-handbook-router.md

## 目的
目的の spec「/autopilot の手順書を、振り分け役・段ごとのファイル・原則に分ける」（docs/specs/2026-12-02-handbook-router）の子。親の目的は、175 行・約 93KB の `commands/autopilot.md` を、main が今の段のファイルだけを読めばよい形に分けることで、利用者は合格の条件に「Fable の形で」（対応表・新版での実走・マージ後の 5 本の比較）を選び、マージ後は「悪化時だけ戻す」と決めた。子は、変えるファイル（テストと docs の下を除く）が 5 本以下になるよう 8 本に分け、前の子の上に積む。この子は、段をまたいで効く規則（問いの書き方・人を待って止まらない）を原則のファイルに置き、振り分け役を phase の表と原則の索引だけにする。

## 要件
- R1: `commands/autopilot.md` が、頭の CLI の書き方と工程の一言・利用者の CLAUDE.md の安全規則を優先する 1 文と、phase（discovery・queued・building・wait・blocked・done）と軽量フローごとに次に読む段のファイルを示す表と、原則の索引への 1 行だけを持ち、150 行以下・16,000 バイト以下になる。段のファイルは 1 本ずつ 24,000 バイト以下である。
- R2: 原則の索引（`references/principles/index.md`）は、原則のファイル（問いの書き方・人を待って止まらない）と `references/advisor-rule.md` と `commands/spec.md` の「## 問いの書き方」を指し、段のファイルに散っていた段をまたぐ規則の文は、原則のファイルのどれか 1 か所にだけある。親 spec の対応表の行き先は、その path:行 になる。
- R3: `references/stages/` と `references/principles/` のどのファイルも、振り分け役か原則の索引から名指しされている（名指しされないファイルは 0 件）。
- R4: references/playbooks/iac.md が `commands/autopilot.md` の「C の安全規則」を名前で名指ししていた文は、自走の段のファイル（references/stages/c-build.md）を名指しする。

## 非目標
- 親 spec のほかの要件。ほかの子が受け持つ
- 原則の文の中身を変えること
- `commands/spec.md` の「## 問いの書き方」を動かすこと（hooks/session_start.py の ASK_FILE・ASK_HEADING が読む。原則の索引から指すだけにする）
- 元の文の無い原則（「規則は仕組みにする」）を新しく書くこと。手順書に元の文が無いので、規則の中身を変えない決まりに従って作らない
- `autopilot.py status` の出力（後の子が受け持つ）
- SessionStart の相談役の規則の文と hooks/session_start.py（利用者が「外して後に回す」と決め、shorten-advise で縮め済み）
- マージ後の 5 本の比較と revert の判定（親 spec の目的の確かめが受け持つ）
- 「## 自走の範囲」の QA の環境・書き込み先（親と同じ文にする決まりで写した。この子の QA は使わない）

## 影響範囲
- 変える: plugins/spec-autopilot/commands/autopilot.md:1-22（全体）
  - メモ: 親 spec の対応表 docs/specs/2026-12-02-handbook-router/map.md（hr-1-cut が作る。docs の下なので大きさに数えない）に、この子が触れた項の行を書き足す（hr-1 が作った行があれば行き先を書き換える）
- 新規: plugins/spec-autopilot/references/principles/index.md
- 新規: plugins/spec-autopilot/references/principles/asking.md
- 新規: plugins/spec-autopilot/references/principles/no-waiting.md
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
- 目的に届く: R1・R2・R3・R7 のうち、振り分け役と原則の分を満たす。status の行は後の子
- 運用: 利用者が /autopilot を回すと、main が振り分け役と、そこから名指しされた段のファイルを読む。手順書を直す人は、親 spec のディレクトリの対応表（map.md）と段のファイルを直す。最後の子（hr-8-status）のマージの後、この repo で 5 本目の spec が done になったら、利用者が main に頼んで親 spec の measure.py after を回させ、親 spec の目的の確かめの基準で悪化なら revert の PR を作らせる
  - 人の発言: 「Fable の形で」
  - 人の発言: 「悪化時だけ戻す」
  - path: plugins/spec-autopilot/commands/autopilot.md:1-22（今は 1 枚の手順書の頭で、段の表と CLI の書き方を示す）
- 普通のやり方: 長い手順書は、入口（索引）と段ごとのページに分け、入口から今の段のページへ導く。この plugin でも、playbook・existing-repo・small-prototype を references に置き、要るときだけ読ませている（commands/autopilot.md:48、commands/autopilot.md:53）
- 過去: 親 spec（docs/specs/2026-12-02-handbook-router）の承認で、分け方と合格の条件を決めた。shorten-advise（PR 235・237）が SessionStart の手順を references/advisor-rule.md に移した前例がある
- 前提: 手順書の頭（1〜22 行）は、CLI の書き方（10 行）・段の表（12-17 行）・安全規則の優先（19 行）・問いの書き方を読む規則（21 行）を持つ
  - path: plugins/spec-autopilot/commands/autopilot.md:1-22
- 前提: 問いの書き方の実体は commands/spec.md の「## 問いの書き方」で、SessionStart の hook がその見出しを読む
  - path: plugins/spec-autopilot/commands/spec.md:25-37
  - path: plugins/spec-autopilot/hooks/session_start.py:48-50
- 前提: 人を待って止まらない旨の文は、各段の手順の中に散っている（「人に確認しない」「待たず」）
  - path: plugins/spec-autopilot/commands/autopilot.md:94（C の頭の「ここからは人に確認しない」）
  - path: plugins/spec-autopilot/commands/autopilot.md:49
  - path: plugins/spec-autopilot/commands/autopilot.md:145
- 前提: 相談役の規則は references/advisor-rule.md に 2 段の相談の手順として置いてある
  - path: plugins/spec-autopilot/references/advisor-rule.md:1-39
- 前提: references/playbooks/iac.md は commands/autopilot.md の「C の安全規則」を名指ししている
  - path: plugins/spec-autopilot/references/playbooks/iac.md:10

## 作り方
1. 段のファイルを読み、段をまたいで効く規則の文を拾う。元の文は、問いの書き方は振り分け役の 21 行と段のファイルの問いの形の文、人を待って止まらないは C の頭の文（autopilot.md:94）と各段の「待たず」の文（autopilot.md:49・64・86・106・145 にあった文）。拾った文を asking.md・no-waiting.md のどちらか 1 か所に動かす（中身は変えない。段のファイルの側には「原則の <名前> に従う」の 1 行だけを残す）
2. 原則の索引に、asking.md・no-waiting.md・references/advisor-rule.md・commands/spec.md の「## 問いの書き方」を 1 行ずつ載せる
3. 振り分け役を、CLI の書き方と工程の一言・安全規則の優先の 1 文・phase の表・原則の索引への 1 行だけにする
4. iac.md の名指しを c-build.md に直す。親 spec の対応表を書き換える

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 振り分け役を CLI の書き方・安全規則の優先・phase の表・原則の索引への 1 行にする | 全部 |
| R2 | 段をまたぐ文を原則の 2 本へ動かし、索引に載せ、対応表を書き換える | 全部 |
| R3 | 振り分け役の表と原則の索引に全ファイルを載せる | 全部 |
| R4 | iac.md の名指しを c-build.md に直す | 全部 |
## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | `wc -l -c` を振り分け役と段のファイルに回し、表のパスを `ls` する | 振り分け役は 150 行以下・16,000 バイト以下で phase 6 つと軽量フローの行があり、段のファイルは全部 24,000 バイト以下 |
| R2 | 手元で実物 | 原則の索引のパスを `ls` し、原則へ動かした文を段のファイルで grep する | 索引の 4 つが実在し、原則へ動かした文が段のファイルに重ねて無い |
| R3 | 手元で実物 | stages と principles のファイルごとに、振り分け役か索引に名前があるかを grep する | 名指しされないファイルが 0 件 |
| R4 | 手元で実物 | `- 回帰テスト:` のコマンドを回し（全量は CI）、iac.md:10 を Read する | テストが通り、名指しが c-build.md を指す |
- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: refactor
- 親 spec: 2026-12-02-handbook-router
- 親の要件: R1、R2、R3、R7
- 依る spec: 2026-12-02-hr-5-light-return
- 想定する脅威: 原則へ動かすときに、段のファイルから規則が消えて原則にも無い（対応表の行で確かめる）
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
