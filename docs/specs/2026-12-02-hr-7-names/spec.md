# 壁打ちの手順・既存 repo の手引き・評価役が名指しする手順書の置き場を直す

- ADR: docs/adr/2026-12-02-handbook-router.md

## 目的
目的の spec「/autopilot の手順書を、振り分け役・段ごとのファイル・原則に分ける」（docs/specs/2026-12-02-handbook-router）の子。親の目的は、175 行・約 93KB の `commands/autopilot.md` を、main が今の段のファイルだけを読めばよい形に分けることで、利用者は合格の条件に「Fable の形で」（対応表・新版での実走・マージ後の 5 本の比較）を選び、マージ後は「悪化時だけ戻す」と決めた。子は、変えるファイル（テストと docs の下を除く）が 5 本以下になるよう 9 本に分け、前の子の上に積む。この子は、`commands/autopilot.md` の段や項をファイルの名前で名指ししていた文のうち、commands/spec.md・existing-repo・feature の playbook・評価役の 2 本を、段のファイルに直す。

## 要件
- R1: commands/spec.md・references/existing-repo.md・references/playbooks/feature.md・agents/autopilot-reviewer.md・agents/autopilot-reviewer-fable.md の中で、`commands/autopilot.md` の段や項を名指ししていた文は、その段のファイル（references/stages/ の下）を名指しし、回帰テストが通る。
- R2: tests/test_spec_command.py の、`commands/<x>.md` の参照が実在するかを見るテストは、commands/*.md に加えて references/stages/*.md と references/principles/*.md の参照も集め、前の子で段のファイルと原則のファイルへ移った `commands/spec.md` の参照の実在を見続け、回帰テストが通る。

## 非目標
- 親 spec のほかの要件。ほかの子が受け持つ
- 名指しの文のほかの中身を変えること
- agents の frontmatter と出力の節
- SessionStart の相談役の規則の文と hooks/session_start.py（利用者が「外して後に回す」と決め、shorten-advise で縮め済み）
- マージ後の 5 本の比較と revert の判定（親 spec の目的の確かめが受け持つ）
- 「## 自走の範囲」の QA の環境・書き込み先（親と同じ文にする決まりで写した。この子の QA は使わない）

## 影響範囲
- 変える: plugins/spec-autopilot/commands/spec.md:10（全体）
- 変える: plugins/spec-autopilot/commands/spec.md:16-17（全体）
- 変える: plugins/spec-autopilot/commands/spec.md:27（全体）
- 変える: plugins/spec-autopilot/commands/spec.md:41（全体）
- 変える: plugins/spec-autopilot/commands/spec.md:58-65（全体）
- 変える: plugins/spec-autopilot/references/existing-repo.md:3（全体）
- 変える: plugins/spec-autopilot/references/existing-repo.md:23-24（全体）
- 変える: plugins/spec-autopilot/references/playbooks/feature.md:21（全体）
- 変える: plugins/spec-autopilot/agents/autopilot-reviewer.md:11（全体）
- 変える: plugins/spec-autopilot/agents/autopilot-reviewer-fable.md:11（全体）
- 変える: plugins/spec-autopilot/tests/test_spec_command.py:1-3（全体）
  - メモ: docstring が commands/autopilot.md の A を名指しする。段のファイルに直す
- 変える: plugins/spec-autopilot/tests/test_spec_command.py:37-45（全体）
  - メモ: commands/*.md の `commands/<x>.md` の参照が実在するかを見る。前の子で振り分け役の `commands/spec.md` の名指しが段のファイルと原則のファイルへ移り、この子で commands/spec.md の `commands/autopilot.md` の名指しが 0 件になると、集める参照が空になり `assert refs` が落ちる。集める先を references/stages/*.md と references/principles/*.md に広げる（親 spec の影響範囲のメモが、広げるかを子で決めるとしている）。`assert refs` を消すだけの直しは、移った参照の実在を誰も見なくなるので採らない
- 呼び出し元: なし
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py plugins/spec-autopilot/tests/test_goal_command.py plugins/spec-autopilot/tests/test_spec_command.py plugins/spec-autopilot/tests/test_reviewer_tools.py plugins/spec-autopilot/tests/test_playbook_sources.py -q -n auto

## 変えない挙動
- commands/*.md が指す references のファイルが実在する: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_referenced_files_exist
- 目的の spec の手順の呼び出しが CLI の argparse で通る: plugins/spec-autopilot/tests/test_goal_command.py::test_goal_procedure_invocations_parse_with_the_real_argparse
- CLI の案内が指す /autopilot の節が実在する: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_cli_messages_point_to_existing_command_sections

## 前提
- 目的に届く: R7 のうち、この 5 本のファイルの分を満たす
- 運用: 利用者が /autopilot を回すと、main が振り分け役と、そこから名指しされた段のファイルを読む。手順書を直す人は、親 spec のディレクトリの対応表（map.md）と段のファイルを直す。最後の子（hr-8-status）のマージの後、この repo で 5 本目の spec が done になったら、利用者が main に頼んで親 spec の measure.py after を回させ、親 spec の目的の確かめの基準で悪化なら revert の PR を作らせる
  - 人の発言: 「Fable の形で」
  - 人の発言: 「悪化時だけ戻す」
  - path: plugins/spec-autopilot/commands/autopilot.md:1-22（今は 1 枚の手順書の頭で、段の表と CLI の書き方を示す）
- 普通のやり方: 長い手順書は、入口（索引）と段ごとのページに分け、入口から今の段のページへ導く。この plugin でも、playbook・existing-repo・small-prototype を references に置き、要るときだけ読ませている（commands/autopilot.md:48、commands/autopilot.md:53）
- 過去: 親 spec（docs/specs/2026-12-02-handbook-router）の承認で、分け方と合格の条件を決めた。shorten-advise（PR 235・237）が SessionStart の手順を references/advisor-rule.md に移した前例がある
- 前提: commands/spec.md:10 は commands/autopilot.md の C を名前で名指ししている
  - path: plugins/spec-autopilot/commands/spec.md:10
- 前提: commands/spec.md:16-17 は commands/autopilot.md の 0. 準備 を名前で名指ししている
  - path: plugins/spec-autopilot/commands/spec.md:16-17
- 前提: commands/spec.md:27 は commands/autopilot.md の 人に戻るとき・C の 6 を名前で名指ししている
  - path: plugins/spec-autopilot/commands/spec.md:27
- 前提: commands/spec.md:41 は commands/autopilot.md の 0. 準備の 5 を名前で名指ししている
  - path: plugins/spec-autopilot/commands/spec.md:41
- 前提: commands/spec.md:58-65 は commands/autopilot.md の 0. 準備・A の 0・B の 1〜5 を名前で名指ししている
  - path: plugins/spec-autopilot/commands/spec.md:58-65
- 前提: references/existing-repo.md:3 は commands/autopilot.md の A の 0・3 と B の 1 を名前で名指ししている
  - path: plugins/spec-autopilot/references/existing-repo.md:3
- 前提: references/existing-repo.md:23-24 は commands/autopilot.md の A の 3・C の 5 を名前で名指ししている
  - path: plugins/spec-autopilot/references/existing-repo.md:23-24
- 前提: references/playbooks/feature.md:21 は commands/autopilot.md の C の 3 を名前で名指ししている
  - path: plugins/spec-autopilot/references/playbooks/feature.md:21
- 前提: agents/autopilot-reviewer.md:11 は commands/autopilot.md の C の 3 を名前で名指ししている
  - path: plugins/spec-autopilot/agents/autopilot-reviewer.md:11
- 前提: agents/autopilot-reviewer-fable.md:11 は commands/autopilot.md の C の 3 を名前で名指ししている
  - path: plugins/spec-autopilot/agents/autopilot-reviewer-fable.md:11

## 作り方
1. 5 本のファイルで `commands/autopilot.md` を grep し、名指しの段と項に当たる段のファイルの path に書き換える（項の番号はそのまま）
2. test_spec_command の docstring の名指しを直す
3. test_spec_command の参照の実在のテストの集める先に、references/stages/*.md と references/principles/*.md を足す（テストを先に直し、着手の時点の段のファイルに `commands/spec.md` の参照があることを確かめる）

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 5 本の名指しを段のファイルの path に書き換える | 全部 |
| R2 | テストの集める先に段のファイルと原則のファイルを足す | 全部 |
## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 5 本と tests/test_spec_command.py の docstring で `grep -n "commands/autopilot.md"` を回し、`- 回帰テスト:` のコマンドを回し（全量は CI） | 段や項を名指しする行が 0 件で、テストが通る |
| R2 | 手元で実物 | test_spec_command.py の参照の実在のテストを Read し、集める先を確かめ、`- 回帰テスト:` のコマンドを回す | 集める先に references/stages と references/principles があり、テストが通る |
- 目的の確かめ: R1

## 制約
- 予算: 45 分
- 大きさ: M
- playbook: refactor
- 親 spec: 2026-12-02-handbook-router
- 親の要件: R7
- 依る spec: 2026-12-02-hr-6b-router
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
