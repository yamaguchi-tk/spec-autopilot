# 見回り役の watch-report.md を実行の記録に数え、git で追わない

- ADR: docs/adr/2026-12-09-watch-report-300.md

## 目的
人の発言（順に）:「Issueを順次対応して」「直す中身が決まっているものはHITL不要で順次マージして良い」、#300 を数えるかの問いに「数えてマージまで」。直す Issue は #300（本文の写し: docs/specs/2026-12-09-watch-report-300/evidence/issue-300.md）。

観測した事実: 見回り役（scripts/watch.py）が spec のディレクトリに書く `watch-report.md` を、main の git が 2 件追っている。`docs/specs/.gitignore` と `autopilot.py init` が実行の記録として外すのは state.json・awaits.jsonl・handoff.md の 3 種類だけで、`watch-report.md` は入っていない。

できあがったら、`watch-report.md` は state.json と同じく実行の記録として git に拾われず、init の NOTE も追われている分を数えて外し方を示す。

## 要件
- R1: `autopilot.py init` は、docs/specs を追う repo の `docs/specs/.gitignore` に `*/watch-report.md` を、ほかの 3 行と同じく 1 回だけ書き、`git add -A` は spec のディレクトリの `watch-report.md` を拾わない。
- R2: `autopilot.py init` は、git がまだ追っている `watch-report.md` を実行の記録の件数に数え、NOTE の外し方のコマンドの pathspec に含める（index は変えない）。
- R3: この repo の `docs/specs/.gitignore` に `*/watch-report.md` があり、`git ls-files 'docs/specs/*/watch-report.md'` は 0 件を返す（手元のファイルは消さずに index から外す）。

## 非目標
- watch.py が `watch-report.md` を書く場所・中身を変えること
- SessionStart の hook（hooks/session_start.py）の読み方を変えること
- commit_note（autopilot.py の done の後の知らせ）の文を変えること（done の後に commit しないものの一部を挙げる文で、watch-report.md は見回り役が書くもので done の後に commit するかの判断に入らない）
- 版数を上げること（ほかの直しと合わせて、最後に版数だけの PR で上げる）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:937-948（keep_run_records_out）
  - メモ: ignore の組に `*/watch-report.md` を足し、NOTE の文の「state.json・awaits.jsonl・handoff.md」に watch-report.md を足す。autopilot.py は 1508 行で、行数を増やさない
- 変える: plugins/spec-autopilot/tests/test_autopilot.py:3677-3732（RUN_RECORD_LINES、test_init_ignores_run_records_in_a_new_repo）
  - メモ: RUN_RECORD_LINES に `*/watch-report.md` を足す。3685 行の docstring の「3 行」は行の数を書かない形にし、3702 行の check-ignore の名前の組に watch-report.md を足す。watch-report.md を拾わないこと・NOTE が数えることを確かめるテストを足す（NOTE の件数は 3725-3732 行のテストと同じ形で見る）
- 変える: docs/specs/.gitignore（全体）
  - メモ: `*/watch-report.md` の行を足す
- 変える: docs/specs/2026-12-01-batch-approval-texts/watch-report.md（全体）
  - メモ: `git rm --cached` で index から外す（手元のファイルは残す）
- 変える: docs/specs/2026-12-01-batch-wait-readers/watch-report.md（全体）
  - メモ: 同じく `git rm --cached` で index から外す
- 変える: plugins/spec-autopilot/references/stages/prepare-a.md:5（init）
  - メモ: 「`*/state.json` と `*/awaits.jsonl` の 2 行を足し」は handoff.md の分から古い。名前と行の数を書かず「実行の記録の `*/<名前>` の行を足し」と書く（tests/context-budget.json の上限 10108 字に対し今 10103 字なので、字数を増やさない）
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:916
  - メモ: init が keep_run_records_out を呼ぶ
- 別の実装: なし
- 同じ入力: REPORT
  - メモ: watch.py:42 の REPORT（"watch-report.md"）と同じ名前を hooks/session_start.py:99 が読む。state.json のある worktree でだけ読むので、git で追わなくても読み方は変わらない
- 手本: plugins/spec-autopilot/tests/test_autopilot.py:3684-3720
  - メモ: init の後に git add -A の staged を見るテストと、NOTE の件数を見るテストの形を借りる
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_watch.py plugins/spec-autopilot/tests/test_context_budget.py -q -n auto

## 変えない挙動
- docs/specs を追わない repo の init は `*` だけを書く: plugins/spec-autopilot/tests/test_autopilot.py::test_init_writes_only_a_star_in_a_repo_that_does_not_track_specs
- init は index を変えない: plugins/spec-autopilot/tests/test_autopilot.py::test_init_notes_how_to_untrack_the_run_records_it_finds_tracked_and_leaves_the_index_alone

## 前提
- 目的に届く: .gitignore の行は、まだ追われていないファイルにだけ効くので、追われている 2 件は index から外して初めて拾われなくなる
- 運用: なし（init が .gitignore を書き、この repo の 2 件はこの PR で外す。人や main が続けて行う作業は無い）
- 普通のやり方: 実行ごとに書き換わる記録を .gitignore で外すのは git の慣行で、この repo も state.json・awaits.jsonl・handoff.md で同じにしている
- 前提: watch.py は spec のディレクトリに `watch-report.md` を書き、記録の本体は `watch/<id>.json`（repo の外）に置く
  - path: plugins/spec-autopilot/scripts/watch.py:17
  - path: plugins/spec-autopilot/scripts/watch.py:42
- 前提: main の git が追う watch-report.md は 2 件
  - コマンド: `git ls-files 'docs/specs/*/watch-report.md'` → docs/specs/2026-12-01-batch-approval-texts/watch-report.md と docs/specs/2026-12-01-batch-wait-readers/watch-report.md
- 前提: SessionStart の hook は state.json のある spec のディレクトリでだけ watch-report.md を読む
  - path: plugins/spec-autopilot/hooks/session_start.py:99
  - path: plugins/spec-autopilot/references/stages/b-agree.md:20（報告は watch-report.md に出し、次の SessionStart が示すと書く。手元のファイルを読むので、git で追わなくても文は変わらない）
- 過去: faster-runs の state.json を git の追跡から外した spec（docs/specs/2026-12-04-untrack-faster-runs-state/spec.md:15-18）は、init・lint・hook の判定を変えることを非目標にし、watch-report.md は直していない。Issue #300 は、その評価の low として挙がった

## 作り方
keep_run_records_out の ignore の組に `*/watch-report.md` を足す。.gitignore の行と NOTE の pathspec は同じ組から作るので、R1 と R2 は 1 か所の直しで揃う。この repo の docs/specs/.gitignore に同じ行を足し、追われている 2 件を `git rm --cached` で外す（docs/adr/2026-12-09-watch-report-300.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | ignore の組に `*/watch-report.md` を足す | 全部 |
| R2 | NOTE の pathspec は同じ組から作るので数えに入る。NOTE の文に watch-report.md を足す | 全部 |
| R3 | docs/specs/.gitignore に行を足し、2 件を git rm --cached で外す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | docs/specs を追う一時の git repo で `autopilot.py init` を回し、spec のディレクトリに watch-report.md を置いて `git add -A` する | base では watch-report.md が staged に入り、tip では入らない。.gitignore に `*/watch-report.md` が 1 行だけある |
| R2 | 手元で実物 | docs/specs/*/watch-report.md を 1 件だけ commit した一時の repo で init を回す（tests/test_autopilot.py:3725-3732 と同じ形） | base は NOTE を出さず、tip の NOTE は「を git がまだ 1 件追っている」を含む。NOTE の外し方のコマンドを回すと index から外れ、手元のファイルは残る。init の前後で git ls-files が同じ |
| R3 | 手元で実物 | この repo の tip で `git ls-files 'docs/specs/*/watch-report.md'` と `git check-ignore docs/specs/2026-12-01-batch-approval-texts/watch-report.md` を回す | ls-files は 0 件、check-ignore は exit 0 |

- 目的の確かめ: R1

## 制約
- 予算: 45 分
- 大きさ: M
- playbook: bug-fix
- 想定する脅威: 事故だけ（init が書く .gitignore の行を足すだけで、判定は変えない）

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境:
- QA の書き込み先:
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:
- ロールバック:
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
