# 手順書の「C. 自走」を段のファイルへ動かす

- ADR: docs/adr/2026-12-02-handbook-router.md

## 目的
目的の spec「/autopilot の手順書を、振り分け役・段ごとのファイル・原則に分ける」（docs/specs/2026-12-02-handbook-router）の子。親の目的は、175 行・約 93KB の `commands/autopilot.md` を、main が今の段のファイルだけを読めばよい形に分けることで、利用者は合格の条件に「Fable の形で」（対応表・新版での実走・マージ後の 5 本の比較）を選び、マージ後は「悪化時だけ戻す」と決めた。子は、変えるファイル（テストと docs の下を除く）が 5 本以下になるよう 8 本に分け、前の子の上に積む。この子は、「## C. 自走」（「### done の後に直しを頼まれたとき」「### 行き詰まり」を含む）を段のファイルへ動かし、そこをファイルの名前で名指ししていた文を新しい置き場に直す。

## 要件
- R1: 「## C. 自走」（「### done の後に直しを頼まれたとき」「### 行き詰まり」を含む）を、文の中身を変えずに段のファイル（references/stages/c-build.md・references/stages/c-after-done.md）へ動かしたとき、`commands/autopilot.md` には、見出しと、その下の「references/stages/c-build.md を読む（done の後の直しと行き詰まりは references/stages/c-after-done.md）」の 1 行だけが残り、動かした先のファイルは元の見出しと項の番号を保つ。親 spec の対応表の、動かした項の行き先は、新しいファイルの path:行 になる。
- R2: C の 5・C の 5・C の 3を `commands/autopilot.md` の名前で名指ししていた文（references/after-pr.md、references/dead-end.md）は、動かした先の段のファイルを名指しし、回帰テストが通る。

## 非目標
- 親 spec のほかの要件。ほかの子が受け持つ
- 動かす文の中身を変えること（経緯と検査済みの規則は前の子が外した）
- 段と項の呼び名だけで名指しする文（「A の 0」「C の 5」など）。見出しと番号を保つので直さない
- SessionStart の相談役の規則の文と hooks/session_start.py（利用者が「外して後に回す」と決め、shorten-advise で縮め済み）
- マージ後の 5 本の比較と revert の判定（親 spec の目的の確かめが受け持つ）
- 「## 自走の範囲」の QA の環境・書き込み先（親と同じ文にする決まりで写した。この子の QA は使わない）

## 影響範囲
- 変える: plugins/spec-autopilot/commands/autopilot.md:92-131（全体）
  - メモ: 親 spec の対応表 docs/specs/2026-12-02-handbook-router/map.md（hr-1-cut が作る。docs の下なので大きさに数えない）に、この子が触れた項の行を書き足す（hr-1 が作った行があれば行き先を書き換える）
- 新規: plugins/spec-autopilot/references/stages/c-build.md
- 新規: plugins/spec-autopilot/references/stages/c-after-done.md
- 変える: plugins/spec-autopilot/references/after-pr.md:3（全体）
- 変える: plugins/spec-autopilot/references/after-pr.md:25（全体）
- 変える: plugins/spec-autopilot/references/dead-end.md:9（全体）
- 変える: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py:61-67（test_cli_messages_point_to_existing_command_sections）
  - メモ: 見出しを振り分け役と references/stages/*.md の両方から読む
- 呼び出し元: なし
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py plugins/spec-autopilot/tests/test_goal_command.py plugins/spec-autopilot/tests/test_spec_command.py -q -n auto

## 変えない挙動
- commands/*.md が指す references のファイルが実在する: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_referenced_files_exist
- 目的の spec の手順の呼び出しが CLI の argparse で通る: plugins/spec-autopilot/tests/test_goal_command.py::test_goal_procedure_invocations_parse_with_the_real_argparse
- CLI の案内が指す /autopilot の節が実在する: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_cli_messages_point_to_existing_command_sections

## 前提
- 目的に届く: R1・R2・R7 のうち、この段の分を満たす。main がこの段で読むのは段のファイルになる
- 運用: 利用者が /autopilot を回すと、main が振り分け役と、そこから名指しされた段のファイルを読む。手順書を直す人は、親 spec のディレクトリの対応表（map.md）と段のファイルを直す。最後の子（hr-8-status）のマージの後、この repo で 5 本目の spec が done になったら、利用者が main に頼んで親 spec の measure.py after を回させ、親 spec の目的の確かめの基準で悪化なら revert の PR を作らせる
  - 人の発言: 「Fable の形で」
  - 人の発言: 「悪化時だけ戻す」
  - path: plugins/spec-autopilot/commands/autopilot.md:1-22（今は 1 枚の手順書の頭で、段の表と CLI の書き方を示す）
- 普通のやり方: 長い手順書は、入口（索引）と段ごとのページに分け、入口から今の段のページへ導く。この plugin でも、playbook・existing-repo・small-prototype を references に置き、要るときだけ読ませている（commands/autopilot.md:48、commands/autopilot.md:53）
- 過去: 親 spec（docs/specs/2026-12-02-handbook-router）の承認で、分け方と合格の条件を決めた。shorten-advise（PR 235・237）が SessionStart の手順を references/advisor-rule.md に移した前例がある
- 前提: 動かす節は commands/autopilot.md の 92-131 行にあり（前の子が文を減らした後の行は、着手のときに見出しで探す）
  - path: plugins/spec-autopilot/commands/autopilot.md:92-131
- 前提: references/after-pr.md:3 は commands/autopilot.md の C の 5 を名前で名指ししている
  - path: plugins/spec-autopilot/references/after-pr.md:3
- 前提: references/after-pr.md:25 は commands/autopilot.md の C の 5 を名前で名指ししている
  - path: plugins/spec-autopilot/references/after-pr.md:25
- 前提: references/dead-end.md:9 は commands/autopilot.md の C の 3 を名前で名指ししている
  - path: plugins/spec-autopilot/references/dead-end.md:9

## 作り方
1. 節を見出しごと段のファイルへ動かす（文は 1 文字も変えない。init の時点の大きさは `wc -c` で 26996（そのうち done の後と行き詰まりで約 3,800。c-build.md と c-after-done.md に分けて 24,000 を下回る） バイトで、QA の R1 で 24,000 以下を確かめる）。段のファイルの頭に、何の段かと、振り分け役から来ることを 1 行書く
2. `commands/autopilot.md` には、見出しと、その下の「references/stages/c-build.md を読む（done の後の直しと行き詰まりは references/stages/c-after-done.md）」の 1 行を残す
3. 名指ししていた文を、段のファイルの path に直す。テストは新しい置き場を読む形に直す
4. 親 spec の対応表に、動かした項の行き先（新しい path:行）を書き足す（前の子が作った行があれば書き換える）

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 節を見出しごと段のファイルへ動かし、振り分け役に見出しと読む先の行を残し、対応表を書く | 全部 |
| R2 | 名指しの文を段のファイルの path に直し、テストを新しい置き場を読む形に直す | 全部 |
## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 旧版の節と段のファイルを `diff` し、`wc -c` を段のファイルに回し、振り分け役の該当の行と対応表を読む | 段のファイルの本文が旧版の節と（頭の 1 行を除いて）同じで、段のファイルは 1 本ずつ 24,000 バイト以下。振り分け役に見出しと読む先の行があり、対応表の行き先が新しい path:行 |
| R2 | 手元で実物 | `- 回帰テスト:` のコマンドを回し（全量は CI）、名指しの文を Read する | テストが通り、名指しの文が段のファイルを指す |
- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: refactor
- 親 spec: 2026-12-02-handbook-router
- 親の要件: R1、R2、R7
- 依る spec: 2026-12-02-hr-3-agree
- 想定する脅威: 動かすときに文が欠けるか変わる（旧版の節との diff で確かめる）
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
