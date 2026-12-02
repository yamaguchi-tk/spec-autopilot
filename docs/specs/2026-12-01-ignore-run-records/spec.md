# 実行の記録（state.json・awaits.jsonl）を git で持たない

- ADR: docs/adr/2026-12-01-ignore-run-records.md

## 目的
人の発言:「done記録のリポジトリ管理は必要？ 不要ならignoreでいい ADRとSpecは管理したい」「spec を作って」。

state.json と awaits.jsonl は自走の実行の記録で、部品は作業ツリーのファイルを読む。done の記録はマージの後にブランチへ commit するので main には載らず、main の作業ツリーには `building` のまま止まった state.json が残る（それを読むために goal は子のブランチを `git show` で読む merged_child.py を持ち、done の記録だけを入れる PR も出ていた）。できあがったら、実行の記録は作業ツリーにだけ残り、git には spec.md・tasks.md・qa.md・evidence・ADR だけが載る。

## 要件
- R1: docs/specs を commit から外していない repo（docs/specs の下を git が追っている既存の repo と、新しく作る repo）で `CLI init` を回したとき、init は `docs/specs/.gitignore` に `*/state.json` と `*/awaits.jsonl` の行を足す（ファイルが無ければ作り、もうある行は重ねず、ほかの行は消さない）。docs/specs の下を追っていない repo（init が中身 `*` の .gitignore を書く repo）では、今のまま `*` だけを書く。
- R2: R1 の repo で、`docs/specs/*/state.json` か `docs/specs/*/awaits.jsonl` を git がまだ追っているとき、init はその件数と、外すコマンド（`git rm --cached` でファイルは消さない）を NOTE に 1 行出す。init は index を変えない。
- R3: R1 の repo で `CLI done` を回したとき、done の出力の commit の知らせは、state.json・awaits.jsonl を commit しないことと、qa.md・tasks.md を commit することを言う。docs/specs の下を追っていない repo の知らせは今のまま。
- R4: `CLI goal` は、子の done を作業ツリーの state.json の phase だけで読み、子のブランチの記録は読まない。
- R5: 手順（commands/autopilot.md の C の 4、references/after-pr.md の 7）は、done の後に commit するものを qa.md・tasks.md とし、state.json を commit すると書かない。commands/autopilot.md の 0 の 1（init の .gitignore の説明）は、R1 の 2 行と R2 の NOTE を書く。merged_child.py を `--no-prune` の理由に挙げる手順の文（commands/autopilot.md の 0 の 5、references/after-pr.md の 2）は、merged_child.py を名指しせずに「ほかのブランチの refs/remotes を消さないため」と書く（`--no-prune` は残す）。
- R6: この repo は、`docs/specs/.gitignore`（R1 と同じ 2 行）を commit し、追っている `docs/specs/*/state.json` と `docs/specs/*/awaits.jsonl` を `git rm --cached` で git の管理から外す（作業ツリーのファイルは消さない）。

## 非目標
- qa.md・evidence・inputs・tasks.md・spec.md・ADR を git から外すこと
- watch-report.md など、ほかの実行の記録を外すこと
- 利用する repo で、init が `git rm --cached` を自分で打つこと（R2 は NOTE だけ）
- `put_on`・`fetch_origin`・after-pr.md の fetch から `--no-prune` を外すこと
- lineup.py のコメントの merged_child.py の名指しを直すこと（この PR の後に、別の小さな直しにする。この spec で変えるファイルを 5 つまでにするため）
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:902-932（cmd_init）
  - メモ: R1・R2。置き場の .gitignore を書く keep_out_of_commits（937-946）は今のまま
- 変える: plugins/spec-autopilot/scripts/autopilot.py:949-953（commit_note）
- 変える: plugins/spec-autopilot/scripts/goal.py:126-153（cover）
  - メモ: R4。21 行目の import merged_child も消す
- 変える: plugins/spec-autopilot/scripts/merged_child.py（全体）
  - メモ: R4 で消す
- 変える: plugins/spec-autopilot/commands/autopilot.md（全体）
  - メモ: R5。0 の 1（25 行目）、0 の 5（29 行目）、C の 4（110 行目）
- 変える: plugins/spec-autopilot/references/after-pr.md（全体）
  - メモ: R5。2（17 行目）と 7（26 行目）
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1150
- 同じ入力: awaits.jsonl
  - メモ: state.json はよくある語なので書かない
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_goal_command.py plugins/spec-autopilot/tests/test_goal_done.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_small_fixes_2.py -q -n auto

## 変えない挙動
- docs/specs・docs/adr を追っていない repo の init が、置き場に中身 `*` の .gitignore を書き、done が commit しないと知らせる: plugins/spec-autopilot/tests/test_autopilot.py
- goal が、作業ツリーの子が全部 done のときだけ親を done にし、そうでなければ子の無い要件と done でない子を挙げる: plugins/spec-autopilot/tests/test_goal_done.py
- put_on の fetch が設定の prune でも remote の ref を消さない: plugins/spec-autopilot/tests/test_lineup.py::test_put_on_fetch_keeps_remote_refs_even_when_prune_is_configured
- テストの全量: plugins/spec-autopilot/tests/

## 前提
- 目的に届く: 新しく init した spec と、この repo の今の spec は、実行の記録が git から外れる。利用する repo で前から追っている記録は、R2 の NOTE を見た人が外すまで残り、その間 goal は子の done を作業ツリーでしか読まない
- 運用: main が /autopilot の手順で init・done・goal を回す。goal は子を回した worktree（子の state.json が残る所）で回す。別の worktree や新しく checkout した所では子の記録が無いので、親は done にならない。人は init の NOTE を見たら、示されたコマンドで追っている記録を外す
  - 人の発言: 「不要ならignoreでいい ADRとSpecは管理したい」
- 普通のやり方: 実行のたびに書き換わる状態のファイルは .gitignore で外し、設計の文書だけを追う
  - メモ: 出典は gitignore の文書（https://git-scm.com/docs/gitignore）。ignore はすでに追っているファイルには効かず、`git rm --cached` で外す
- 過去: PR 107 で、子の done が子のブランチにだけ commit され main に載らないので、goal が子のブランチの state を読む merged_child.py を足した。PR 175 は done の記録を残すだけの PR
  - メモ: `gh pr list --state all --search "merged_child OR 子のブランチの done"` で 107・175 を引き、107 の本文を読んだ
- 前提: 部品（Stop hook・SessionStart・CLI check・lineup.py）は作業ツリーの state.json を読み、git の中の state.json を読むのは merged_child.py だけ
  - コマンド: `grep -rn 'git.*show\|"show"\|cat-file\|ls-tree' plugins/spec-autopilot/scripts/*.py plugins/spec-autopilot/hooks/*.py` → state.json を git から読むのは merged_child.py:112 の `git show {ref}:{rel}/state.json` だけ
  - path: plugins/spec-autopilot/scripts/merged_child.py:112
- 前提: goal は作業ツリーで done でない子にだけ merged_child.read を当てる
  - path: plugins/spec-autopilot/scripts/goal.py:145
- 前提: done の出力は、docs/specs を追う repo で「state.json を commit する」と知らせる
  - path: plugins/spec-autopilot/scripts/autopilot.py:949-953
- 前提: main に入るのはマージ前の state.json で、done の記録は main に載らない
  - コマンド: `git show 513b04a:docs/specs/2026-12-01-batch-after-done-docs/state.json` → phase が building（この spec は done）
- 前提: この repo は state.json 100 本・awaits.jsonl 80 本を追っている
  - コマンド: `git ls-files docs/specs | grep -c state.json` → 100（awaits.jsonl は 80）
- 前提: git は ignore したファイルを、ブランチを切り替えても作業ツリーに残す（まだそのファイルを追っている古いブランチへの切り替えでは、その版で上書きする）。追っているファイルを index から消した commit を、そのファイルを変えていないブランチに取り込むと、作業ツリーからも消える
  - コマンド: `git switch other && git merge main` → 一時の repo で、ignore の後に書いた state.json は新しいブランチへの切り替えでは残るが、まだ state.json を追っている古いブランチに切り替えるとその版で上書きされ、そのブランチに main を取り込むと作業ツリーから消えた
  - メモ: ほかの worktree で進んでいる spec は、main を取り込む前に state.json を控える。PR 本文に書く
- 前提: 新しく作る repo の init は置き場を判定せず、`uncommitted` を付けないので、done は docs/specs を追う repo の文を返す
  - path: plugins/spec-autopilot/scripts/autopilot.py:914-923、plugins/spec-autopilot/tests/test_autopilot.py:3579

## 作り方
この spec の ADR のとおり、実行の記録を init が `docs/specs/.gitignore` で外し、goal は作業ツリーだけを読む。

- R1・R2: cmd_init の、置き場を追っているかを見る所で、docs/specs を追っていれば `docs/specs/.gitignore` に 2 行を足し、`git ls-files` で追っている記録を数えて NOTE を出す
- R3: commit_note の、docs/specs を追う repo の文を変える
- R4: goal.cover から merged_child の呼び出しと import を消し、merged_child.py と tests/test_goal_merged.py を消す。tests の docstring（test_lineup.py・test_small_fixes_2.py）の merged_child の名指しも直す
- R5: 手順の文を変える
- R6: `docs/specs/.gitignore` を commit し、`git rm --cached` で外す

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | cmd_init が docs/specs を追う repo で `docs/specs/.gitignore` に 2 行を足す | 全部 |
| R2 | cmd_init が追っている記録を数え、件数と `git rm --cached` のコマンドを NOTE に出す | 全部 |
| R3 | commit_note の文を変える | 全部 |
| R4 | goal.cover から merged_child を外し、merged_child.py とそのテストを消す | 全部 |
| R5 | autopilot.md・after-pr.md の文を変える | 全部 |
| R6 | `docs/specs/.gitignore` を commit し、記録を `git rm --cached` で外す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | docs/specs を追う一時の repo と、追わない一時の repo で init を回すテスト（.gitignore がある・2 行が重ならない場合も） | 追う repo では 2 行が 1 回ずつあり、ほかの行が残る。追わない repo は `*` だけ |
| R2 | 手元で実物 | state.json を追っている一時の repo で init を回すテスト | NOTE に件数と `git rm --cached` のコマンドが出て、`git ls-files` の件数は変わらない |
| R3 | 手元で実物 | docs/specs を追う repo と追わない repo で done の出力を見るテスト | 追う repo では state.json を commit すると言わず、qa.md・tasks.md を commit すると言う。追わない repo は今のまま |
| R4 | 手元で実物 | 子のブランチにだけ done の state.json がある一時の repo で goal を回すテストと、merged_child の grep | 作業ツリーの phase で読み、子のブランチの記録で done にしない。`git grep merged_child -- plugins/spec-autopilot` が lineup.py のコメントのほかで 0 件 |
| R5 | 手元で実物 | 差分を読み、commands・references で `git grep -n "state.json を commit"` と `git grep merged_child` を回す | 手順に state.json を commit する文と merged_child の名指しが無く、`--no-prune` は残る |
| R6 | 手元で実物 | `git ls-files docs/specs` と作業ツリーを数え、一時の repo で ignore の後のブランチの切り替えを試す | 追っている state.json・awaits.jsonl が 0 本、作業ツリーには残る。`git check-ignore` が両方を外す |

- 目的の確かめ: R6

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: feature
- 想定する脅威: 事故（実行の記録が消えて、自走中の spec を見失う。goal が子の done を読めずに親を done にしない）。作業ツリーの state.json の偽造は防がない（今の作業ツリーの読みと同じ）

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
