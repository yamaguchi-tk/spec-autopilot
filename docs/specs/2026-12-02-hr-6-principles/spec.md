# 段をまたぐ原則を原則のファイルに置き、振り分け役を表だけにする

- ADR: docs/adr/2026-12-02-handbook-router.md

## 目的
目的の spec「/autopilot の手順書を、振り分け役・段ごとのファイル・原則に分ける」（docs/specs/2026-12-02-handbook-router）の子。親の目的は、175 行・約 93KB の `commands/autopilot.md` を、main が今の段のファイルだけを読めばよい形に分けることで、利用者は合格の条件に「Fable の形で」（対応表・新版での実走・マージ後の 5 本の比較）を選び、マージ後は「悪化時だけ戻す」と決めた。子は、変えるファイル（テストと docs の下を除く）が 5 本以下になるよう分け、前の子の上に積む。この子は、段のファイルに重なって書かれている段をまたぐ規則（人に問う範囲・自走では人に確認しない）を、原則のファイル 2 本（asking.md・no-waiting.md）の 1 か所に寄せる。振り分け役・原則の索引・「規則は仕組みにする」の原則は、次の子（hr-6b-router）が受け持つ。

## 要件
- R1: 人に問う範囲（(a)・(b)・(c) の 3 つ）を定める文は、`references/principles/asking.md` の 1 か所にだけあり、それを持っていた A の 2（prepare-a.md）と人に戻るとき（return.md）は asking.md を指す。2 か所の、それ以外の迷いを価値観で決める続きと段に固有の文は段のファイルに残る。
- R2: C の頭の「ここからは人に確認しない。」の文は `references/principles/no-waiting.md` にだけあり、c-build.md のその位置は no-waiting.md を指す。各段に固有の「人の返事を待たずに」（目的の spec の (3)・B の 5）と「人の返事は待たない」（L）の文は段のファイルに残る。
- R3: 親 spec の対応表（map.md）に、動かした文と消した重複の句ごとに 1 行があり、行き先は asking.md か no-waiting.md の path:行 になる。回帰テストが通る。

## 非目標
- 親 spec のほかの要件。ほかの子が受け持つ
- 原則の文の中身を変えること
- 振り分け役（`commands/autopilot.md`）を表だけにすること・原則の索引・「規則は仕組みにする」の原則のファイル・iac.md の名指し（hr-6b-router が受け持つ）
- C の頭の、価値観で決める手順の文（価値観の読み方・ADR への残し方・反証ありの park・(c) は自走で決めない）を原則へ動かすこと（自走に固有の手順で、A の 2・人に戻るときと中身が違う）
- README.md:42・references/advisor-rule.md・hooks/session_start.py の、人に問う範囲の写しを変えること（利用者が読む説明と、SessionStart が出す本文。SessionStart は「外して後に回す」）
- 段に固有の「待たず」の文を原則へ動かすこと（A の 1 の「見つけるのを待たず」は自分への問いを先にする規則、C の 3 の「次のレビューを待たずに」は実装役の段を上げる規則で、人を待つ話ではない）
- `commands/spec.md` の「## 問いの書き方」を動かすこと（hooks/session_start.py の ASK_FILE・ASK_HEADING が読む）
- `autopilot.py status` の出力（後の子が受け持つ）
- SessionStart の相談役の規則の文と hooks/session_start.py（利用者が「外して後に回す」と決め、shorten-advise で縮め済み）
- マージ後の 5 本の比較と revert の判定（親 spec の目的の確かめが受け持つ）
- 「## 自走の範囲」の QA の環境・書き込み先（親と同じ文にする決まりで写した。この子の QA は使わない）

## 影響範囲
- 変える: plugins/spec-autopilot/references/stages/prepare-a.md:1-60（全体）
  - メモ: hr-2-prepare が作る。A の 2 は、今の commands/autopilot.md:50 の文
- 変える: plugins/spec-autopilot/references/stages/c-build.md:1-40（全体）
  - メモ: hr-4-build が作る。C の頭の「ここからは人に確認しない。」は、今の commands/autopilot.md:94 の文
- 変える: plugins/spec-autopilot/references/stages/return.md:1-30（全体）
  - メモ: hr-5-light-return が作る。人に戻るときの重なりは、今の commands/autopilot.md:165 の文。親 spec の対応表 docs/specs/2026-12-02-handbook-router/map.md（docs の下なので大きさに数えない）に行を書き足す
- 新規: plugins/spec-autopilot/references/principles/asking.md
- 新規: plugins/spec-autopilot/references/principles/no-waiting.md
- 呼び出し元: なし
- 別の実装: plugins/spec-autopilot/hooks/session_start.py:48-50
  - メモ: ASK_FILE・ASK_HEADING で commands/spec.md の「## 問いの書き方」を読む。動かさないので変えない
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py plugins/spec-autopilot/tests/test_goal_command.py plugins/spec-autopilot/tests/test_spec_command.py -q -n auto

## 変えない挙動
- commands/*.md が指す references のファイルが実在する: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_referenced_files_exist
- CLI の案内が指す /autopilot の節が実在する: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_cli_messages_point_to_existing_command_sections

## 前提
- 目的に届く: 親の R1・R2 の原則の分（重なる規則の行き先を 1 か所にする）を満たす。振り分け役と索引は hr-6b-router
- 運用: 利用者が /autopilot を回すと、main が振り分け役と、そこから名指しされた段のファイルを読み、段のファイルの 1 行から原則のファイルを読む。手順書を直す人は、原則の規則を原則のファイル 1 か所で直す。人に問う範囲（(a)・(b)・(c)）を変えるときは、asking.md と一緒に、写しを持つ README.md:42・references/advisor-rule.md:9・hooks/session_start.py:32（とその文を固定する tests/test_autopilot.py:1726）を直す。最後の子（hr-8-status）のマージの後、この repo で 5 本目の spec が done になったら、利用者が main に頼んで親 spec の measure.py after を回させ、悪化なら revert の PR を作らせる
  - 人の発言: 「Fable の形で」
  - 人の発言: 「悪化時だけ戻す」
  - 人の発言: 「作る」
- 普通のやり方: 長い手順書は、段をまたぐ規則を 1 か所に置き、段のページからそこを指す。この plugin でも、相談役の規則を references/advisor-rule.md に置き、手順書から指している（commands/autopilot.md:84）
- 過去: 親 spec（docs/specs/2026-12-02-handbook-router）の承認で、原則を 3 本（問いの書き方・人を待って止まらない・規則は仕組みにする）と決めた。最初のこの子の spec は「規則は仕組みにする」を外していたが、相談役が親の範囲を狭めると指摘し、利用者が「作る」と決めた。変えるファイルが 5 本を超えるので、振り分け役の分を hr-6b-router に分けた
- 前提: 人に問う範囲の (a)・(b)・(c) を定める文は、手順書では A の 2 と人に戻るときの 2 か所にあり、C の頭には (c) と、自走に固有の価値観で決める手順がある
  - path: plugins/spec-autopilot/commands/autopilot.md:50（A の 2）
  - path: plugins/spec-autopilot/commands/autopilot.md:165（人に戻るとき）
  - path: plugins/spec-autopilot/commands/autopilot.md:94（C の頭）
- 前提: 人に問う範囲の写しは、手順書の外の README.md・references/advisor-rule.md・hooks/session_start.py にもある
  - path: plugins/spec-autopilot/README.md:42
  - path: plugins/spec-autopilot/references/advisor-rule.md:9
  - path: plugins/spec-autopilot/hooks/session_start.py:32
- 前提: 「ここからは人に確認しない。」は C の頭にあり、ほかの「人の返事を待たずに」「人の返事は待たない」は段に固有の手順の文の途中にある
  - path: plugins/spec-autopilot/commands/autopilot.md:94（C の頭）
  - path: plugins/spec-autopilot/commands/autopilot.md:64（目的の spec の (3)）
  - path: plugins/spec-autopilot/commands/autopilot.md:86（B の 5）
  - path: plugins/spec-autopilot/commands/autopilot.md:145（L の「人の返事は待たない」）
- 前提: 問いの書き方の実体は commands/spec.md の「## 問いの書き方」で、SessionStart の hook がその見出しを読む
  - path: plugins/spec-autopilot/hooks/session_start.py:48-50

## 作り方
1. 着手のとき、prepare-a.md・return.md・c-build.md を見出しで開く（行番号は前の子のマージでずれるので見出しで探す）
2. A の 2 の「人に問うのは、(a) …の 3 つだけで、答えで作るものが変わる問いに限る。」の文を asking.md へ中身を変えずに動かし、A の 2 のその位置に「人に問う範囲は原則の references/principles/asking.md に従う。」の 1 文を置く。「問いは 1 回に 1 つ。」と「それ以外の迷いは、4 のとおり価値観で決める。」から後は A の 2 に残す（「4 のとおり」は A の 4 を指すので動かさない）
3. 人に戻るときの「この 1 通で人に問うのは、(a) …の 3 つに当たる点だけにする。」の文を消し、同じ位置に「この 1 通で人に問うのは、原則の references/principles/asking.md の範囲に当たる点だけにする。」の 1 文を置く。「それ以外の迷いは、…」から後は残す
4. C の頭の「ここからは人に確認しない。」を no-waiting.md へ動かし、同じ位置に「原則の references/principles/no-waiting.md に従う。」の 1 文を置く。C の頭の価値観で決める手順は残す
5. 親 spec の対応表に、動かした文・消した文ごとの行を書く。旧版（この子の着手の時点の 3 本）と新版を突き合わせ、段から消えた文がどれも原則のファイルにあることを確かめる

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | A の 2 の範囲の文を asking.md へ動かし、人に戻るときの同じ文を消して、2 か所から asking.md を指す | 全部 |
| R2 | C の頭の文を no-waiting.md へ動かし、1 行を残す | 全部 |
| R3 | 対応表に行を書き、旧版と突き合わせ、回帰テストを回す | 全部 |
## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | `grep -c "(a) 答えを人しか持たない事実"` を references/stages と references/principles に回し、asking.md の文を旧版の A の 2 の文と比べる | stages で 0 件・asking.md で 1 件、asking.md の文は旧版の A の 2 の文と同じで、prepare-a.md と return.md が asking.md を指す |
| R2 | 手元で実物 | `grep -c "ここからは人に確認しない"` を references/stages と references/principles に回す | c-build.md で 0 件・no-waiting.md で 1 件、c-build.md に 1 行がある |
| R3 | 手元で実物 | 対応表の行を数え、`- 回帰テスト:` のコマンドを回す（全量は CI） | 動かした文・消した句ごとに行があり、行き先が空の行が 0 件、テストが通る |
- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: refactor
- 親 spec: 2026-12-02-handbook-router
- 親の要件: R1、R2
- 依る spec: 2026-12-02-hr-5-light-return
- 想定する脅威: 原則へ動かすときに、段のファイルから規則が消えて原則にも無い（対応表の行と、旧版との突き合わせで確かめる）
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
