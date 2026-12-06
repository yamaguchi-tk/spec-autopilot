# (c) の例外の節を references の直下へ移し、hook・C の頭・README の指し先を替える

- ADR: docs/adr/2026-12-05-principles-removal.md

## 目的
目的の spec（2026-12-05-principles-removal）は、読まれず結果も変えない原則のファイルを外す。その中で asking.md の「(c) の例外」の節だけは、SessionStart の hook が毎回の起動でパスを直接指していて、外すと指し先が無くなる。この子は、その節を本文を変えずに `references/c-exception.md` へ移し、hook・C の頭・plugin の README が新しい置き場を指すようにする。次の子が asking.md を消しても、(c) の例外の指し先が残るようにするためである（人の発言「読むのが前提のフローだったらマズいし 読まなくても想定通り動くのなら無駄」）。

## 要件
- R1: 変えた後の plugin の `references/c-exception.md` は、base の asking.md の「## (c) の例外: 守りの側に強めるだけの直し」の節（見出しから、次の見出しの前まで）と本文が同じ節を持つ。
- R2: 変えた後、SessionStart の hook が出す相談役の規則・C の頭（c-build.md）・plugin の README が (c) の例外の置き場として指すパスは、どれも `references/c-exception.md` で、実在して R1 の節を持つ。

## 非目標
- asking.md と、asking.md を名指しするほかの行（索引・A の 2・人に戻るとき）を変えること（次の子で asking.md ごと消すので、それまでの 1 本の間は (c) の例外の節が asking.md と c-exception.md の 2 か所にある）
- (c) の例外の節の本文を変えること
- SessionStart の相談役の規則の本文の、(c) の例外のパスのほかの文を変えること
- c-build.md の no-waiting.md を指す文を変えること（3 本目の子で扱う）
- 版数を上げること

## 影響範囲
- 新規: plugins/spec-autopilot/references/c-exception.md
- 変える: plugins/spec-autopilot/hooks/session_start.py:28（ASKING_FILE）
- 変える: plugins/spec-autopilot/references/stages/c-build.md:5（全体）
  - メモ: 「守りの側に強めるだけの直しの例外は」の後のパスだけを替える
- 変える: plugins/spec-autopilot/README.md:43（全体）
  - メモ: 末尾の括弧のパスだけを替える
- 変える: plugins/spec-autopilot/tests/context-budget.json:33（全体）
  - メモ: c-exception.md の上限を足す
- 変える: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py:281-287（test_session_start_points_to_the_asking_file_with_the_c_exception）
- 呼び出し元: plugins/spec-autopilot/hooks/session_start.py:36
  - メモ: ADVISE の本文が ASKING_FILE のパスを埋め込む
- 同じ入力: なし
- 手本: plugins/spec-autopilot/references/advisor-rule.md:1（references の直下に置く、hook が名指しする手順のファイル）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py plugins/spec-autopilot/tests/test_context_budget.py plugins/spec-autopilot/tests/test_handbook_router.py plugins/spec-autopilot/tests/test_ladder_setup.py -q

## 変えない挙動
- hooks.json が指すスクリプトが実在する: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_hooks_json_points_to_existing_scripts
- 文書の字数が上限の中にある: plugins/spec-autopilot/tests/test_context_budget.py::test_every_document_is_within_its_limit
- 字数の上限のキーと対象の md がそろう: plugins/spec-autopilot/tests/test_context_budget.py::test_limits_json_and_targets_have_the_same_names
- 振り分け役の段の見出しと、phase ごとの次に読む段のファイル: plugins/spec-autopilot/tests/test_handbook_router.py::test_router_phase_table_covers_six_phases_and_light_and_every_path_exists

## 前提
- 目的に届く: この子で (c) の例外の指し先は asking.md から外れる。asking.md・索引・ほかの原則のファイルを消すのは後の子 2 本で、親の目的（読まれないファイルを外す）にはこの子だけでは届かない
- 運用: SessionStart の hook が毎回の起動で c-exception.md のパスを入れ、main は (c) の例外を使うときにそのファイルを読む
  - path: plugins/spec-autopilot/hooks/session_start.py:36（ADVISE の (c) の例外の文）
  - 人の発言: 「読むのが前提のフローだったらマズいし 読まなくても想定通り動くのなら無駄」
- 普通のやり方: hook が名指しする手順のファイルは references の直下に置く（advisor-rule.md と同じ置き方。下の前提）
- 前提: hook は相談役の手順のファイルを references の直下のパスで名指ししている
  - path: plugins/spec-autopilot/hooks/session_start.py:27（ADVISE_FILE）
- 過去: asking.md は handbook-router の hr-6-principles で手順書から分けて作った（`git log -- plugins/spec-autopilot/references/principles/asking.md` で確かめた）
- 前提: (c) の例外の節を指すのは、hook の ASKING_FILE・c-build.md の 5 行目・README の 43 行目・wiring のテストだけ
  - コマンド: `git grep -n -E "asking\.md|ASKING_FILE|\(c\) の例外" -- plugins CLAUDE.md README.md` → hook 2 行・README 1 行・c-build 1 行（no-waiting と同じ行）・prepare-a 1 行（人に問う範囲）・return 1 行（人に戻るとき）・索引 1 行・budget 1 行・wiring のテスト 5 行・asking.md 自身 3 行（1 行目の説明・節の見出し・節の本文）
- 前提: 文書の字数の上限は context-budget.json がファイルごとに持ち、テストが守らせる
  - path: plugins/spec-autopilot/tests/context-budget.json:33

## 作り方
asking.md の 7〜17 行目（「## (c) の例外: 守りの側に強めるだけの直し」の節）を、本文を変えずに新しい `references/c-exception.md` に写し、先頭に「SessionStart の相談役の規則と C の頭が指す、(c) の例外の手続き」の 1 行の説明を置く。asking.md は変えない（次の子で消す。この子で asking.md も変えると、変えるファイルが 6 本になり大きさが L になる）。hook の ASKING_FILE を C_EXCEPTION_FILE に改名して c-exception.md を指し、ADVISE の埋め込みも同じ名前にする。c-build.md の 5 行目と README の 43 行目は、パスだけを替える。wiring のテストは、hook が指すファイルが c-exception.md で、実在して節を持ち、ADVISE がそのパスを含むことを確かめる形にする。context-budget.json に c-exception.md の上限を足す。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | asking.md の節を本文を変えずに c-exception.md へ写す | 全部 |
| R2 | hook の定数・c-build.md・README のパスを c-exception.md に替え、wiring のテストで実在と節を確かめる | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | base の asking.md の節と c-exception.md の節を取り出して diff する | 節の本文の差分が 0 |
| R2 | 手元で実物 | SessionStart の hook を手元の repo で起動して出力を取り、相談役の規則・c-build.md・README が (c) の例外として指すパスを取り出して `ls` し、節の見出しを grep する | 3 か所とも `references/c-exception.md` を指し、実在して節を持つ |

- 目的の確かめ: R2

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: なし（文書と hook が指すパスの整理で、機能・不具合・IaC・外部サービス・コードの構造のどれでもない）
- 親 spec: 2026-12-05-principles-removal
- 親の要件: R2
- 想定する脅威: 事故だけ（指し先を替え損ねて、hook が無いファイルを指す）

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
