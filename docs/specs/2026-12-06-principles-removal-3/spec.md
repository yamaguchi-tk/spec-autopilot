# 原則の索引と、規則は仕組み・セッションの 2 本の原則のファイルを消し、振り分け役の索引の行を外す

- ADR: docs/adr/2026-12-05-principles-removal.md

## 目的
目的の spec（2026-12-05-principles-removal）は、読まれず結果も変えない原則のファイルを外す。子 1・子 2（PR #345・#347）で、(c) の例外の節を `references/c-exception.md` に移し、asking.md を消した。この子は、振り分け役が「人に問う・示す・待つ・規則を足す・セッションを分ける前に読む」と書いている原則の索引と、索引だけが名指ししている 2 本（rules-as-code.md・sessions.md）を消し、振り分け役から索引を読む行を外す。12/03 以降に段のファイルを読んだ 23 本のうち、索引を開いたのは 10 本、rules-as-code.md・sessions.md は各 1 本だった（人の発言「読むのが前提のフローだったらマズいし 読まなくても想定通り動くのなら無駄」）。

## 要件
- R1: 変えた後の plugin に `references/principles/index.md`・`rules-as-code.md`・`sessions.md` は無く、plugin・repo の root の CLAUDE.md・README.md（docs/specs・docs/adr を除く）に、この 3 本と `principles/index.md` の名指しが 0 件である。
- R2: 変えた後の振り分け役（commands/autopilot.md）は、原則の索引を読む指示を持たず、phase ごとに次に読む段のファイルの表は今のまま残る。

## 非目標
- no-waiting.md と、それを指す c-build.md の C の頭の文・transcript.py の docstring を変えること（次の子で扱う）
- repo の root の CLAUDE.md を変えること（次の子で、親の R4・R5 として扱う）
- 消した原則の中身（規則は判定のコードが正本・セッションを分ける 5 つの場合）を、hook の判定や別のファイルに移すこと（親の非目標のとおり、読まれずに守られていたので移さずに外す。セッションの分け方は利用者の memory にも同じ決まりがある）
- 過去の spec・ADR・map.md の記録を書き換えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/references/principles/index.md（全体）
  - メモ: 消す
- 変える: plugins/spec-autopilot/references/principles/rules-as-code.md（全体）
  - メモ: 消す
- 変える: plugins/spec-autopilot/references/principles/sessions.md（全体）
  - メモ: 消す
- 変える: plugins/spec-autopilot/commands/autopilot.md:32（全体）
  - メモ: 索引を読む行を消す
- 変える: plugins/spec-autopilot/tests/context-budget.json:34-37（全体）
  - メモ: 消す 3 本のキーを外す（no-waiting.md のキーは残す）
- 変える: plugins/spec-autopilot/tests/test_handbook_router.py:1-12（全体）
  - メモ: docstring と INDEX の定数から索引を外す
- 変える: plugins/spec-autopilot/tests/test_handbook_router.py:39-66（test_router_keeps_the_stage_headings_and_the_index_line、test_every_stage_and_principle_file_is_named_by_the_router_or_the_index、test_principles_index_points_at_five_existing_targets、test_rules_as_code_points_at_the_repo_map_that_exists）
- 呼び出し元: なし
- 同じ入力: なし
- 手本: plugins/spec-autopilot/commands/autopilot.md:23-30（phase ごとに次に読む段のファイルの表。残す側）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_handbook_router.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py plugins/spec-autopilot/tests/test_context_budget.py plugins/spec-autopilot/tests/test_spec_command.py -q

## 変えない挙動
- 振り分け役の段の見出しと、phase ごとの次に読む段のファイル: plugins/spec-autopilot/tests/test_handbook_router.py::test_router_phase_table_covers_six_phases_and_light_and_every_path_exists
- 振り分け役の大きさの上限: plugins/spec-autopilot/tests/test_handbook_router.py::test_router_stays_within_150_lines_and_16000_bytes
- 段のファイルが指す references の md が実在する: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_referenced_files_exist
- commands/・references/stages/・principles の md が書く `commands/<x>.md` の参照が実在する: plugins/spec-autopilot/tests/test_spec_command.py::test_every_commands_md_reference_in_commands_stages_and_principles_exists
- 文書の字数が上限の中にある: plugins/spec-autopilot/tests/test_context_budget.py::test_every_document_is_within_its_limit
- 字数の上限のキーと対象の md がそろう: plugins/spec-autopilot/tests/test_context_budget.py::test_limits_json_and_targets_have_the_same_names

## 前提
- 目的に届く: この子で索引・規則は仕組み・セッションの 3 本が消え、振り分け役は索引を読ませない。no-waiting.md と CLAUDE.md の 2 点は次の子なので、親の目的にはこの子だけでは届かない。消した中身（判定は CLI と hook の文に従う、セッションを分ける 5 つの場合）は plugin の文から消える（親の ADR の失うもの）
- 運用: main は振り分け役の phase の表から段のファイルだけを読み、毎回効かせる規則は SessionStart と Stop の hook の本文から受け取る
  - path: plugins/spec-autopilot/commands/autopilot.md:23-30（phase の表）
  - path: docs/adr/2026-12-05-principles-removal.md:35（Consequences: main は振り分け役と段のファイルだけを読む）
  - 人の発言: 「読むのが前提のフローだったらマズいし 読まなくても想定通り動くのなら無駄」
- 普通のやり方: 振り分け役は phase ごとに次に読むファイルだけを名指しし、毎回の規則は hook が入れる（親の ADR の Decision。下の前提）
- 前提: 親の ADR は選択肢 1（索引と原則のファイルを消す）を選んだ
  - path: docs/adr/2026-12-05-principles-removal.md:26
- 過去: 索引と rules-as-code.md は handbook-router の hr-6-principles・hr-6b-router で作り、sessions.md は long-session-principle で足した（`git log -- plugins/spec-autopilot/references/principles` で確かめた）
- 前提: 索引・rules-as-code.md・sessions.md を名指しするのは、振り分け役の 32 行目・索引自身・2 本の 1 行目・context-budget.json の 3 行・handbook_router のテストだけ
  - コマンド: `git grep -n -E "principles/index|rules-as-code|sessions\.md" -- plugins CLAUDE.md README.md` → autopilot.md 1・index.md 2・rules-as-code.md 1・sessions.md 1・budget 3・handbook_router のテスト 5
- 前提: 段のファイルと段の外の md で、索引を名指しする行は振り分け役の 32 行目だけ
  - path: plugins/spec-autopilot/commands/autopilot.md:32

## 作り方
索引・rules-as-code.md・sessions.md を消し、振り分け役の 32 行目（索引を読む行）を消す。context-budget.json から 3 本のキーを外す。handbook_router のテストは、docstring と INDEX の定数から索引を外し、見出しのテストから索引の行の assert を外し、名指しのテストは段のファイル（references/stages）が振り分け役に名指しされることだけを見る形にし、索引のテストと rules-as-code のテストを消す（消すファイルの中身を確かめるテストで、ファイルごと無くなる）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 3 本を消し、budget のキーとテストの名指しを外す | 全部 |
| R2 | 振り分け役の 32 行目を消し、phase の表は変えない | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | `ls plugins/spec-autopilot/references/principles` と `git grep -n -E "principles/index\|rules-as-code\|principles/sessions" -- plugins CLAUDE.md README.md` を回す | 3 本が無く、grep が 0 件 |
| R2 | 手元で実物 | 振り分け役を読み、回帰テストのコマンドを回す | 索引を読む指示が無く、phase の表が base と同じで、テストが全部通る |

- 目的の確かめ: R2

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: なし（文書の整理で、機能・不具合・IaC・外部サービス・コードの構造のどれでもない）
- 親 spec: 2026-12-05-principles-removal
- 親の要件: R1、R3
- 想定する脅威: 事故だけ（振り分け役の表まで消して、main が段のファイルを読めなくなる）

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境:
- QA の書き込み先:
- デプロイの起動:
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: なし
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
