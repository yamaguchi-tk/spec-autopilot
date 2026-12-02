# status に次に読む段のファイルを出し、残りの名指しを直し、新版で実走する

- ADR: docs/adr/2026-12-02-handbook-router.md

## 目的
目的の spec「/autopilot の手順書を、振り分け役・段ごとのファイル・原則に分ける」（docs/specs/2026-12-02-handbook-router）の子。親の目的は、175 行・約 93KB の `commands/autopilot.md` を、main が今の段のファイルだけを読めばよい形に分けることで、利用者は合格の条件に「Fable の形で」（対応表・新版での実走・マージ後の 5 本の比較）を選び、マージ後は「悪化時だけ戻す」と決めた。子は、変えるファイル（テストと docs の下を除く）が 5 本以下になるよう 9 本に分け、前の子の上に積む。この子は、`autopilot.py status` に次に読む段のファイルの 1 行を足し、残りの名指し（評価役の xhigh・transcript.py・advisor_approval.py）を直し、マージの前に新版だけで小さい spec を 1 本回す。子の最後で、この子のマージが親 spec のマージ後の比較の起点になる。

## 要件
- R1: `autopilot.py status <dir>` は、どの phase でも、次に読む段のファイルの絶対パスを `次に読む: <path>` の 1 行で出す。行き先は、discovery は要件をまだ書いていなければ準備と壁打ちの段（prepare-a.md）・書いた後なら合意の段（b-agree.md）、queued と building は自走の段（c-build.md。軽量フローで承認した spec は light.md）、wait と blocked は人に戻るときの段（return.md）、done は done の後の段（c-after-done.md）にする。SessionStart の続きの知らせは、status の行を出す spec について、この行も出す。
- R2: agents/autopilot-reviewer-xhigh.md・scripts/transcript.py・scripts/advisor_approval.py の中で `commands/autopilot.md` の段を名指ししていた文は、その段のファイル（段をまたぐ手順全体を指す文は振り分け役）を名指しし、plugin の中の `commands/autopilot.md` の名指しは振り分け役そのものを指す行だけになる。回帰テストが通る。
- R3: マージの前に、新版の plugin だけで、使い捨ての新しい repo に小さい CLI を作る大きさ S の spec を、軽量フローを使わずに壁打ち・合意・自走で 1 本回したとき、spec は done まで届き、その transcript には、壁打ち・合意・自走の段のファイルの Read がそれぞれ 1 回以上ある。
- R4: 親 spec の対応表で、旧版の `commands/autopilot.md` の規則の項（番号つきの項と `- ` の項）の数と対応表の行の数が同じで、行き先の無い行は 0 件である。

## 非目標
- 親 spec のほかの要件。ほかの子が受け持つ
- SessionStart が status の行を出す spec の範囲（引き受けた spec と discovery）を変えること
- 段のファイルの文の中身
- SessionStart の相談役の規則の文と hooks/session_start.py（利用者が「外して後に回す」と決め、shorten-advise で縮め済み）
- マージ後の 5 本の比較と revert の判定（親 spec の目的の確かめが受け持つ）
- 「## 自走の範囲」の QA の環境・書き込み先（親と同じ文にする決まりで写した。この子の QA は使わない）

## 影響範囲
- 新規: plugins/spec-autopilot/scripts/handbook.py
- 新規: plugins/spec-autopilot/tests/test_handbook.py
- 変える: plugins/spec-autopilot/scripts/autopilot.py:16（全体）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1234-1270（status）
- 変える: plugins/spec-autopilot/agents/autopilot-reviewer-xhigh.md:11（全体）
- 変える: plugins/spec-autopilot/scripts/transcript.py:8（全体）
- 変える: plugins/spec-autopilot/scripts/advisor_approval.py:37（全体）
- 変える: plugins/spec-autopilot/tests/test_advisor_approval.py:28-30（asking）
  - メモ: docstring が commands/autopilot.md の渡し方を名指しする。advisor_approval.py:37 と同じ段のファイルに直す
- 変える: plugins/spec-autopilot/tests/test_import_layers.py:169（test_autopilot_imports_twenty_one_scripts_modules）
  - メモ: status が handbook を import すると、autopilot.py が import する scripts のモジュールの数が 21 から 22 になる（MODULES は scripts の全ファイルを自動で拾う）。数を 22 に直す
  - メモ: 親 spec の対応表 docs/specs/2026-12-02-handbook-router/map.md（hr-1-cut が作る。docs の下なので大きさに数えない）に、この子が触れた項の行を書き足す（hr-1 が作った行があれば行き先を書き換える）
- 呼び出し元: plugins/spec-autopilot/hooks/session_start.py:98
- 同じ入力: phase、light
  - メモ: autopilot.py は 1,500 行（hr-6b の後に数えた）で、利用者の目安の 1,500 行にちょうど当たる。phase と段のファイルの対応は handbook.py に置き、status の続け方の行を handbook に寄せて 4 行以上減らし、1,496 行以下にする（親 spec の QA の基準）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py plugins/spec-autopilot/tests/test_goal_command.py plugins/spec-autopilot/tests/test_spec_command.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_handbook.py -q -n auto

## 変えない挙動
- commands/*.md が指す references のファイルが実在する: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_referenced_files_exist
- 目的の spec の手順の呼び出しが CLI の argparse で通る: plugins/spec-autopilot/tests/test_goal_command.py::test_goal_procedure_invocations_parse_with_the_real_argparse
- CLI の案内が指す /autopilot の節が実在する: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_cli_messages_point_to_existing_command_sections
- SessionStart は壁打ち中の spec の状態を出し、記録には足さない: plugins/spec-autopilot/tests/test_autopilot.py::test_session_start_reports_discovery_without_recording_it
- status は phase・予算・残りを出す: plugins/spec-autopilot/tests/test_autopilot.py::test_status_shows_phase_budget_and_what_is_left
- status の 2 行目は承認者の行: plugins/spec-autopilot/tests/test_autopilot.py::test_status_shows_the_approver_kind_right_after_the_phase_line
- /clear の後の新しいセッションには、adopt するまで続けの指示を出さない: plugins/spec-autopilot/tests/test_autopilot.py::test_clear_starts_a_session_that_holds_only_after_adopt
- done の後の status は戻り方を出す: plugins/spec-autopilot/tests/test_autopilot.py::test_status_after_done_shows_how_to_return

## 前提
- 目的に届く: R2・R3・R6・R7・R8 の残りを満たし、親の要件が全部そろう。読む量の効果はマージ後の 5 本で測る（親 spec の目的の確かめ）
- 運用: 利用者が /autopilot を回すと、main が振り分け役と、そこから名指しされた段のファイルを読む。手順書を直す人は、親 spec のディレクトリの対応表（map.md）と段のファイルを直す。最後の子（hr-8-status）のマージの後、この repo で 5 本目の spec が done になったら、利用者が main に頼んで親 spec の measure.py after を回させ、親 spec の目的の確かめの基準で悪化なら revert の PR を作らせる
  - 人の発言: 「Fable の形で」
  - 人の発言: 「悪化時だけ戻す」
  - path: plugins/spec-autopilot/commands/autopilot.md:1-22（今は 1 枚の手順書の頭で、段の表と CLI の書き方を示す）
- 普通のやり方: 長い手順書は、入口（索引）と段ごとのページに分け、入口から今の段のページへ導く。この plugin でも、playbook・existing-repo・small-prototype を references に置き、要るときだけ読ませている（commands/autopilot.md:48、commands/autopilot.md:53）
- 過去: 親 spec（docs/specs/2026-12-02-handbook-router）の承認で、分け方と合格の条件を決めた。shorten-advise（PR 235・237）が SessionStart の手順を references/advisor-rule.md に移した前例がある
- 前提: status は phase ごとの続け方の行を返す。SessionStart は、building・wait・queued では引き受けた spec についてだけ、discovery ではどのセッションにも、その行を知らせに出す
  - path: plugins/spec-autopilot/scripts/autopilot.py:1234-1270
  - path: plugins/spec-autopilot/hooks/session_start.py:21-22
  - path: plugins/spec-autopilot/hooks/session_start.py:85-102
- 前提: 軽量フローの spec は、light.py approve が着手の後に state.json の `light` を真にする（discovery の間は無い）
  - path: plugins/spec-autopilot/scripts/light.py:82-83
- 前提: autopilot.py が import する scripts のモジュールの数をテストが数えている
  - path: plugins/spec-autopilot/tests/test_import_layers.py:169
- 前提: 開発中の plugin は `claude --plugin-dir <worktree>/plugins/spec-autopilot` で試せる
  - path: CLAUDE.md:19
- 前提: origin の無い transcript（`claude -p`）では approve の人の発言の門が通らず、hook の環境で `SPEC_AUTOPILOT_TRUST_PROMPT_RECORD=1` のときだけ、記録の時刻で確かめる
  - path: plugins/spec-autopilot/hooks/user_prompt.py:8-10
  - path: plugins/spec-autopilot/hooks/user_prompt.py:41
- 前提: 親 R6 は `light` が真のときの行き先を phase で限っていないが、この子は軽量フローの段（light.md）を queued・building に限って読む。軽量フローで止まった spec は block の後に「人に戻るとき」へ進み、その手順と軽量フローの承認し直しは return.md にあり、light.md には無い。親は手順の順番を変えることを非目標にしている
  - path: plugins/spec-autopilot/references/stages/light.md:10-11（止まったら block して「人に戻るとき」に進む）
  - path: plugins/spec-autopilot/references/stages/return.md:26（軽量フローの承認し直しの条件）
  - path: docs/specs/2026-12-02-handbook-router/spec.md:28（親の非目標。手順の順番を変えない）
- 前提: 範囲が「PR まで」の spec では、done の検査は PR・マージ・デプロイの記録を求めない
  - path: plugins/spec-autopilot/scripts/deploy.py:227-228
- 前提: spec-autopilot の記録（runs.jsonl・said・sessions）は SPEC_AUTOPILOT_HOME（無ければ ~/.claude/spec-autopilot）に書かれる
  - path: plugins/spec-autopilot/scripts/runlog.py:14

## 作り方
1. `scripts/handbook.py` に、phase と段のファイルの対応を置く（TDD）。discovery は spec.md の「## 要件」に `- R<n>:` の行があるかで準備・壁打ちと合意を分け、queued・building は state.json の `light` が真なら軽量フローの段にする
2. status の phase ごとの行の後に、handbook の 1 行を足す。status の中の続け方の行を handbook に寄せ、autopilot.py を 1,496 行以下にする（着手する base で行数を測り直し、足すだけでは 1,500 行を超えるので 4 行以上減らす）。test_handbook.py に、handbook の行き先が振り分け役の phase の表（commands/autopilot.md）の行と同じかを突き合わせるテストを足す。CLI の使い方（autopilot.py:16）に「次に読む」を足す
3. 残りの名指しを直す。着手の時点で session_start.py と status に main で別の変更が入っていれば、取り込んでから直す
4. 対応表を旧版の項と突き合わせ、欠けた行を足す
5. マージの前に実走する: `mktemp -d` で使い捨ての repo と、別の `mktemp -d` の SPEC_AUTOPILOT_HOME を作る。`claude -p` は権限の確認に答えられないので、確認を全部省く起動は使わず、`--permission-mode acceptEdits` と `--allowedTools` で、実走に要る道具だけを許す。許す道具は、着手の前に prepare-a.md・b-agree.md・c-build.md が打たせる Bash のコマンドを拾って決める（Read・Write・Edit・Glob・Grep・Agent と、Bash の python3・git・`rm -rf .autopilot-qa` は少なくとも要る。gh は許さない）。使い捨ての repo には、別の `mktemp -d` に作った bare の repo を origin に置き、push は通るようにする。実走させる S の spec の `- 範囲:` は「PR まで」にする（使い捨ての repo は GitHub に無く、PR は作れない。範囲が PR までなら done は PR を求めない）。先に使い捨ての repo で `claude -p` を 1 回回し、許した Bash が通るかを確かめてから始める。main が人の代わりに、`SPEC_AUTOPILOT_TRUST_PROMPT_RECORD=1 SPEC_AUTOPILOT_HOME=<それ> claude -p --plugin-dir <worktree>/plugins/spec-autopilot` を使い捨ての repo を cwd にして回し、壁打ちの依頼・「固めて」・「OK」の発言を `--resume` で順に流し込む。transcript の Read の file_path を数え、evidence に残す

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | handbook.py に phase と段のファイルの対応を置き、status が 1 行で呼ぶ。行き先が振り分け役の phase の表と同じかをテストで突き合わせる | 全部 |
| R2 | 残りの名指しを段のファイルか振り分け役の path に直す | 全部 |
| R3 | 使い捨ての repo と記録の置き場で、main が人の代わりの発言を流し込んで新版だけで S の spec を回し、transcript の Read を数える | 全部 |
| R4 | 旧版の項を数え、対応表の行と突き合わせて欠けを足す | 全部 |
## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時 repo で phase ごとの state.json（discovery は要件の行の有無の 2 通り、building は `light` の有無の 2 通り、`light` が真の wait・blocked・done の 3 通り）を作り、`autopilot.py status` と SessionStart の hook を回す | どの場合も（6 つの phase に当たらない値の枝では、振り分け役 commands/autopilot.md を指す）`次に読む: <絶対パス>` が 1 行出て、`light` が真の wait・blocked は return.md、done は c-after-done.md を指し、パスが実在し、R1 の行き先の表と同じファイルを指す。test_handbook.py の、handbook の行き先と振り分け役の phase の表の行を突き合わせるテストが通る。autopilot.py の行数が 1,496 行以下 |
| R2 | 手元で実物 | `- 回帰テスト:` のコマンドを回し（全量は CI）、plugin の中で `commands/autopilot.md` を grep する | テストが通り、grep が振り分け役そのものを指す行だけになる |
| R3 | 手元で実物 | 作り方の 5 のとおり、使い捨ての repo と記録の置き場で、main が人の代わりの発言を流し込んで S の spec を done まで回し、transcript の Read の file_path を数える | state.json が done で、prepare-a.md・b-agree.md・c-build.md の Read がそれぞれ 1 回以上ある。利用者の ~/.claude/spec-autopilot の runs.jsonl に行が増えない |
| R4 | 手元で実物 | 旧版（親の init の時点の commit）の autopilot.md の番号つきの項と `- ` の項を数え、対応表の行と突き合わせる | 項の数と行の数が同じで、行き先が空の行が 0 件。行き先の path:行 を 5 本抜き取って読むと、その規則の文か判定がある |
- 目的の確かめ: R3

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: refactor
- 親 spec: 2026-12-02-handbook-router
- 親の要件: R2、R3、R6、R7、R8
- 依る spec: 2026-12-02-hr-7-names
- 想定する脅威: 分けた後、main が振り分け役だけを読んで段のファイルを読まずに進む（status の `次に読む:` と R3 の Read の数で確かめる）
- 想定する脅威: 実走の入れ子の claude が、使い捨ての repo の外（この worktree・利用者の記録）を書き換える（cwd を使い捨ての repo にし、SPEC_AUTOPILOT_HOME を別の一時ディレクトリにし、確認を全部省く起動はせず、要る道具だけを許す。R3 が回らない・done に届かないときは、park してマージに進まず、マージの前に block して人に戻す。R3 は親の合格の条件〔新版での実走〕で、回らないままマージすると比較の起点ができるため）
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
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block。R3 は目的の確かめなので park せず、マージの前に block する）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
