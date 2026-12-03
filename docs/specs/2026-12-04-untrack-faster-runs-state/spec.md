# main が追う実行の記録 2 件を git の追跡から外す

- ADR: docs/adr/2026-12-04-untrack-faster-runs-state.md

## 目的
人の発言:「残りの spec 4 本も片付けて」「PR を作って」。

main は、実行の記録（state.json・awaits.jsonl・handoff.md）を docs/specs/.gitignore で無視しているが、その後に commit された 2 件を今も追っている。faster-runs の state.json（commit c8fc4a49 で入った。phase は discovery のまま）と、cna-6-lint-approve-parity の awaits.jsonl である。新しい worktree を作るたびに faster-runs の state.json が写り、SessionStart が「壁打ち中」の spec として一覧に出す。2 件を追跡から外し、新しい worktree に古い記録が写らないようにする。人が片付けを頼んだ古い spec 4 本のうち 3 本は、手元の写しを退避して済んだ。残る faster-runs は main が追っているので、この spec で外す。

## 要件
- R1: 外した後の先端を見るとき、git は docs/specs の実行の記録を 1 件も追わない。
- R2: 外した後の作業ツリーを見るとき、2 件のファイルは手元に残り、変更として扱われない。
- R3: 外した後の先端から作った新しい worktree で SessionStart の hook を回すとき、hook は faster-runs を続きのある spec として出さない。

## 非目標
- init・lint・hook の判定を変えること（init は追われている記録の外し方を NOTE に出すだけで、index を変えない今のままにする）
- ほかの worktree に残る faster-runs の state.json の写しを消すこと
- 版数を上げること

## 影響範囲
- 変える: docs/specs/2026-12-01-faster-runs/state.json（全体）
  - メモ: git の追跡から外すだけで、中身は変えない
- 変える: docs/specs/2026-12-01-cna-6-lint-approve-parity/awaits.jsonl（全体）
  - メモ: git の追跡から外すだけで、中身は変えない
- 呼び出し元: plugins/spec-autopilot/hooks/session_start.py:106
  - メモ: main が docs/specs の state.json を読んで続きのある spec を出す
- 同じ入力: docs/specs/*/state.json、docs/specs/*/awaits.jsonl
  - メモ: goal.py:119 も親の state.json を読むが、faster-runs の子は全部 done（前提）
- 手本: plugins/spec-autopilot/scripts/autopilot.py:934-945（keep_run_records_out。init が出す外し方の NOTE のコマンドをそのまま使う）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_autopilot.py -q -k "untrack"

## 変えない挙動
- init が追われている記録の外し方を NOTE に出し、index を変えない: plugins/spec-autopilot/tests/test_autopilot.py::test_init_notes_how_to_untrack_the_run_records_it_finds_tracked_and_leaves_the_index_alone
- 記録が追われていなければ NOTE を出さない: plugins/spec-autopilot/tests/test_autopilot.py::test_init_does_not_note_untracking_when_no_run_record_is_tracked

## 前提
- 目的に届く: 新しい worktree には写らなくなる。すでにある worktree の写しは、その worktree が main を取り込むときに git が消す（手元で直した写しは、取り込みが止まって残る）
- 運用: マージの後、ほかの worktree が main を取り込むときに、写しが消えるか取り込みが止まる。faster-runs-goal の worktree の写しは done に直してあるので、取り込みが止まったら人か main がその worktree で写しを退避してから取り込む
  - コマンド: `git -C <faster-runs-goal の worktree> status --short docs/specs/2026-12-01-faster-runs/state.json` → ` M`（手元で done に直してある）
- 普通のやり方: 無視する行を足した後に、追われているファイルを `git rm --cached` で index から外す（https://git-scm.com/docs/git-rm）
- 過去: 実行の記録を .gitignore で外したのは PR 238。その後の c8fc4a49 が faster-runs の state.json を、6ee773b3 が cna-6 の awaits.jsonl を commit した（`git log -- <path>`）
- 前提: docs/specs/.gitignore は state.json・awaits.jsonl・handoff.md を無視する
  - path: docs/specs/.gitignore:1-3
- 前提: main は実行の記録を 2 件追っている
  - コマンド: `git ls-tree -r --name-only origin/main docs/specs | grep -E '/(state\.json|awaits\.jsonl|handoff\.md)$'` → faster-runs の state.json と cna-6 の awaits.jsonl の 2 件
- 前提: faster-runs は目的の spec で、子 4 本は親の state.json の `goal` を承認と子の表で読むが、子は 4 本とも done で、親の記録を読む承認はもう起きない
  - path: plugins/spec-autopilot/scripts/goal.py:116-119（parent_facts が親の state.json の goal を読む）
  - コマンド: `python3 -c ... <faster-runs-goal の worktree>/docs/specs/*faster*/state.json の phase` → 親と子 4 本とも done
- 前提: SessionStart の hook は、作業ツリーの docs/specs の state.json を読んで続きのある spec を出す
  - path: plugins/spec-autopilot/hooks/session_start.py:95-110

## 作り方
init の NOTE が出すコマンド（`git ls-files -z -- <記録の glob> | xargs -0 git rm --cached -q --`）を回し、2 件を index から外して commit する。ファイルは手元に残り、.gitignore で無視される。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | init の NOTE のコマンドで 2 件を index から外して commit する | 全部 |
| R2 | `git rm --cached` は作業ツリーのファイルを消さず、.gitignore が無視する | 全部 |
| R3 | 先端に state.json が無いので、新しい worktree に写らず、hook が読まない | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 先端で init の NOTE と同じ glob で `git ls-files` を回す | 0 件 |
| R2 | 手元で実物 | 2 件のファイルの有無を見て、`git status --short --ignored` を回す | 2 件とも残り、無視（`!!`）として出て、変更としては出ない |
| R3 | 手元で実物 | 先端から一時の worktree を作り、その中で SessionStart の hook を回してから worktree を消す | 出力に faster-runs が無い |

- 目的の確かめ: R3

## 制約
- 予算: 20 分
- 大きさ: M
- playbook: bug-fix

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
