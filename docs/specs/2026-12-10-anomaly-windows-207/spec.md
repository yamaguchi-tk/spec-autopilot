# 異常の数え方を、spec ごとの窓・別の id の記録・コマンドの位置の sleep で数える（#207）

- ADR: docs/adr/2026-12-10-anomaly-windows-207.md

## 目的
人の発言（順に）:「Issueを順次対応して」「直す中身が決まっているものはHITL不要で順次マージして良い」「次へ進む」。直す Issue は #207。

観測した事実: Issue #207 は、`autopilot.py anomalies` で直近 4 日の自走のセッション 38 本を数え、件数の多い 6 本の「承認後に人へ問い」39 件のうち、数える範囲の誤りが 20 件、本当に聞かなくてよかったのが 4 件だったと報告している。今のコードで次を確かめた。
- CLI（since なし）の窓は、最初の approve の出力から最初の done の出力（`DONE_OUT`）までの 1 本だけ（plugins/spec-autopilot/scripts/transcript.py:214-241）。done の出力を `| tail -5` で切ると done の行が無く、transcript の終わりまで数える。2 本目以降の spec の自走は数えず、間の壁打ちを数える
- subagent の記録は、transcript と同じ session id のディレクトリだけを探す（transcript.py:269-301、360 行目）。手元の `~/.claude/projects` で、agentId を持つ 35,091 組のうち 602 組は、記録が別の session id のディレクトリにだけあった
- `_SLEEP_SEC`（transcript.py:21）は `grep 'x\|sleep 900'` の引用符の中の `|sleep 900` も拾う
- 「裏で走った agent」は、前景を明示しなかった agent をどれも数える（transcript.py:159-160、208-211）。手元の approve を含む transcript 519 本で、R1 の窓（下の作り方の見分け方）の中で数える裏の agent 1,362 件のうち、pre-pr-review が裏で起動させる independent-reviewer が 75 件、light-lane-independent-reviewer が 90 件、plain-writing の document-writer・reader-reviewer が 273 件、general-purpose が 42 件あった（main が python で数えた）。前景で起動させると手順が決めているのは spec-autopilot の agent だけ（plugins/spec-autopilot/references/stages/c-build.md:5、references/stages/return.md:29、references/stages/b-agree.md:16、references/stages/c-after-done.md:15）

できあがったら、`autopilot.py anomalies` の件数が、spec ごとの自走の間だけを数え、改善の根拠に使える。

## 要件
- R1: `autopilot.py anomalies <transcript>` は、transcript の中の spec ごとの自走の間（承認から、その spec の done か block まで）だけを数え、足して出す。done の後と、次の spec の壁打ちは数えない。done の出力が切れていても件数は変わらない。done も block も無い自走は、次の承認か transcript の終わりまで数える。前の自走の本文の問いと確認待ちは、次の自走に持ち越さない。
- R2: 裏の agent の記録が、transcript と別の session id の側にだけあっても、その agent が走っていた間の人の発言を「承認後に人へ問い」に数えない（記録がどこにも無いときは今までどおり数える）。
- R3: 「待ちの poll」は、引用符（`'…'`・`"…"`）の中の `sleep`・`until`・`while` を数えない。コマンドの位置の `sleep`（`sleep 120`、`; sleep 60`、`do sleep 5`）は今までどおり数える。
- R5: 「裏で走った agent」は、spec-autopilot の agent だけを数える。ほかの plugin・skill の agent（pre-pr-review の independent-reviewer など）は、起動の仕方をその skill の手順が決めるので数えない。spec-autopilot の agent で前景を明示しなかったものは今までどおり数える。
- R4: since を渡す数え方（Stop hook・done・block）の窓と、CLI の出力の形は今と同じにする。R2・R3・R5 の判定は、since を渡す数え方にも効く。

## 非目標
- Stop hook が待つ agent を決める判定（plugins/spec-autopilot/hooks/stop.py:369-393 の _running）を、別の session id の記録で決めること（hook の判定を変えるので、別の Issue にする）
- runs.jsonl に異常の件数を残すこと
- 引用符の中で回す本物の待ち（`bash -c "while …; do sleep 30; done"`）を数えること
- 版数を上げること（ほかの直しと合わせて、版数だけの PR で上げる）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/transcript.py:80-85（_polls）
  - メモ: 引用符の中を空白に置き換えてから、_LOOP・_LOOP_SLEEP・_SLEEP_SEC を当てる（R3）。起こし直しの timer の判定（_LONE_SLEEP）は元のコマンドで見る
- 変える: plugins/spec-autopilot/scripts/transcript.py:151-164（_tool_use）
  - メモ: since なしのとき、Bash の done・block のコマンドで、その時点の件数を窓の控えにする（R1）。Agent・Task はどの型も今までどおり控え（裏の agent が走る間の人の発言を数えないため。transcript.py:233）、「裏で走った agent」の件数に入れるのは subagent_type が `spec-autopilot:` で始まるものだけにする（R5）
- 変える: plugins/spec-autopilot/scripts/transcript.py:214-241（_own_output、_tool_results）
  - メモ: since なしのとき、窓の中の approve の出力で窓を閉じて新しい窓を開き、done の出力では返さない。since があるときは今と同じく done の出力で返す（R4）
- 変える: plugins/spec-autopilot/scripts/transcript.py:269-301（_finished_at、_last_row）
  - メモ: 記録のファイルを、同じ session id のディレクトリになければ、同じ project のディレクトリの `*/subagents/` から探す（R2）
- 変える: plugins/spec-autopilot/scripts/transcript.py:349-377（anomalies）
  - メモ: since なしのとき、窓ごとの件数（控えがあれば控え）を足して返す
- 変える: plugins/spec-autopilot/README.md:36（anomalies）
  - メモ: `anomalies <transcript>...` の説明に、spec ごとの自走の間（承認から done か block まで）を数えて足すと書く
- 呼び出し元: plugins/spec-autopilot/scripts/transcript.py:402-411
  - メモ: cmd_anomalies（`autopilot.py anomalies`。since なし）
- 呼び出し元: plugins/spec-autopilot/hooks/stop.py:655
  - メモ: anomaly_notice（since あり。R4）
- 呼び出し元: plugins/spec-autopilot/scripts/transcript.py:386
  - メモ: done_anomalies（done と block が呼ぶ。since あり。R4）
- 別の実装: plugins/spec-autopilot/hooks/stop.py:369-393
  - メモ: _running は同じ session id の subagents だけを読む（変えない。非目標）
- 同じ入力: subagents、sleep、APPROVED_OUT、DONE_OUT
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_anomalies.py plugins/spec-autopilot/tests/test_main_usage.py plugins/spec-autopilot/tests/test_stop_bounds.py plugins/spec-autopilot/tests/test_json_recursion_410.py plugins/spec-autopilot/tests/test_json_recursion_410_2.py plugins/spec-autopilot/tests/test_lineup_missing_state.py plugins/spec-autopilot/tests/test_counter_evidence.py plugins/spec-autopilot/tests/test_question_shape.py -q -n auto

## 変えない挙動
- CLI は approve から done までだけを数える: plugins/spec-autopilot/tests/test_anomalies.py::test_cli_counts_only_between_approve_and_done
- since なしの anomalies は done までの件数を返す: plugins/spec-autopilot/tests/test_anomalies.py::test_anomalies_stops_at_done_and_returns_the_counts_so_far
- poll は数え、起こし直しの timer と短い sleep は数えない: plugins/spec-autopilot/tests/test_anomalies.py::test_cli_counts_polling_but_not_the_wake_up_timer_or_short_sleeps
- Stop hook は記録した承認の後だけを数える: plugins/spec-autopilot/tests/test_anomalies.py::test_stop_hook_counts_only_after_the_recorded_approve
- done は done までの transcript を数える: plugins/spec-autopilot/tests/test_anomalies.py::test_done_counts_the_transcript_up_to_done_even_without_a_stop_in_between

## 前提
- 目的に届く: R1・R2・R3・R5 は Issue の原因 1〜5 を直す（原因 1・2 → R1、3 → R2、4 → R5、5 → R3）
- 運用: なし（コードの直しだけ）
- 普通のやり方: 区切りの印は、切られうる出力ではなく、必ず残るコマンドの行で取る（tool_use の行は、コマンドを回す前に transcript に書かれる。出典: plugins/spec-autopilot/scripts/transcript.py:154 の _tool_use が、tool_use の行で autopilot.py のコマンドの id を控える）
- 過去: #187（PR 225）で、裏の agent が走っていたかを subagent の記録の行の時刻と meta.json で決めるようにした
- 前提: since を渡す呼び出し元は、どれも自走中か done・block の時点で数える（Stop hook は phase が building の spec だけ）
  - path: plugins/spec-autopilot/hooks/stop.py:650-655
  - path: plugins/spec-autopilot/scripts/autopilot.py:1153
  - path: plugins/spec-autopilot/scripts/autopilot.py:1185
- 前提: subagent の記録は `<project>/<session id>/subagents/agent-<id>.jsonl` と `.meta.json` に書かれる
  - path: plugins/spec-autopilot/scripts/transcript.py:360
- 前提: 手順の done・block は `python3 "<plugin>/scripts/autopilot.py" done …` の形で回り、`autopilot.py` と `done` の間に引用符が入る（テストの approve_rows も同じ形）。手元の transcript では、変数に入れた形（`python3 $A done $D`）も約 100 件あった。done・block の出力（`done: 承認から`・`blocked: R`）を返した Bash 762 件のうち、作り方の見分け方は 731 件に当たり、当たらない 31 件はテストや grep のコマンドだった（main が python で数えた）
  - path: plugins/spec-autopilot/commands/autopilot.md:10
  - path: plugins/spec-autopilot/tests/test_anomalies.py:50

## 作り方
since なしのときだけ、窓を approve の出力ごとに開き、Bash の tool_use のコマンドが `(?:autopilot\.py|\$\{?\w+\}?)["']?[ \t]+(?:done|block)[ \t]`（間は空白とタブだけ。改行をまたぐ loop の終わりの `done` に当てない） に当たる行で、その時点の件数を控え（id が文字列の tool_use だけ。id が文字列でない行は今までどおり読まずに数え続ける。tests/test_anomalies.py:445）、次の approve の出力か終わりで控え（無ければその時点の件数）を足す。失敗した done を回し直すと控えが上書きされるので、最後の done・block で閉じる。subagent の記録は、同じ session id に無ければ同じ project の別の id から読む。poll の判定は、引用符の中を消したコマンドに当てる。Agent・Task はどの型も今までどおり控え（裏の agent が走る間の人の発言を数えないため。transcript.py:233）、「裏で走った agent」の件数に入れるのは subagent_type が `spec-autopilot:` で始まるものだけにする（docs/adr/2026-12-10-anomaly-windows-207.md）。

窓を閉じる印の決め方は docs/adr/2026-12-10-anomaly-windows-207-finish-mark.md で作り直した: 控えは、done・block の文（次の `;`・`&&`・`||`・`|`・改行まで）に `-h`・`--help` が無いときに取り、取り消すのは、出力に autopilot.py の done・block の subcommand の使い方の行（`usage: autopilot.py done …`・`usage: autopilot.py block …`）が、同じ Bash の help の付いた done・block の文の数より多くあり、`done: 承認から`・`blocked: R` が無いときだけにする（help の文が出した使い方の行の分は取り消しに数えない）。ほかの道具の usage とトップレベルの `usage: autopilot.py [-h]` は見ない。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 窓ごとに done・block のコマンドで件数を控え、窓の終わりで足す | 全部 |
| R2 | 記録のファイルを同じ project の `*/subagents/` からも探す | 全部 |
| R3 | 引用符の中を空白に置き換えてから poll を判定する | 全部 |
| R5 | Agent・Task の subagent_type で数える agent を決める | 全部 |
| R4 | since があるときの道は変えない | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | approve → 問い → `python3 "$P/autopilot.py" done … \| tail -5`（引用符を挟む形。done の行の無い出力）→ 人の発言 → 2 本目の壁打ちの発言 → approve → 問い → 同じ形の block のコマンド、の transcript を作り、`autopilot.py anomalies` を回す | 承認後に人へ問い 2（各窓の問い 1 つずつ。done の後と壁打ちの発言を数えない） |
| R2 | 手元で実物 | 裏の agent の記録を別の session id のディレクトリにだけ置き、agent が走る間に人が話す transcript で CLI を回す | 走る間の発言を数えない（記録が無いときは今までどおり数える） |
| R3 | 手元で実物 | `grep 'x\|sleep 900' f`、`echo "while true"` と、`sleep 120`・`do sleep 5` の transcript で CLI を回す | 引用符の中は数えず、コマンドの位置は数える |
| R5 | 手元で実物 | `debug-and-review:independent-reviewer` を `run_in_background: true` で、`spec-autopilot:autopilot-implementer` を前景の明示なしで起動した transcript で CLI を回す | 裏で走った agent 1（implementer だけ）。independent-reviewer が裏で走る間に人が話しても、承認後に人へ問い 0 |
| R4 | 手元で実物 | 回帰テストを回し、Stop hook と done の件数を直す前と比べる | 回帰テストが通り、記録が同じ session id にあり、R5 の外の agent と引用符の中の sleep を含まないとき、since がある数え方の件数が同じ |
| R1 | 手元で実物 | 手元の approve を含む transcript を、直す前と後の `autopilot.py anomalies` で数える | 承認後に人へ問いと裏で走った agent の合計が減り、spec-autopilot の agent の裏の起動の件数は残る。見分け方に当たった Bash のうち、done・block の実行でないもの（出力に `done: 承認から`・`blocked: R` も、done・block の ERROR も無いもの）の件数を出す |

- 目的の確かめ: R1

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: feature
- 想定する脅威: 事故だけ（件数の数えすぎ・数え漏れ）。敵対的に作った transcript は対象にしない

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
