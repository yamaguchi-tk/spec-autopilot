# submodule の中の作業ツリーの汚れで、spec の載せ替えと回帰テストの記録を止めない

- ADR: docs/adr/2026-12-04-submodule-dirt-gate.md

## 目的
PR #258 で、検査の git diff・status に `--ignore-submodules=none`（`carry.GATE_DIFF`）を付け、`.gitmodules` で隠した submodule の変更も数えるようにした。その副作用で、submodule の中にビルドの出力のような未追跡のファイルや、commit していない変更があるだけで、次の 2 つが起きる（Issue #280・#281）。

- 依る spec の上に載せ替えるとき（`lineup.py next`）、docs/specs の変更の commit を見送り、rebase が「unstaged changes」で落ちて spec が block になる。git の rebase 自身は submodule の中の汚れでは落ちない
- 回帰テストの前後の snapshot に ` M sub` が入り、テストが submodule の中に未追跡のファイルを作っただけで、回帰テストの記録が黙って落ちる

できあがると、submodule を持つ repo で、submodule の中の作業ツリーの汚れでは載せ替えが止まらず、回帰テストの記録も落ちない。submodule の指す commit の変更（gitlink の差）は今のまま数える。

## 要件
- R1: docs/specs の下に commit していない変更があり、ほかには submodule の中の作業ツリーの汚れ（未追跡のファイル・追跡済みのファイルの変更）だけがあるとき、`lineup.py` の commit_spec_changes は docs/specs の変更を 1 つの commit にし、続く rebase が通る。
- R2: submodule の指す commit が HEAD と違う（index か作業ツリーで gitlink が変わった）とき、commit_spec_changes は今のまま commit を見送る。
- R3: 回帰テストを回す間に、submodule の中に未追跡のファイルだけができたとき、`regression.py` の snapshot は変わらず、attach は回帰テストの記録を足す。
- R4: submodule の指す commit か、submodule の中の追跡済みのファイルが変わったとき、snapshot は今のまま変わる。

## 非目標
- `review_rules.dirty_code`（check の「commit していないコード」）の扱い。submodule の中の未追跡のファイルを数え、除き方を案内する今の作り（PR #258 の決定）のまま
- 大きさの数え方（`autopilot.diff_size`）と軽量フローの保護 path（`light_rules.changed`）の作業ツリーの差。どちらも多く数える側（止める側）に働くので、観測した失敗が出るまで変えない
- block の文に submodule の案内を足すこと（R1 で block にならなくなるので要らない）
- commit どうしの diff（評価の後の変更・carry・deploy・overnight の検査）。作業ツリーを見ないので当たらない

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/lineup.py:75-85（commit_spec_changes）
- 変える: plugins/spec-autopilot/scripts/regression.py:75-79（snapshot）
- 呼び出し元: plugins/spec-autopilot/scripts/lineup.py:102
- 呼び出し元: plugins/spec-autopilot/scripts/regression.py:88-90
- 別の実装: plugins/spec-autopilot/scripts/review_rules.py:135-137
- 手本: plugins/spec-autopilot/tests/test_rename_gates.py:151（submodule を使うテストの組み方）
- 同じ入力: GATE_DIFF
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_rename_gates.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_overnight.py -q -n auto

## 変えない挙動
- index で submodule の指す commit を変えたときは、spec の commit を見送る: plugins/spec-autopilot/tests/test_rename_gates.py::test_the_spec_commit_before_a_rebase_skips_a_staged_ignored_submodule_change
- index で submodule の指す commit を変えたときは、snapshot が変わる: plugins/spec-autopilot/tests/test_rename_gates.py::test_the_regression_snapshot_sees_a_staged_ignored_submodule_change
- submodule の中の新しいファイルは、check の「commit していないコード」に数える: plugins/spec-autopilot/tests/test_rename_gates.py::test_a_new_file_inside_a_submodule_is_uncommitted_code
- 依る spec の上への載せ替えの既存の振る舞い: plugins/spec-autopilot/tests/test_lineup.py

## 前提
- 目的に届く: 載せ替えの rebase と回帰テストの snapshot の 2 か所で、submodule の中の作業ツリーの汚れを数えなくなる。check の「commit していないコード」は今のまま止めるので、submodule の中の汚れは PR の前に人か agent が片付ける（除き方は今の文が案内する）
- 運用: /autopilot の main が `lineup.py next` と `overnight.py handoff` を回す。人の手順は変わらない
  - path: plugins/spec-autopilot/scripts/lineup.py:162（next が put_on を呼ぶ）
  - path: plugins/spec-autopilot/scripts/overnight.py:516（handoff が attach を呼ぶ）
- 普通のやり方: git の diff・status は `--ignore-submodules=dirty` で submodule の指す commit の変更だけを、`=untracked` で中の未追跡のファイルを除いた変更を出す。コマンドラインの値は `.gitmodules` の ignore より優先する（出典 https://git-scm.com/docs/git-diff#Documentation/git-diff.txt---ignore-submodulesltwhengt ）
  - メモ: 一時 repo で、`.gitmodules` が `ignore = all` でも `--ignore-submodules=dirty` が gitlink の変更を出し、中の汚れを出さないことを確かめた
- 過去: PR #258 の独立レビューで見つけた（#280 は low、#281 は advisory）。gh pr list と git grep で、#280・#281 を直す PR・spec がほかに無いことを確かめた（当たったのは元の PR #258 と、関係の無い PR #211 だけ）
- 前提: submodule の中に未追跡のファイルがあるだけで、GATE_DIFF を付けた `git diff --name-only HEAD` は submodule の path を出し、`git status --porcelain --untracked-files=no` は ` M sub` を出す
  - コマンド: `一時 repo で sub/untracked を作り git diff --no-renames --ignore-submodules=none --name-only HEAD と git status --porcelain --untracked-files=no --ignore-submodules=none` → どちらも sub を出した（origin/main b9ee3adf の GATE_DIFF と同じフラグ）
- 前提: docs/specs に commit していない変更と submodule の中の汚れがあると、今の commit_spec_changes は commit を見送り、続く rebase は落ちる
  - path: plugins/spec-autopilot/scripts/lineup.py:79-80（外の変更があれば何もしない）
  - コマンド: `一時 repo で docs/specs/a/spec.md を変え sub に汚れを置いて git rebase base` → 「cannot rebase: You have unstaged changes.」で rc=1
- 前提: git の rebase は submodule の中の作業ツリーの汚れ（未追跡・追跡済みの変更）だけでは落ちない
  - コマンド: `一時 repo で docs/specs を commit し、sub の中に未追跡と変更を置いて git rebase base` → rc=0
- 前提: snapshot は回す前後で比べ、違えば attach は記録を足さない
  - path: plugins/spec-autopilot/scripts/regression.py:88-91

## 作り方
commit_spec_changes の `git diff` に、GATE_DIFF の後ろから `--ignore-submodules=dirty` を重ねる（後に書いた値が効く。移動の扱いの `--no-renames` は残す）。submodule の指す commit の変更は今のまま出て commit を見送り、中の汚れだけを数えない。rebase が中の汚れで落ちないので、見送る理由が無い。

snapshot の `git status` に、同じく `--ignore-submodules=untracked` を重ねる。snapshot は「commit していない tracked の変更」を比べるもので、本体の repo の未追跡のファイルも `--untracked-files=no` で数えていない。submodule の中の未追跡のファイルもそれにそろえる。submodule の指す commit と中の追跡済みのファイルの変更は今のまま数える。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | commit_spec_changes の diff に `--ignore-submodules=dirty` を重ね、中の汚れを数えない | 全部 |
| R2 | `=dirty` でも gitlink の変更は出るので、今のまま見送る | 全部 |
| R3 | snapshot の status に `--ignore-submodules=untracked` を重ねる | 全部 |
| R4 | `=untracked` でも gitlink と中の追跡済みの変更は出る | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時 repo に submodule と依る先のブランチを作り、docs/specs を変え、submodule の中に未追跡のファイルと追跡済みのファイルの変更を置いて `lineup.put_on` を回す | base で誤りの文が返り、tip で None が返って HEAD が base の上に載る |
| R2 | 手元で実物 | 同じ repo で submodule の中で commit して指す commit を動かし（add しない）、docs/specs を変えて commit_spec_changes を回す | HEAD が変わらない（commit しない） |
| R3 | 手元で実物 | 一時 repo で snapshot を取り、submodule の中に未追跡のファイルを作ってもう一度取る。attach で submodule の中に未追跡のファイルを作るコマンドを回す | base で snapshot が変わり、tip で変わらない。attach が handoffs の行に regression を足す |
| R4 | 手元で実物 | submodule の中の追跡済みのファイルを変えて snapshot を取り直す | snapshot が変わる |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: bug-fix

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時の git repo
- QA の書き込み先: なし
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
