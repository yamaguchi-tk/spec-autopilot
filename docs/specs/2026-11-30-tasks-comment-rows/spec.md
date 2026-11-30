# tasks.md の複数行のコメントの中の行を、handoff・dispatch・朝の報告がタスクとして数えない

- ADR: docs/adr/2026-11-30-tasks-comment-rows.md

## 目的
人の発言:「まとめて対応できるものはまとめて対応して」「優先度が高いものを先に」。Issue 182 を直す。

観測: overnight.py の checked_tasks と morning.py の task_rows は、tasks.md を行ごとに TASK の正規表現で読み、複数行のコメント（`<!--` から `-->` まで）の中の行もタスクとして数える。複数行のコメントの中に `- [x] T1: … [R1]` があると、本物の T1 の行が `[ ]` のままでも handoff の [x] の検査が通る。同じ tasks.md を読む check（autopilot.py の _task_problems）は、1 行のコメントだけを読み飛ばし、複数行のコメントは `<!--` の行を「行の形が読めない」にして止める。最後は check が止めるので、害は評価役が 1 巡多く回ることにとどまる。

できあがったら、handoff・dispatch・朝の報告は、tasks.md のコメントの外のタスクの行だけを読む。

## 要件
- R1: tasks.md の複数行のコメントの中に `- [x] T1: 例 [R1]` の行があり、コメントの外の T1 の行が `[ ]` のとき、`overnight.py handoff <dir> --task T1` は「T1 が tasks.md で [x] になっていない」を出して止まる。
- R2: tasks.md の複数行のコメントの中にだけタスクの行（例: `- [ ] T9: 例 [R9]`）があるとき、`overnight.py dispatch` と朝の報告は、そのタスクと要件を数えない。
- R3: コメントの無い tasks.md と、1 行のコメントのある tasks.md を読むとき、handoff・dispatch・朝の報告の出力は今と同じになる。

## 非目標
- check（_task_problems）の書式の検査を変えること
- コメントの中の書き方の例を名指しする句（example_hint）を変えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/overnight.py:454-457（checked_tasks）
- 変える: plugins/spec-autopilot/scripts/morning.py:156-164（task_rows）
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:463
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:518
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:732
- 呼び出し元: plugins/spec-autopilot/scripts/morning.py:139
- 手本: plugins/spec-autopilot/scripts/overnight.py:530（example_hint。stages.COMMENT_BLOCK でコメントを読む）
- 手本: plugins/spec-autopilot/tests/test_overnight.py:624（コメントの中の例の行の handoff のテスト）
- 同じ入力: tasks.md
  - メモ: check（autopilot.py:649-668 の _task_problems）も tasks.md を読むが、非目標のとおり直さない
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_ladder.py -q -n auto
  - メモ: 全量は PR の CI が回す（CLAUDE.md:5）

## 変えない挙動
- handoff の [x] の検査と、例の行の名指し: plugins/spec-autopilot/tests/test_overnight.py::test_handoff_names_the_example_line_in_the_comment_when_it_was_checked_instead_of_the_task
- handoff の [x] の検査: plugins/spec-autopilot/tests/test_overnight.py::test_handoff_requires_a_new_commit_and_checked_tasks
- 最後のタスクを閉じたときの「遊べます」の促し: plugins/spec-autopilot/tests/test_overnight.py::test_handoff_prompts_the_playable_line_only_when_every_task_is_checked

## 前提
- 目的に届く: handoff・dispatch・朝の報告の 3 つの読み手を、COMMENT_BLOCK でコメントを外す読み方にそろえる。check の書式の検査は変えない
- 運用: main が commands/autopilot.md の C の 2・3 のとおり dispatch と handoff を打ち、done・block のときに朝の報告が出る
  - path: plugins/spec-autopilot/commands/autopilot.md:101
- 普通のやり方: 書式の中のコメントは、読む前に取り除く。この repo の example_hint と、spec.md の節の読み方も COMMENT_BLOCK で外している
- 前提: example_hint は stages.COMMENT_BLOCK でコメントを読む
  - path: plugins/spec-autopilot/scripts/overnight.py:530
- 過去: tasks.md のコメントの中の例の行に実装役が印を付けた事例から、example_hint を足した（test_overnight.py:624）
- 前提: checked_tasks は、tasks.md の全部の行に TASK を当てる
  - path: plugins/spec-autopilot/scripts/overnight.py:456
- 前提: task_rows も、全部の行に TASK を当てる
  - path: plugins/spec-autopilot/scripts/morning.py:160-163
- 前提: stages.COMMENT_BLOCK は `<!--` から `-->` までを、行をまたいで当てる。閉じていない `<!--` には当たらず、その後ろの行は外さない
  - path: plugins/spec-autopilot/scripts/stages.py:46
- 前提: check は 1 行のコメントだけを読み飛ばし、複数行のコメントの `<!--` の行を形の誤りにし、中のタスクの行は数える
  - path: plugins/spec-autopilot/scripts/stages.py:109（classify が読み飛ばすのは COMMENT だけ）
  - path: plugins/spec-autopilot/scripts/autopilot.py:654-663

## 作り方
この spec の ADR のとおり、checked_tasks と task_rows は、tasks.md の本文から stages.COMMENT_BLOCK に当たる範囲を取り除いてから、行ごとに TASK を当てる。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | checked_tasks がコメントを外してから読む | 全部 |
| R2 | task_rows がコメントを外してから読む | 全部 |
| R3 | コメントの外の行の読み方は変えない | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | Issue 182 の再現の tasks.md で dispatch・commit・handoff を回す | base で handoff が通り、tip で「T1 が tasks.md で [x] になっていない」で止まる |
| R2 | 手元で実物 | コメントの中にだけ T9 のある tasks.md で dispatch と朝の報告を回す | tip で T9 と R9 が出ない |
| R3 | 手元で実物 | 回帰テストを回す | base と tip で期待を変えずに通る |

- 目的の確かめ: R1

## 制約
- 予算: 45 分
- 大きさ: M
- playbook: bug-fix
- 依る spec: 2026-11-30-approval-record-gaps
- 想定する脅威: 事故（実装役がコメントの中の例の行に印を付けること）

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境:
- QA の書き込み先:
- デプロイの起動:
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
