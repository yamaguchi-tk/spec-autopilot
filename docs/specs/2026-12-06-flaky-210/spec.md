# ps を読むテストを、ps が遅いマシンでも落ちないようにする

- ADR: docs/adr/2026-12-06-flaky-210.md

## 目的
人の発言（順に）:「3は判定の不具合と不安定なテストを実施」「順次実施して」「特段予定通りだったら自律で進めて」。直す Issue は #210。

観測した事実: `tests/test_stop_bounds.py::test_host_skips_the_wrapper_shell` が、マシンの負荷が高いと落ちる（Issue #210。load average 約 280 で、単独で 3 回に 1 回）。調べると、テストの中の偽の stop.py が `stop._processes()` を既定の 5 秒の上限で呼び、ps が 5 秒を超えると None が返り、それをそのまま `stop._host()` に渡して TypeError で落ちていた。本物の hook は None を受ける分岐を持っているので、本物では起きない。

同じ形（`_processes()` を既定の 5 秒で呼び、None を確かめずに使う）のテストが `tests/test_autopilot.py::test_stop_reads_this_process_from_ps` にもある。

できあがったら、ps が 5 秒を超えるほど遅いマシンでも、この 2 つのテストは通る。

## 要件
- R1: ps が 6 秒かかる環境で `tests/test_stop_bounds.py::test_host_skips_the_wrapper_shell` と `tests/test_autopilot.py::test_stop_reads_this_process_from_ps` を回したとき、2 つのテストは通る。
- R2: このテストが落ちたとき、テストの失敗の文に偽の stop.py の標準エラーが出る。

## 非目標
- hooks/stop.py・hooks/stop.sh の判定を変えること（本物は None を受ける分岐を持つ）
- ps が 25 秒を超える環境で通すこと
- ほかの時間に依るテストを直すこと（Issue #28 の spec で扱う）
- 版数を上げること（ほかの直しと合わせて、最後に版数だけの PR で上げる）

## 影響範囲
- 変える: plugins/spec-autopilot/tests/test_stop_bounds.py:195-200（test_host_skips_the_wrapper_shell）
  - メモ: 偽の stop.py の `stop._processes()` を `stop._processes(timeout=25)` にし（run_hook の timeout は 30 秒、152 行）、assert に r.stderr を添える
- 変える: plugins/spec-autopilot/tests/test_autopilot.py:2133-2135（test_stop_reads_this_process_from_ps）
  - メモ: `load_stop()._processes()` を `load_stop()._processes(timeout=25)` にする
- 呼び出し元: なし
- 同じ入力: なし
- 手本: plugins/spec-autopilot/hooks/stop.py:136
  - メモ: 本物は `_host(procs) if procs else None` で None を受ける
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_stop_bounds.py plugins/spec-autopilot/tests/test_autopilot.py -q -n auto

## 変えない挙動
- wrapper の shell を挟んでも、起動した側を host にする: plugins/spec-autopilot/tests/test_stop_bounds.py::test_host_skips_the_wrapper_shell
- wrapper は本物の stop.py を回す: plugins/spec-autopilot/tests/test_stop_bounds.py::test_wrapper_runs_the_real_stop_py

## 前提
- 目的に届く: 落ちる原因は ps の 5 秒の上限だけで、偽の ps で 6 秒かけると元の版は 2 回とも落ち、上限を 25 秒にした写しは 2 回とも通った。ps が 25 秒を超えるほどの負荷では、まだ落ちる
- 運用: なし（テストを直すだけ）
- 普通のやり方: なし（テストの中の時限を、外側の時限の内に収めるだけで、外の慣行は当たらない）
- 前提: 偽の stop.py は `stop._processes()` を既定の 5 秒で呼び、ps が遅いと None を `_host()` に渡して TypeError で落ちる
  - コマンド: `PATH=<6 秒 sleep してから本物の ps を呼ぶ偽の ps の置き場>:$PATH python3 -m pytest plugins/spec-autopilot/tests/test_stop_bounds.py -k test_host_skips_the_wrapper_shell` → 2 回とも落ちた。stderr に `stop.py", line 335, in _host` の `TypeError: argument of type 'NoneType' is not a container or iterable`
- 前提: 本物の hook は ps が読めないとき None を受けて host を None にする
  - path: plugins/spec-autopilot/hooks/stop.py:136
  - path: plugins/spec-autopilot/hooks/stop.py:394
- 前提: 本物の `_processes` の呼び出しは、どれも上限を渡している（既定の 5 秒を使うのはテストの 2 か所だけ）
  - path: plugins/spec-autopilot/hooks/stop.py:135
  - path: plugins/spec-autopilot/hooks/stop.py:393
  - path: plugins/spec-autopilot/scripts/watch.py:83
- 前提: 偽の hook を回す run_hook の時限は 30 秒
  - path: plugins/spec-autopilot/tests/test_stop_bounds.py:152
- 過去: Issue #210 を直す PR・spec は無かった（gh pr list --search 210、docs/specs の git grep で確かめた）

## 作り方
テストの偽の stop.py で、`stop._processes()` に `timeout=25` を渡す（外側の run_hook の 30 秒の内に収める）。assert の文に `r.stderr` を添える。test_stop_reads_this_process_from_ps も `timeout=25` で呼ぶ。stop.py は変えない（docs/adr/2026-12-06-flaky-210.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 2 つのテストの ps の上限を 25 秒にする | 全部 |
| R2 | assert の文に r.stderr を添える | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | PATH の先頭に、6 秒 sleep してから本物の ps を呼ぶ偽の ps を置いて、2 つのテストを 3 回ずつ回す | base では 2 つとも落ち、tip では 3 回とも通る |
| R2 | 手元で実物 | 偽の ps を 40 秒にして（25 秒の上限を超えさせて）このテストを回す | 失敗の文に偽の stop.py の標準エラー（Traceback か ps の上限の文）が出る |

- 目的の確かめ: マージ後（CI と、負荷の高い手元の全量のテストで、このテストが落ちないことを次の数本の PR で見る）

## 制約
- 予算: 30 分
- 大きさ: M
- playbook: bug-fix
- 想定する脅威: テストだけを変え、判定のコードは変えない

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時の偽の ps と、この worktree の plugin
- QA の書き込み先: 手元の一時のファイルと、spec のディレクトリの evidence だけ
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
