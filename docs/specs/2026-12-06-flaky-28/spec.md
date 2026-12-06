# 負荷の高いマシンで落ちる、時間に依るテストを直す

- ADR: docs/adr/2026-12-06-flaky-28.md

## 目的
人の発言（順に）:「3は判定の不具合と不安定なテストを実施」「順次実施して」「特段予定通りだったら自律で進めて」。直す Issue は #28。

観測した事実: Issue #28 が挙げた時間に依るテストは、今の main でも残っている。負荷をかけて（load 約 230〜300、`-n 16`）回すと、2 回で 5 件と 2 件が落ちた。原因は 3 種類だった。
- 実時間の差を小さな幅で比べる（test_overnight の予算のテスト）
- hook の判定が、記録した時刻とプロセスの起動の時刻の差を前後 3 秒で比べ、負荷でその差が 3 秒を超える（await の待ち・timer の sleep のテスト）
- 壁時計の時限を、check だけでなく準備の `autopilot.py init` にもかけている（test_qa_evidence の時限のテスト）

できあがったら、同じ負荷で全量を回しても、これらのテストは落ちない。

## 要件
- R1: await のプロセスの起動から `started_at` の記録までに 3 秒より長くかかったとき、await のプロセスが生きていれば、Stop hook は待ち中として放す。記録より 3 秒より後に起動したプロセス（pid の再利用）は、今のとおり数えない。
- R2: timer の sleep が生きているとき、Stop hook の判定に時間がかかっても、Stop hook は timer を生きているとして数える。
- R3: 負荷の高いマシン（`yes` 160 本と python3 を起動し続けるループ 48 本、`-n 16`）で、test_overnight.py の `test_the_wait_is_not_counted_in_the_budget`・`test_stop_hook_releases_while_the_await_process_lives`・`test_stop_hook_releases_the_await_when_ps_cuts_the_command`、test_autopilot.py の `test_stop_hook_releases_when_input_arrived_after_a_live_timer`・`test_stop_hook_releases_when_another_tool_follows_the_timer`、test_qa_evidence.py の `test_check_ends_quickly_on_a_long_run_of_spaces`・`test_check_ends_quickly_on_the_worst_lines_within_the_limits` と `quick` を使うほかのテストを回したとき、どれも通る。
- R4: R3 のテストは、直す前に守っていた退行（待ちを予算に数える・timer が無いのに放す・check が遅い）を、直した後も落ちる側で見つける。

## 非目標
- `test_stop_bounds.py::test_host_skips_the_wrapper_shell` を直すこと（Issue #210 の spec で扱う）
- WINDOW_SEC の値を変えること
- 版数を上げること（ほかの直しと合わせて、最後に版数だけの PR で上げる）

## 影響範囲
- 変える: plugins/spec-autopilot/hooks/stop.py:126-144（awaiting）
  - メモ: 142 行の `abs(now - elapsed - rec["started_at"]) <= WINDOW_SEC` を、起動が記録の WINDOW_SEC 後より前かだけを見る形にする
- 変える: plugins/spec-autopilot/hooks/stop.py:377-399（wait_state）
  - メモ: `_sleeping` に渡す今の時刻を、ps を読んだ後に取る
- 呼び出し元: plugins/spec-autopilot/hooks/stop.py:119
- 呼び出し元: plugins/spec-autopilot/hooks/stop.py:442
- 別の実装: plugins/spec-autopilot/scripts/watch.py:144
  - メモ: 見回り役の awaiting は、await.json の pid が生きていて期限の前かだけを見て、started_at と起動の時刻を比べないので変えない
- 別の実装: plugins/spec-autopilot/scripts/watch.py:104-117
  - メモ: alive はセッションの記録の pid と開始時刻を前後 5 秒で比べる。比べる相手は hook が記録したセッションの開始時刻で、await の started_at のような起動の後の遅れを含まないので変えない
- 同じ入力: WINDOW_SEC
- 手本: plugins/spec-autopilot/tests/test_qa_evidence.py:197-210（test_check_uses_under_one_cpu_second_on_the_worst_task_lines）
  - メモ: 壁時計の代わりに子プロセスの CPU 時間で測る形を借りる
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_qa_evidence.py plugins/spec-autopilot/tests/test_stop_bounds.py plugins/spec-autopilot/tests/test_watch.py -q -n auto

## 変えない挙動
- await のプロセスが無ければ止める: plugins/spec-autopilot/tests/test_overnight.py::test_stop_hook_blocks_when_the_await_process_died
- await.json が壊れていれば放さない: plugins/spec-autopilot/tests/test_overnight.py::test_stop_hook_blocks_when_the_await_record_is_unreadable
- timer の sleep が無ければ止める: plugins/spec-autopilot/tests/test_autopilot.py::test_stop_hook_releases_when_another_tool_follows_the_timer
- 後の tool に名指しされた timer は数えない: plugins/spec-autopilot/tests/test_autopilot.py::test_stop_hook_does_not_count_a_timer_named_by_a_later_tool

## 前提
- 目的に届く: 負荷の下で落ちた 7 件は、上の 3 種類の原因のどれかに当たる。負荷を上げ続ければ、時限を持つテストはいつかは落ちる（R3 は、観測した負荷で通ることを求める）
- 運用: なし（判定を直すだけ）
- 普通のやり方: なし（この plugin の hook の中の時刻の比べ方で、外の慣行は当たらない。再利用された pid のプロセスは、記録より前には起動できないので、記録より後の側だけを見れば再利用は見分けられる）
- 前提: await の `started_at` は、import と `gh pr view` の後に取る。負荷の下で `import overnight` だけで 1.2〜2.0 秒かかった
  - path: plugins/spec-autopilot/scripts/overnight.py:243-245
- 前提: awaiting は起動の時刻と `started_at` の差を前後 WINDOW_SEC で比べる
  - path: plugins/spec-autopilot/hooks/stop.py:142
- 前提: wait_state は ps を読む前に取った now を `_sleeping` に渡す
  - path: plugins/spec-autopilot/hooks/stop.py:384
  - path: plugins/spec-autopilot/hooks/stop.py:393
- 前提: test_qa_evidence の spaces 系のテストは、時限を check_with の前に当てるので、準備の init にも時限がかかる（負荷の下で `init game` が TimeoutExpired で落ちた。実測の件数は repo の外の記録）
  - path: plugins/spec-autopilot/tests/test_qa_evidence.py:115-126
  - path: plugins/spec-autopilot/tests/test_autopilot.py:76-81
- 過去: PR #86 は test_the_wait_is_not_counted_in_the_budget の幅を 0.5 秒から 2 秒に広げたが、負荷の下で再び落ちた

## 作り方
hook: awaiting は、起動の時刻（今 − 経過）が `started_at + WINDOW_SEC` 以下なら合うとする（argv・host の子孫・期限の検査は残す）。wait_state は ps を読んだ後に取った時刻を `_sleeping` に渡す（ps を読むまでの遅れを、sleep の起動の比べに入れない）。見回り役の alive は、比べる相手が起動の後の遅れを含まないので変えない。
テスト: 予算のテストは、2 回の budget_view の時刻を monkeypatch で固定し、awaits.jsonl の待ちの長さだけ予算が減らないことを確かめる。timer のテストは、sleep を起こした直後に timer の記録を作り直す。test_qa_evidence の時限は check の呼び出しにだけかけ、worst lines の時限は子プロセスの CPU 時間で測る（docs/adr/2026-12-06-flaky-28.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | awaiting の時刻の比べ方を、記録より後の側だけにする | 全部 |
| R2 | wait_state が ps を読んだ後の時刻で sleep の起動を比べる | 全部 |
| R3 | 実時間の差・壁時計の時限をテストから外すか、check の呼び出しだけにかける | 全部 |
| R4 | 外した時限の代わりに、固定した時刻と CPU 時間で同じ退行を確かめる | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | `started_at` を起動より 5 秒後にした await.json と、生きている await のプロセスで stop.py を回す。起動が `started_at` より 5 秒後のプロセスでも回す | base では 1 つ目を止め、tip では放す。2 つ目は base でも tip でも止める |
| R2 | 手元で実物 | ps を 4 秒遅らせた偽の ps と、生きている timer の sleep で stop.py を回す | base では止め、tip では放す |
| R3 | 手元で実物 | R3 の負荷をかけて、R3 のテストを 3 回回す | base では 1 回以上落ち、tip では 3 回とも通る |
| R4 | 手元で実物 | 待ちを予算に数える・timer が無くても放す・check の正規表現を遅くする退行を一時に入れて、R3 のテストを回す | どの退行でも、対応するテストが落ちる |

- 目的の確かめ: マージ後（次の数本の PR の CI と、負荷の高い手元の全量で、これらのテストが落ちないことを見る）

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: bug-fix
- 想定する脅威: Stop hook の放す判定を変える。別のセッションの await や、pid を再利用した別のプロセスを生きている待ちと読んで放すこと（argv・host の子孫・記録より後の起動の検査は残す）

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時の負荷・偽の ps と、この worktree の plugin
- QA の書き込み先: 手元の一時のファイルと、spec のディレクトリの evidence だけ
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
