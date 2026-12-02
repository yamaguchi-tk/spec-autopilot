# 手順書から、経緯の文と script・hook が判定している規則の文を外す

- ADR: docs/adr/2026-12-02-handbook-router.md

## 目的
目的の spec「/autopilot の手順書を、振り分け役・段ごとのファイル・原則に分ける」（docs/specs/2026-12-02-handbook-router）の子。親の目的は、175 行・約 93KB の `commands/autopilot.md` を、main が今の段のファイルだけを読めばよい形に分けることで、利用者は合格の条件に「Fable の形で」（対応表・新版での実走・マージ後の 5 本の比較）を選び、マージ後は「悪化時だけ戻す」と決めた。子は、変えるファイル（テストと docs の下を除く）が 5 本以下になるよう 8 本に分け、前の子の上に積む。この子は、分ける前に手順書の中身を減らす。経緯の文（「計測では」「事例では」）を親の ADR へ移し、script・hook がすでに判定している規則の文を消して、その判定の場所を対応表に書く。

## 要件
- R1: `commands/autopilot.md` の「計測では」「事例では」を含む経緯の文（10 行・語は 12 件）を外したとき、手順書の中のその語は 0 件になり、外した文は親の ADR（docs/adr/2026-12-02-handbook-router.md）の「## 経緯」の節に、元の段と項の名前と一緒に、外した文ごとに 1 項目で並ぶ。
- R2: script か hook（lint・approve・check・Stop hook・lineup.py など）が、止める・通すをすでに判定している規則の文は、手順書から消え、親 spec の対応表にその判定の path:行 が書かれる。判定のコードが見つからない規則は消さず、規則の中身（何を止め、何を通すか）は変えない。項の番号と見出しは残し、ほかのファイルが番号で名指しする項（「A の 3 の L の項」「C の 5」など）は、中身を減らしても項ごとは消さない。
- R3: 親 spec の対応表には、この子が外した・消した規則の文ごとに 1 行があり、行き先の空いた行は 0 件である。

## 非目標
- 親 spec のほかの要件（R1・R3・R6・R7・R8）。ほかの子が受け持つ
- 文を段のファイルへ動かすこと（後の子が受け持つ）
- script・hook に新しい判定を足すこと
- 「計測では」「事例では」のほかの言い回しの経緯の文（「公開の評価では」など）。後の子が動かすだけにする
- SessionStart の相談役の規則の文と hooks/session_start.py（利用者が「外して後に回す」と決め、shorten-advise で縮め済み）
- マージ後の 5 本の比較と revert の判定（親 spec の目的の確かめが受け持つ）
- 「## 自走の範囲」の QA の環境・書き込み先（親と同じ文にする決まりで写した。この子の QA は使わない）

## 影響範囲
- 変える: plugins/spec-autopilot/commands/autopilot.md:1-175（全体）
- 新規: docs/specs/2026-12-02-handbook-router/map.md
- 変える: docs/adr/2026-12-02-handbook-router.md:43-46（全体）
- 呼び出し元: なし
- 別の実装: plugins/spec-autopilot/tests/test_goal_command.py:18-24
  - メモ: 目的の spec の項（A の 3）の 1 行の中の `CLI ...` の呼び出しを読む。その行の文を減らしても、呼び出しは残す
- 別の実装: plugins/spec-autopilot/tests/test_advisor_approval.py:470-475
  - メモ: 「## 人に戻るとき」の後ろに fable-advisor・advice-checker・--by-advisor・lineup.py next・朝の報告の語があるかを見る。消す文がこれに触れたら、テストではなく残す文を見直す
- 別の実装: plugins/spec-autopilot/tests/test_autopilot.py:3754-3757
  - メモ: advisor-rule.md の「2 段の相談」の名指しを 3 か所と数える。84 行（B）の経緯の文を外しても、名指しは 3 か所残す
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py plugins/spec-autopilot/tests/test_goal_command.py plugins/spec-autopilot/tests/test_spec_command.py -q -n auto

## 変えない挙動
- commands/*.md が指す references のファイルが実在する: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_referenced_files_exist
- 目的の spec の手順の呼び出しが CLI の argparse で通る: plugins/spec-autopilot/tests/test_goal_command.py::test_goal_procedure_invocations_parse_with_the_real_argparse
- CLI の案内が指す /autopilot の節が実在する: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_cli_messages_point_to_existing_command_sections

## 前提
- 目的に届く: R2・R4・R5 のうち、経緯と検査済みの規則の分を満たす。分けるのは後の子で、ここだけでは読む量の多くは減らない
- 運用: 利用者が /autopilot を回すと、main が振り分け役と、そこから名指しされた段のファイルを読む。手順書を直す人は、親 spec のディレクトリの対応表（map.md）と段のファイルを直す。最後の子（hr-8-status）のマージの後、この repo で 5 本目の spec が done になったら、利用者が main に頼んで親 spec の measure.py after を回させ、親 spec の目的の確かめの基準で悪化なら revert の PR を作らせる
  - 人の発言: 「Fable の形で」
  - 人の発言: 「悪化時だけ戻す」
  - path: plugins/spec-autopilot/commands/autopilot.md:1-22（今は 1 枚の手順書の頭で、段の表と CLI の書き方を示す）
- 普通のやり方: 長い手順書は、入口（索引）と段ごとのページに分け、入口から今の段のページへ導く。この plugin でも、playbook・existing-repo・small-prototype を references に置き、要るときだけ読ませている（commands/autopilot.md:48、commands/autopilot.md:53）
- 過去: 親 spec（docs/specs/2026-12-02-handbook-router）の承認で、分け方と合格の条件を決めた。shorten-advise（PR 235・237）が SessionStart の手順を references/advisor-rule.md に移した前例がある
- 前提: 手順書の中の「計測では」「事例では」は 10 行（25・29・63・73・76・84・94・98・101・104 行。73 行と 94 行は 1 行に 2 語）
  - コマンド: `grep -c "計測では\|事例では" plugins/spec-autopilot/commands/autopilot.md` → 10
- 前提: lint・approve が止める規則（大きさの行の形・前提の形・要件と作り方の表・自走の範囲の 6 行など）は autopilot.py の lint の中にある
  - path: plugins/spec-autopilot/scripts/autopilot.py:586（lint の本体）
- 前提: 親の ADR の末尾に、経緯を並べる「## 経緯」の節がある
  - path: docs/adr/2026-12-02-handbook-router.md:43-46
- 前提: 合意の節は 24,002 バイトで、親の要件の段のファイル 1 本 24,000 バイト以下を、この子の削りで下回る必要がある
  - コマンド: `sed -n 71,91p plugins/spec-autopilot/commands/autopilot.md | wc -c` → 24002

## 作り方
1. 経緯の文を、親の ADR の「## 経緯」の節へ、元の段と項の名前を頭に付けて 1 項目ずつ移す。手順書の側は、規則の文だけを残す（経緯の文が規則の一部を言っているときは、その規則を短い文で残す）
2. 規則の文ごとに、それを判定するコードを grep で探す（ERROR・block・refuse の文）。見つかったものだけを消し、対応表に path:行 を書く。項の番号・見出しと、ほかのファイルが番号で名指しする項は残す
3. 対応表 `docs/specs/2026-12-02-handbook-router/map.md` を `| 旧版の段と項 | 文の頭（20 字ほど） | 行き先 | 読まれる phase |` の表で作り、この子が触れた行を書く

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 経緯の文を ADR の経緯の節へ移し、手順書から消す | 全部 |
| R2 | 判定のコードを grep で見つけた規則だけを消し、対応表に path:行 を書く | 全部 |
| R3 | 外した・消した文ごとに対応表の行を書く | 全部 |
## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | `grep -c "計測では\|事例では" plugins/spec-autopilot/commands/autopilot.md` を回し、ADR の経緯の節の項を数える | grep が 0 で、ADR の経緯の節に、外した 10 行が元の段の名前つきで並ぶ |
| R2 | 手元で実物 | 対応表の「script」「hook」の行の path:行 を全部 Read し、旧版との差分で消えた規則の文を数える。`- 回帰テスト:` のコマンドを回し（全量は CI） | どの行も、その規則を止める・通す判定のコードを指し、消えた規則の文の数と対応表の行の数が同じ。テストが通る |
| R3 | 手元で実物 | 対応表を読み、行き先の列が空の行を数える | 0 件 |
- 目的の確かめ: R2

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: refactor
- 親 spec: 2026-12-02-handbook-router
- 親の要件: R2、R4、R5
- 想定する脅威: 判定の無い規則を「検査済み」として消し、規則が黙って消える（対応表に判定の path:行 を書かせ、評価役が Read で確かめる）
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
