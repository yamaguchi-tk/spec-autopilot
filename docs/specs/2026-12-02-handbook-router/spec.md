# /autopilot の手順書を、振り分け役・段ごとのファイル・原則に分ける

- ADR: docs/adr/2026-12-02-handbook-router.md

## 目的
`commands/autopilot.md` は 175 行・約 93KB の 1 枚の文書で、/autopilot のどの段にいても全部を読む作りになっている。1 行に規則と経緯（「計測では」「事例では」の文が 10 か所）と例外が重なり、読む側（main）が今の段に要る規則を拾い損ねる。cut-needless-approvals の分析では、文で書いた規則が守られない場面が続き、利用者は改善案の 1 つに「手順書の分割」を挙げ、cut-needless-approvals の非目標に「この spec の done の後に別の目的の spec にする」と決めた（docs/specs/2026-12-01-cut-needless-approvals/spec.md の非目標）。

この spec では、手順書を次の 3 つに分ける。main は今の段のファイルだけを読めばよくなり、経緯は ADR に、script と hook が検査している規則は script と hook に任せる。

- 振り分け役（`commands/autopilot.md`）: 今の phase と状態から、次に読む段のファイルを決める
- 段ごとのファイル: 準備と壁打ち・合意・自走・軽量フロー・人に戻るとき
- 原則: 段をまたいで効く規則（問いの書き方・人を待って止まらない・規則は仕組みにする）。相談役の規則は、shorten-advise が作った `references/advisor-rule.md` を指す

合格の条件は、利用者が「Fable の形で」と選んだ 3 つにする。対応表で規則の行き先が全部あること、新版だけで小さい spec を実物で done まで回すこと、マージ後の 5 本で旧版と比べ、悪くなったときだけ戻すことである（利用者:「悪化時だけ戻す」）。

## 要件
- R1: 分けた後、`commands/autopilot.md` は振り分け役だけを持ち、150 行以下・16,000 バイト以下で、phase（discovery・queued・building・wait・blocked・done）と軽量フローのそれぞれについて、次に読む段のファイルを示す。段のファイルは 1 本ずつ 24,000 バイト以下で、原則の索引は `references/advisor-rule.md` も指す。
- R2: 分ける前の `commands/autopilot.md` の規則の文（番号つきの項と、`- ` の項の 1 つずつ）ごとに、この spec のディレクトリの対応表（`map.md`）に行き先（新しいファイルの path:行・script か hook の path:行・ADR の path・消した理由のどれか）と、読まれる phase を書いたとき、行き先の無い規則は 0 件になる。
- R3: 振り分け役と `autopilot.py status` の出力から辿って、段のファイルと原則のファイルのどれにも届く（どこからも名指しされないファイルは 0 件）。
- R4: 分けた後の振り分け役・段のファイル・原則のファイルには、「計測では」「事例では」で始まる経緯の文が 0 件で、移した経緯はこの spec の ADR に、元の段の名前と一緒に残る。
- R5: script か hook がすでに止める・通すを判定している規則の文は、段のファイルから消え、対応表にその判定の path:行 を書く。規則の中身（何を止め、何を通すか）は変えない。
- R6: `autopilot.py status <dir>` は、どの phase でも、次に読む段のファイルの絶対パスを `次に読む: <path>` の 1 行で出す。discovery では、spec.md の「## 要件」に `- R<n>:` の行が無ければ準備と壁打ちの段、あれば合意の段のファイルを出し、state.json の `light` が真なら軽量フローの段のファイルを出す。SessionStart の続きの知らせは、このセッションが引き受けた spec（status の行を出す spec）について、この行も出す。
- R7: `commands/autopilot.md` をファイルの名前で名指ししていたファイル（scripts・agents・references・templates・`commands/spec.md`・README・tests）は、新しい置き場の段のファイルを指し、全量のテストが通る。
- R8: マージの前に、新版の plugin（`claude --plugin-dir <worktree>/plugins/spec-autopilot`）だけで、使い捨ての新しい repo に小さい CLI を作る大きさ S の spec を 1 本回したとき、spec は done まで届き、その transcript には、通った段ごとに段のファイルの Read がある。

## 非目標
- SessionStart の相談役の規則の文（shorten-advise〔PR 235〕で縮め済み。この spec では変えない）。引き受けていない spec と done の spec について SessionStart が status の行を出さない今の扱いも変えない
- 規則の中身を変えること（止める・通すの判定、問う範囲、手順の順番）。この spec は置き場所と、経緯・重複の文を動かす・消すだけにする
- 段と項の呼び名（「A の 0」「B の 3」「C の 5」「人に戻るとき」など）を変えること。段のファイルは元の見出しと項の番号を保つので、呼び名だけで名指しする文（scripts の案内・playbook の見出し・existing-repo の見出し・test_consent の docstring・CLAUDE.md の「C の 5」）は直さない
- `commands/spec.md`（壁打ちの手順）の分割。名指しを新しい置き場に合わせる直しだけをする
- 異常の型（transcript.py の ANOMALY_KINDS）を増やすこと。マージ後の比較は、今ある 4 種と runs.jsonl の数で行う
- Issue #244〜#249 の直し

## 影響範囲
- 変える: plugins/spec-autopilot/commands/autopilot.md:1-175（全体）
- 新規: plugins/spec-autopilot/references/stages/prepare-a.md
- 新規: plugins/spec-autopilot/references/stages/b-agree.md
- 新規: plugins/spec-autopilot/references/stages/c-build.md
- 新規: plugins/spec-autopilot/references/stages/light.md
- 新規: plugins/spec-autopilot/references/stages/return.md
- 新規: plugins/spec-autopilot/references/principles/index.md
- 新規: plugins/spec-autopilot/references/principles/asking.md
- 新規: plugins/spec-autopilot/references/principles/no-waiting.md
- 新規: plugins/spec-autopilot/references/principles/rules-as-code.md
- 新規: plugins/spec-autopilot/scripts/handbook.py
- 新規: plugins/spec-autopilot/tests/test_handbook.py
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1231-1265（status）
- 変える: plugins/spec-autopilot/scripts/transcript.py:8（全体）
- 変える: plugins/spec-autopilot/scripts/light.py:12（全体）
- 変える: plugins/spec-autopilot/scripts/advisor_approval.py:37（全体）
- 変える: plugins/spec-autopilot/scripts/watch.py:5（全体）
- 変える: plugins/spec-autopilot/commands/spec.md:16-17（全体）
- 変える: plugins/spec-autopilot/commands/spec.md:27（全体）
- 変える: plugins/spec-autopilot/commands/spec.md:41（全体）
- 変える: plugins/spec-autopilot/commands/spec.md:58-65（全体）
- 変える: plugins/spec-autopilot/references/existing-repo.md:3（全体）
- 変える: plugins/spec-autopilot/references/existing-repo.md:23-24（全体）
- 変える: plugins/spec-autopilot/references/after-pr.md:3（全体）
- 変える: plugins/spec-autopilot/references/after-pr.md:25（全体）
- 変える: plugins/spec-autopilot/references/small-prototype.md:3（全体）
- 変える: plugins/spec-autopilot/references/dead-end.md:9（全体）
- 変える: plugins/spec-autopilot/references/playbooks/feature.md:21（全体）
- 変える: plugins/spec-autopilot/references/playbooks/iac.md:10（全体）
- 変える: plugins/spec-autopilot/templates/spec.md:56（全体）
- 変える: plugins/spec-autopilot/agents/autopilot-reviewer.md:11（全体）
- 変える: plugins/spec-autopilot/agents/autopilot-reviewer-fable.md:11（全体）
- 変える: plugins/spec-autopilot/agents/autopilot-reviewer-xhigh.md:11（全体）
- 変える: plugins/spec-autopilot/README.md:20（全体）
- 変える: plugins/spec-autopilot/tests/test_advisor_approval.py:470-475（test_commands_autopilot_gives_the_two_stage_night_procedure_with_flags_the_cli_accepts）
- 変える: plugins/spec-autopilot/tests/test_autopilot.py:3754-3757（test_session_start_names_the_advisor_procedure_doc_that_autopilot_md_points_at）
- 変える: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py:61-67（test_cli_messages_point_to_existing_command_sections）
  - メモ: 見出しを autopilot.md だけでなく段のファイルからも読むよう直す。案内の文（out.py:17・outside.py:78-80 など）は、見出しを保つので直さない
- 変える: plugins/spec-autopilot/tests/test_goal_command.py:18-24（goal_bullet）
- 変える: plugins/spec-autopilot/tests/test_import_layers.py:169（test_autopilot_imports_twenty_one_scripts_modules）
  - メモ: status が handbook を import すると、autopilot.py が import する下の層の数が 21 から 22 になる。handbook を下の層の集合に足し、数を直す
- 呼び出し元: plugins/spec-autopilot/hooks/session_start.py:98
- 別の実装: plugins/spec-autopilot/tests/test_spec_command.py:14
  - メモ: commands/*.md の `commands/<x>.md` の参照が実在するかを見る。段のファイルの参照も同じ形で見るよう広げるかは子 2 で決める
- 別の実装: plugins/spec-autopilot/scripts/out.py:17
  - メモ: `/autopilot の「done の後に直しを頼まれたとき」` を案内する。見出しを段のファイルで保つので変えない（tests/overnight_equivalence_expected.json:661 の期待値も変わらない）
- 手本: plugins/spec-autopilot/references/advisor-rule.md:1-39（shorten-advise が SessionStart の文から手順を外へ移した文書）
- 同じ入力: phase、light、SPEC_AUTOPILOT_HOME、CLAUDE_PLUGIN_ROOT
  - メモ: autopilot.py は 1,496 行で、利用者の目安の 1,500 行に近い。phase と段のファイルの対応は handbook.py に置き、status はそれを 1 行で呼ぶ
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py plugins/spec-autopilot/tests/test_goal_command.py plugins/spec-autopilot/tests/test_spec_command.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_overnight_equivalence.py plugins/spec-autopilot/tests/test_consent.py -q -n auto

## 変えない挙動
- SessionStart は壁打ち中の spec の状態を出し、記録には足さない: plugins/spec-autopilot/tests/test_autopilot.py::test_session_start_reports_discovery_without_recording_it
- status は phase・予算・残りを出す: plugins/spec-autopilot/tests/test_autopilot.py::test_status_shows_phase_budget_and_what_is_left
- done の後の status は戻り方を出す: plugins/spec-autopilot/tests/test_autopilot.py::test_status_after_done_shows_how_to_return
- 夜の dispatch・await の出力は今と同じ: plugins/spec-autopilot/tests/test_overnight_equivalence.py
- commands/*.md の相互参照が実在する: plugins/spec-autopilot/tests/test_spec_command.py

## 前提
- 目的に届く: R1〜R8 で、main が読む量は今の段のファイルと振り分け役だけになる。読む量が減って規則が守られるようになるかは、マージ後の 5 本でしか分からない（QA の方向性の目的の確かめ）。守られない原因が量でなければ、数は変わらない
- 運用: 利用者が /autopilot を回すと、main が振り分け役と status の `次に読む:` の行から段のファイルを読む。手順書を直す人は、対応表と段のファイルを直す。子 2 のマージの後、この repo で 5 本目の spec が done になったら、利用者が main に頼んで measure.py after を回させ、QA の方向性の基準で悪化を判定し、悪化なら revert の PR を作らせる
  - 人の発言: 「Fable の形で」
  - 人の発言: 「悪化時だけ戻す」
  - path: plugins/spec-autopilot/hooks/session_start.py:98（引き受けた spec の再開のとき status の行を知らせに出す）
- 普通のやり方: 長い手順書は、入口（索引）と段ごとのページに分け、入口から今の段のページへ導く。この plugin でも、playbook・existing-repo・small-prototype・after-pr・dead-end を references に置き、要るときだけ読ませている（commands/autopilot.md の A の 0）
- 過去: shorten-advise（PR 235・237）が、SessionStart の相談役の規則から 2 段の相談の手順を `references/advisor-rule.md` に移し、autopilot.md の 3 か所の名指しをそこへ向けた。手順書を分ける PR・spec は gh と git grep で 0 件（`gh pr list --state all --search "手順書の分割"`）。cut-needless-approvals が非目標でこの spec を予告した
- 前提: status は phase ごとの続け方の行を返し、SessionStart は、このセッションが引き受けた spec の再開のときだけそれを知らせに出す（引き受けていない spec は場所と phase だけ、done は出さない）
  - path: plugins/spec-autopilot/scripts/autopilot.py:1231-1265
  - path: plugins/spec-autopilot/hooks/session_start.py:85-102
- 前提: 手順書をファイルの名前で読むテストが 4 本ある
  - path: plugins/spec-autopilot/tests/test_advisor_approval.py:470-475（`## 人に戻るとき` の後ろを切り出す）
  - path: plugins/spec-autopilot/tests/test_autopilot.py:3754-3757（advisor-rule.md の名指しが 3 か所）
  - path: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py:61-67（scripts の「/autopilot の「節」」と見出し）
  - path: plugins/spec-autopilot/tests/test_goal_command.py:18-24（目的の spec の項の 1 行）
- 前提: 異常は transcript ごとに 4 種（空の turn の block・裏で走った agent・承認後に人へ問い・待ちの poll）を数え、runs.jsonl の done の行は承認からの分と大きさと手戻りの元と軽量フローかを持つ
  - path: plugins/spec-autopilot/scripts/transcript.py:10
  - path: plugins/spec-autopilot/scripts/runlog.py:53-57
  - コマンド: `python3 docs/specs/2026-12-02-handbook-router/measure.py before 2026-12-02T12:00:00` → 本数 10、承認から done の分の中央値 45.75、block の行 / 本 0.00、手戻りの PR / 本 0.00、異常（4 種の合計） / 本 0.10
- 前提: 軽量フローの spec は state.json の `light` が真になる
  - path: plugins/spec-autopilot/scripts/light_rules.py:143
- 前提: 開発中の plugin は `claude --plugin-dir <worktree>/plugins/spec-autopilot` で試せる
  - path: CLAUDE.md:19

## 作り方
目的の spec として 1 回承認し、子 2 本に分ける。先に削り、そのあと分ける。中身を変える PR と、文を動かすだけの PR を分けて、それぞれの差分を確かめやすくする。

1. 子 1（消す。R4・R5、R2 の対応表の消した分）
   - 「計測では」「事例では」の経緯の文を、この spec の ADR の「経緯」の節へ、元の段の名前と一緒に移す
   - script・hook が判定している規則の文（lint・approve・check・Stop hook が ERROR や block で止めるもの）を消し、対応表にその判定の path:行 を書く。判定が無い規則は消さない
   - 対応表 `map.md` を作り、消した文と移した文の行を書く
2. 子 2（分ける。R1・R3・R6・R7・R8、R2 の残り）
   - 子 1 の後に残った文を、中身を変えずに `references/stages/` の 5 本（prepare-a・b-agree・c-build・light・return）と `references/principles/` の 3 本へ動かす。段のファイルは元の見出しと項の番号（「## B. 合意」の 1〜5 など）を保つ。`commands/autopilot.md` は、phase と次に読むファイルの 1 つの表と、原則の索引への道だけにする。対応表に残りの行を書く
   - `scripts/handbook.py` に phase と段のファイルの対応（discovery は spec.md の要件の行の有無で分け、`light` は軽量フロー）を置き、status が 1 行で呼ぶ。autopilot.py の行数は増やさない（status の中の行を handbook に寄せて相殺する）
   - ファイルの名前で名指しする側（scripts の docstring・agents・references・templates・commands/spec.md・README・tests）を新しい置き場に直す
   - マージの前に、新版だけで小さい S の spec を 1 本回し、transcript の Read を数える
3. マージ後: 次の 5 本で `measure.py after` を回し、基準値と比べる（QA の方向性の目的の確かめ）

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 子 2 で残った文を段と原則のファイルへ動かし、autopilot.md を phase の表と読む順だけにする | 全部 |
| R2 | 子 1 と子 2 が、消した・移した・動かした文ごとに map.md の行を書き、評価役が旧版の項を数えて突き合わせる | 全部 |
| R3 | 振り分け役の表と handbook.py の対応に全ファイルを載せ、どこからも名指しされないファイルが無いかを評価役が数える | 全部 |
| R4 | 子 1 で経緯の文を ADR の経緯の節へ移す | 全部 |
| R5 | 子 1 で判定の path:行 を確かめた規則の文だけを消し、対応表に path:行 を書く | 全部 |
| R6 | handbook.py に phase と段のファイルの対応を置き、status が 1 行で呼ぶ | 全部 |
| R7 | ファイルの名前で名指しする側を新しい置き場に直し、5 本のテストを新しい置き場を読む形に直す | 全部 |
| R8 | 子 2 のマージの前に、使い捨ての repo で新版だけを読ませて S の spec を回し、transcript の Read を数える | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | `wc -l -c` を振り分け役と段のファイルに回し、振り分け役の表のパスを `ls` する | 振り分け役は 150 行以下・16,000 バイト以下で、phase 6 つと軽量フローの行があり、表のパスが全部実在する。段のファイルは全部 24,000 バイト以下 |
| R2 | 手元で実物 | 旧版（init の時点の commit）の autopilot.md の番号つきの項と `- ` の項を数え、map.md の行と突き合わせる | 旧版の項の数と map.md の行の数が同じで、行き先が空の行が 0 件。行き先の path:行 を 5 本抜き取って読むと、その規則の文か判定がある |
| R3 | 手元で実物 | references/stages と references/principles のファイルごとに、振り分け役か status の出力に名前があるかを grep する | 名指しされないファイルが 0 件 |
| R4 | 手元で実物 | 振り分け役・段・原則のファイルを「計測では」「事例では」で grep し、ADR の経緯の節を読む | grep が 0 件で、旧版の 10 か所が ADR に元の段の名前つきで並ぶ |
| R5 | 手元で実物 | map.md の「script」「hook」の行の path:行 を全部 Read する | どの行も、その規則を止める・通す判定のコードを指す |
| R6 | 手元で実物 | 一時 repo で phase ごとの state.json（discovery は要件の行の有無の 2 通り、`light` が真の 1 通りを足す）を作り、`autopilot.py status` と、引き受けた spec で SessionStart の hook を回す | どの場合も `次に読む: <絶対パス>` が 1 行出て、パスが実在し、discovery の 2 通りと軽量フローで違うファイルを指す。autopilot.py の行数が 1,496 行以下 |
| R7 | 手元で実物 | 全量のテストを回し、`commands/autopilot.md` の名指しを plugin の中で grep する | テストが全部通り、grep が振り分け役そのものを指す行だけになる |
| R8 | 手元で実物 | `mktemp -d` で作った使い捨ての repo で、`claude --plugin-dir <worktree>/plugins/spec-autopilot` で /autopilot を回し、小さい CLI の S の spec を done まで回す。transcript の Read の file_path を数える | state.json が done で、壁打ち・合意・自走の段のファイルの Read がそれぞれ 1 回以上ある |

- 目的の確かめ: マージ後（子 2 のマージの後に done になった、この repo の大きさ L 以外の spec 5 本で `python3 docs/specs/2026-12-02-handbook-router/measure.py after <子 2 のマージの日時>` を回し、基準値と比べる。承認から done の分の中央値が 68.6 分〔基準 45.75 の 1.5 倍〕を超えるか、block の行 / 本・手戻りの PR / 本のどれかが 0.40〔5 本で 2 件〕以上か、異常 / 本が 1.00 以上なら悪化として子 2 と子 1 を revert する。そうでなければ分けた形を残し、結果をこの spec の ADR に書く）

## 制約
- 予算: 240 分
- 大きさ: L
- playbook: refactor
- 想定する脅威: 規則の文を「script が検査している」として消したが、実は判定が無く、規則が黙って消える（対応表に判定の path:行 を書かせ、評価役がそれを Read で確かめる）
- 想定する脅威: 分けた後、main が振り分け役だけを読んで段のファイルを読まずに進む（status の `次に読む:` と R8 の Read の数で確かめる）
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
