# lineup.py next が着手の前に origin を fetch する

- ADR: docs/adr/2026-12-01-next-fetch-origin.md

## 目的
人の発言:「#227 を /autopilot で直して」。

まとめて承認した spec（目的の spec の子など）を `lineup.py next` で 1 本ずつ着手すると、前の spec の PR をマージした直後の着手で、手元の `origin/main` がマージ前のままなので、大きさの数えがマージ済みのファイルまで差分に数えて L とし、次の spec を block にする。2026-12-01 の目的の spec では子 4 本がこれで止まり、人が承認し直した。できあがったら、人が手で fetch しなくても、マージ直後の `next` で次の spec が承認のときの大きさのまま着手する。

## 要件
- R1: queued の spec に着手するとき、前の spec の PR が remote（origin）の統合先にマージ済みで、手元の `refs/remotes/origin/*` がマージ前のままでも、`lineup.py next` は着手の lint の前に origin を fetch し、マージ済みのファイルを大きさに数えずに着手する。fetch は 1 回の `next` で repo ごとに 1 回までにする。
- R2: R1 の fetch が失敗した（終了コードが 0 でない、または timeout）とき、`lineup.py next` は fetch の失敗だけでは spec を block にせず、手元の ref のまま着手の lint を続け、fetch に失敗したこと（終了コードか timeout）を標準出力に 1 行出す。
- R3: R1 の fetch は prune しない（git の設定 `fetch.prune`・`remote.origin.prune` が true でも、remote で消えたブランチの `refs/remotes` を残す）。

## 非目標
- `CLI lint`・`CLI approve`・`CLI check`・`light.py approve` が大きさを数える前に fetch すること（人がいる場面か、NOTE だけの場面）
- `put_on` の今の fetch（依る spec の先端が手元に無いときの fetch）を変えること
- block の理由の文に fetch の失敗を足すこと
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/lineup.py:204-240（cmd_next）
  - メモ: queued の spec の `start` を呼ぶ前に、その spec の repo の root で 1 回だけ fetch する
- 呼び出し元: plugins/spec-autopilot/scripts/lineup.py:270
- 別の実装: plugins/spec-autopilot/scripts/autopilot.py:385-405
  - メモ: main_only。手元の `refs/remotes/origin/HEAD` を統合先として読む側で、変えない
- 同じ入力: refs/remotes/origin/HEAD
- 手本: plugins/spec-autopilot/scripts/lineup.py:82-93
  - メモ: put_on の fetch（`--no-prune`、timeout の扱い、stderr を残さない）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_goal_command.py plugins/spec-autopilot/tests/test_carry.py plugins/spec-autopilot/tests/test_consent_adr.py plugins/spec-autopilot/tests/test_origin_wording.py plugins/spec-autopilot/tests/test_prototype_gate.py plugins/spec-autopilot/tests/test_runlog.py plugins/spec-autopilot/tests/test_advisor_approval.py -q -n auto
  - メモ: `lineup.py next` を回すテストを全部並べる。origin の無い repo では R2 の 1 行が標準出力に増える

## 変えない挙動
- 依る spec の先端が手元に無いときの put_on の fetch と、その失敗の block の理由: plugins/spec-autopilot/tests/test_lineup.py::test_put_on_says_the_fetch_failed_without_writing_local_paths
- put_on の fetch が設定の prune でも remote の ref を消さない: plugins/spec-autopilot/tests/test_lineup.py::test_put_on_fetch_keeps_remote_refs_even_when_prune_is_configured
- 着手の lint が通らない spec を block にして次へ進む: plugins/spec-autopilot/tests/test_lineup.py::test_next_blocks_a_spec_whose_check_at_the_start_fails
- テストの全量: plugins/spec-autopilot/tests/

## 前提
- 目的に届く: `next` の着手で数える大きさは、origin に届く限り統合先の最新で数える。origin に届かない夜は今までどおり古い ref で数え、L なら block になる（R2 の 1 行で見分ける）
- 運用: 自走中のセッションの main が、/autopilot の手順どおり `lineup.py next` を打つ。人の手の fetch は要らなくなる
  - path: plugins/spec-autopilot/commands/autopilot.md:64（(4) `lineup.py next` で 1 本ずつ回す）
  - 人の発言: 「#227 を /autopilot で直して」
- 普通のやり方: remote-tracking ref（`refs/remotes/origin/*`）は fetch でしか更新されないので、統合先と比べる前に fetch する
  - メモ: 出典は git-fetch の文書（https://git-scm.com/docs/git-fetch）
- 過去: #202 は put_on の fetch が設定の prune で remote の ref を消しうる不具合で、`--no-prune` を付けて直した（merged_child.py が消えたブランチの `refs/remotes` を読む）
  - メモ: `gh issue list --state all --search "fetch in:title,body"` で、fetch の Issue は #202（CLOSED）だけ。`gh pr list --state all --search "227"` と docs/specs の spec.md の git grep で、同じ Issue を直す PR・spec は 0 件（git grep の rc=1）
- 前提: `lineup.py` の着手（start）は `ap.lint(d, at_approve=True, base=True)` で大きさを数え、`lineup.py` が fetch するのは put_on の中で依る spec の先端が手元に無いときだけ
  - path: plugins/spec-autopilot/scripts/lineup.py:82-93（put_on の fetch）、plugins/spec-autopilot/scripts/lineup.py:147（着手の lint）
- 前提: 大きさの数えは、手元の `refs/remotes/origin/HEAD` を統合先に引き、統合先だけが変えたファイル（main_only）を差分から外す
  - path: plugins/spec-autopilot/scripts/autopilot.py:385-405
- 前提: 手元の origin の ref がマージ前なら、main_only は前の spec のファイルを外さず、`git fetch --quiet --no-prune origin` の後は外す
  - コマンド: `python3 -c "...ap.main_only('.', B, None)"` → 一時の repo（前の子のブランチを remote の main にマージし、手元は fetch せずに次の子のブランチを切った）で、fetch の前は `set()`、fetch の後は `{'a.py'}`
- 前提: 2026-12-01 の目的の spec の子 5 本のうち 4 本が、`lineup.py next` の着手の lint で大きさ L として block になった
  - コマンド: `python3 -c "..."` → docs/specs/2026-12-01-batch-*/state.json の history で、batch-approval-texts・batch-origin-wording・batch-anomaly-counts・batch-after-done-docs の 4 本に `evidence: lineup.py next` の「着手の時点で lint が通らない: 大きさ L …」が 1 件ずつ。4 本とも `after` が無く、put_on は呼ばれない

## 作り方
この spec の ADR のとおり、`cmd_next` が queued の spec の `start` を呼ぶ直前に、その spec の repo の root で `git fetch --quiet --no-prune origin` を 1 回打つ（同じ root は 1 回の `next` で 1 回まで）。失敗（終了コードが 0 でない・timeout）は 1 行を出して続ける。fetch の書き方は put_on に合わせる（`--no-prune`、`subprocess.TimeoutExpired` を拾う、git の stderr を出さない）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | `cmd_next` が `start` を呼ぶ前に、その spec の repo の root で origin を 1 回 fetch する | 全部 |
| R2 | fetch の終了コードが 0 でないか timeout なら、1 行を出して `start` に進む | 全部 |
| R3 | fetch に `--no-prune` を付ける | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の repo と bare の origin で、前の spec のファイルを origin の main にだけマージし、手元の origin の ref をマージ前にしたまま `lineup.py next` を打つテスト | base で次の spec が大きさ L で blocked になり、tip で building になる |
| R2 | 手元で実物 | origin の URL を存在しないパスにした repo と、fetch が timeout する repo で `lineup.py next` を打つテスト | base では fetch の行が出ず、tip では spec が building になり、標準出力に fetch の失敗の 1 行が出る |
| R3 | 手元で実物 | `fetch.prune`・`remote.origin.prune` を true にし、remote でブランチを消した repo で `lineup.py next` を打つテスト | tip で消えたブランチの `refs/remotes/origin/<名前>` が残る |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: bug-fix
- 想定する脅威: 事故（fetch の失敗・遅れで、夜の自走が要らない block をするか、止まらずに長く待つ）。remote の中身の偽造は防がない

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
