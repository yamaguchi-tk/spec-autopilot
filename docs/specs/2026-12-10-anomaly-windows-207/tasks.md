# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 窓・別の id の記録・引用符の中の sleep を、落ちるテストにして先に commit する [R1, R2, R3, R4, R5]
  - メモ: 入口（`autopilot.py anomalies` の CLI）から回す。道具は tests/test_anomalies.py の approve_rows・tool・result・say・agent_rows を使う。R2 は agent_rows で作った記録を、同じ project のディレクトリの別の session id の `subagents/` に移して作る。R1 の done・block は `python3 "$P/autopilot.py" done` と `python3 $A done $D` の両方の形で作る。R5 は Agent の input の subagent_type で作る。independent-reviewer が裏で走る間の人の発言を、承認後に人へ問いに数えないことも確かめる。R4 は since を渡す anomalies と Stop hook の件数が変わらないことを確かめる。commit のメッセージで fix・closes などの直後に Issue の番号を置かない
- [x] T2: transcript.py の窓・記録の探し方・poll の判定・数える agent を直す [R1, R2, R3, R4, R5]
  - メモ: README.md:36 の `anomalies <transcript>...` の説明に、spec ごとの自走の間を数えて足すことと、裏で走った agent は spec-autopilot の agent だけを数えることを書く
  - メモ: 窓は since なしのときだけ作り、since があるときの道は変えない。transcript.py は 467 行で、1500 行の目安の中
- [x] T3: 評価役の指摘を直す（done・block の見分け方が実行でないコマンドに当たる high と、low 2 件） [R1, R2, R4]
  - メモ: high（R1）: `done --help`・`block --help`・`$A block -h` で窓を閉じない。コマンドに `-h`・`--help` の引数があれば控えを取らない。あわせて、そのコマンドの tool_result の本文に argparse の `usage:` の行があれば（使い方の誤りと help）控えを取らない。控えは tool_use の行で取るので、結果の行で取り消すか、結果の行で控えを取る形にする（id が文字列でない行は今までどおり控えない）。評価役の再現: `python3 "$P/autopilot.py" block --help` の後の問いが数えられること。テストを先に足して落ちることを確かめてから直す
  - メモ: low: transcript.py の _agent_file の届かない `except OSError: pass` を外す（Path.glob は読めないディレクトリで例外を出さない）。Stop hook か done の入口から、R5 の外の agent を「裏で走った agent」に数えないことを確かめるテストを 1 本足す
- [x] T4: 評価役の 2 巡目の high を直す（help・usage の判定がコマンドと出力の全体に当たる） [R1]
  - メモ: `-h`・`--help` の判定は、done・block のコマンドに当たった位置から、次の `;`・`&&`・`||`・`|`・改行までの文だけに当てる（`... block ...; python3 "$P/autopilot.py" --help` と `$A done $D | tail -5; du -h docs` では窓を閉じる）。`usage:` による取り消しは、出力に `done: 承認から` か `blocked: R` があるときはしない。評価役の再現（inputs/R1.md の fail の 2 行）をテストにして先に落ちることを確かめる。断られた block でも控えを取るのは spec の作り方どおりなので変えない（PR 本文の限界に書く）
- [x] T5: 評価役の 3 巡目の high を直す（後ろの文の usage で、切れた出力の done・block の控えが取り消される） [R1]
  - メモ: 作り直し（docs/adr/2026-12-10-anomaly-windows-207-finish-mark.md）。前提: コマンドの全体と出力の全体から done・block が回ったかを推し量れる → 崩れた（1 つの Bash の別の文が `-h` と `usage:` を出す。評価役の 2・3 巡目の再現）
  - メモ: `usage:` による取り消しを、done・block の subcommand の usage の行（`^usage: autopilot\.py (?:done|block)\b`）があるときだけにする。トップレベルの `usage: autopilot.py [-h]` と、別の道具の usage では取り消さない（評価役の実測で、手元の 519 本の取り消し 23 件のうち、この形に当たらなくなるものは 0 件）。評価役の再現（inputs/R1.md の 9・10 行目）をテストにして先に落ちることを確かめる
- [x] T6: 評価役の 4 巡目の high を直す（同じ Bash の done・block の help の文が出した使い方の行で、本物の done・block の控えが取り消される） [R1]
  - メモ: 人の承認し直し（docs/adr/2026-12-10-anomaly-windows-207-finish-mark.md の「4 巡目の後の直し」）。取り消すのは、done・block の subcommand の使い方の行（`^usage: autopilot\.py (?:done|block)\b`）の数が、同じ Bash の help の付いた done・block の文の数より多く、`done: 承認から`・`blocked: R` が無いときだけにする。評価役の再現（inputs/R1.md の fail の 2 行。手元の実物 1 件の並び〔help の後の block が --req 抜けで使い方の行が 2 本〕は取り消すこと）をテストにして先に落ちることを確かめる
- [ ] T7: 評価役の承認し直しの後の 1 巡目の high を直す（窓を閉じるたびに走っている agent を忘れ、承認し直しか次の spec の承認の前に裏で起動して走っている agent の間の人の発言を、承認後に人へ問いに数える） [R2]
  - メモ: transcript.py の `_close` で、`running`（と、終わりの知らせを読むのに要る `agents`・`started`）は残し、空にするのは件数・控え・本文の問い・確認待ちだけにする。評価役の再現（inputs/R2.md の fail の行。approve x → 裏の Agent a1〔記録の最後の行は今〕→ approve x か approve y → 人の発言で、承認後に人へ問い 0。base も 0）をテストにして、先に落ちることを確かめる
