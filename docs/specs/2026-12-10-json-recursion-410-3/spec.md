# 深い入れ子の JSON を、待ちの記録と Stop hook の transcript でも ValueError に包む（#410 の 3 本目）

- ADR: docs/adr/2026-12-10-json-recursion-410-3.md

## 目的
人の発言（順に）:「Issueを順次対応して」「直す中身が決まっているものはHITL不要で順次マージして良い」「次へ進む」。直す Issue は #410。

観測した事実: 深い入れ子の JSON（`'[' * 200000`）を json.loads に渡すと、Python 3.14 では RecursionError が上がる。#410 の 1 本目（PR 417）と 2 本目（PR 418）は scripts/stages.py の loads（ValueError でない例外を元の型名を書いた ValueError に包む）で 18 か所を直した。残りは 3 か所で、どれも ValueError だけを受けている。今の main で測った症状は次のとおり。
- deploy._awaits（awaits.jsonl の待ちの記録を読む）: 深い入れ子の行で RecursionError が関数の外へ出る。Stop hook と見回り（watch）は「成果物か state.json の値が読めない（RecursionError）。直して続ける」と言う（壊れた行なら「行を消さず autopilot.py block で人に戻す」と言う）。`autopilot.py status`・`check` は UnreadableAwaits の代わりに RecursionError の traceback で落ちる
- deploy.await_record（await.json の機械の待ちを読む）: 深い入れ子で RecursionError が出て、`autopilot.py status` が rc=1 の traceback で落ちる（壊れた JSON なら None を返し、status は rc=0）
- stop.scan（Stop hook が transcript を読む）: 深い入れ子の行で RecursionError が出て、呼び出し元の wait_state の `except Exception` が transcript 全体を「待ちなし」（None）にする（壊れた行なら、その行だけを飛ばして続きを読む）

できあがったら、この 3 か所は深い入れ子の JSON を今の壊れた JSON と同じ扱いにし、#410 の 21 か所がすべて閉じる。21 か所は、1 本目の ADR が数えた 19 か所に、2 本目で見つけた try の外の overnight.read_launch の 2 か所を足した数（docs/adr/2026-12-10-json-recursion-410-2.md）。

## 要件
- R1: deploy._awaits は、awaits.jsonl の行が深い入れ子の JSON のとき、壊れた行と同じ扱いにする（strict なら UnreadableAwaits で止め、strict=False なら飛ばす）。Stop hook・見回り・status・check の入口も、壊れた行のときと同じ出力にする。
- R2: deploy.await_record は、await.json が深い入れ子の JSON のとき、壊れた JSON のときと同じ None を返す。`autopilot.py status` の入口も、壊れた JSON のときと同じ終了コードと出力にする。
- R3: stop.scan は、transcript の行が深い入れ子の JSON のとき、壊れた行と同じく飛ばして続きを読む。wait_state の入口も、壊れた行のときと同じ値を返す。
- R4: 上の 3 か所は、壊れた JSON・object・object でない JSON のとき、今と同じ値・例外を返す。

## 非目標
- goal.recorded_goals・session.recorded_specs の自前の包みを stages.loads に寄せること（どちらも今は漏れていない）
- stop.py の _running（373 行）と main（683 行）を変えること（どちらも `except Exception` で受けていて、漏れていない）
- 壊れた awaits.jsonl で status・check が UnreadableAwaits の traceback を出す今の挙動を変えること（深い入れ子をそれと同じにするだけ）
- 版数を上げること（ほかの直しと合わせて、版数だけの PR で上げる）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/deploy.py:675-696（_awaits）
- 変える: plugins/spec-autopilot/scripts/deploy.py:736-749（await_record）
  - メモ: deploy.py は先頭で stages を import 済み。json.loads を stages.loads に替える。deploy.py に json.loads が残らなければ import json を消す
- 変える: plugins/spec-autopilot/hooks/stop.py:241-308（scan）
  - メモ: scan は関数の中で transcript を import している。同じ形で関数の中に `import stages` を足し、json.loads を stages.loads に替える（stop.py の 373・683 行の json.loads は変えないので import json は残す）
- 呼び出し元: plugins/spec-autopilot/scripts/deploy.py:649
- 呼び出し元: plugins/spec-autopilot/scripts/deploy.py:657
- 呼び出し元: plugins/spec-autopilot/scripts/morning.py:21
- 呼び出し元: plugins/spec-autopilot/scripts/morning.py:217
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1252
- 呼び出し元: plugins/spec-autopilot/scripts/watch.py:146
- 呼び出し元: plugins/spec-autopilot/hooks/stop.py:132
- 呼び出し元: plugins/spec-autopilot/hooks/stop.py:390
- 別の実装: plugins/spec-autopilot/scripts/stages.py:20-28
  - メモ: 1 本目で足した loads（変えない）
- 同じ入力: at、pid、started_at、deadline、timestamp
- 手本: plugins/spec-autopilot/scripts/transcript.py:88-94
  - メモ: 1 本目で stages.loads に替えた形（受け口の except ValueError はそのまま）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_batch_wait_readers.py plugins/spec-autopilot/tests/test_stop_bounds.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_json_recursion_410.py plugins/spec-autopilot/tests/test_json_recursion_410_2.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_autopilot.py::test_wait_state_asks_for_a_timer_when_processes_cannot_be_read -q -n auto

## 変えない挙動
- 切れた待ちの記録はファイルと行を名指しして止める: plugins/spec-autopilot/tests/test_overnight.py::test_an_unreadable_await_row_stops_with_the_file_and_line
- 読めない待ちの記録は check と Stop hook を止め、block で人に戻せる: plugins/spec-autopilot/tests/test_overnight.py::test_an_unreadable_await_row_stops_check_and_the_stop_hook_but_block_hands_it_to_the_human
- 読めない待ちの記録は、パスを出さずに人に戻す文にする: plugins/spec-autopilot/tests/test_batch_wait_readers.py::test_an_unreadable_await_row_is_handed_to_the_human_without_the_path_or_a_fix_and_continue
- 読めない await.json では Stop hook が止める: plugins/spec-autopilot/tests/test_overnight.py::test_stop_hook_blocks_when_the_await_record_is_unreadable
- ps が読めないときの wait_state: plugins/spec-autopilot/tests/test_autopilot.py::test_wait_state_asks_for_a_timer_when_processes_cannot_be_read

## 前提
- 目的に届く: 3 か所を直すと、#410 が挙げた json.loads の読み手は、深い入れ子の JSON を壊れた JSON と同じ扱いにする。届かない点は無い
- 運用: なし（コードの直しだけで、人や main が続けて行う作業は無い）
- 普通のやり方: 1 本目（PR 417）と 2 本目（PR 418）が取った形と同じ
- 過去: PR 417 の commit の「fix: #410」で Issue が閉じ、開き直した。PR 418 では、評価役が「入口から通すテストが無い」ことを high にした
- 前提: stages.loads は ValueError をそのまま上げ、それ以外の例外を元の型名を書いた ValueError に包む
  - path: plugins/spec-autopilot/scripts/stages.py:20-28
- 前提: 3 か所の受け口は ValueError を受け、RecursionError を受けない
  - path: plugins/spec-autopilot/scripts/deploy.py:685-688
  - path: plugins/spec-autopilot/scripts/deploy.py:738-741
  - path: plugins/spec-autopilot/hooks/stop.py:252-255
- 前提: stop.py は scripts を sys.path に足し、scripts のモジュールを関数の中で import している
  - path: plugins/spec-autopilot/hooks/stop.py:52
  - path: plugins/spec-autopilot/hooks/stop.py:248

## 作り方
deploy._awaits・deploy.await_record・stop.scan の json.loads を stages.loads に替える。stop.py は scan の中で stages を import する（今の transcript の import と同じ形）。読み手の受け口は変えない（docs/adr/2026-12-10-json-recursion-410-3.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | _awaits が stages.loads で読み、今の except ValueError が受けて r=None にする | 全部 |
| R2 | await_record が stages.loads で読み、今の except (OSError, ValueError) が受ける | 全部 |
| R3 | scan が stages.loads で読み、今の except ValueError が受けてその行を飛ばす | 全部 |
| R4 | stages.loads は ValueError をそのまま上げ、成功した値はそのまま返す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | awaits.jsonl に深い入れ子の行を置き、_awaits を strict と strict=False で呼ぶ。Stop hook・見回り・status・check の入口からも回す | base は RecursionError、tip は壊れた行と同じ（UnreadableAwaits・飛ばす）で、入口の出力も壊れた行と同じ |
| R2 | 手元で実物 | await.json を深い入れ子にして await_record を呼ぶ。`autopilot.py status` の入口からも回す | base は RecursionError と rc=1、tip は None と、壊れた JSON と同じ rc と出力 |
| R3 | 手元で実物 | transcript に深い入れ子の行と、生きている agent と timer の行を置き、scan と wait_state を呼ぶ | base は scan が RecursionError で wait_state が None、tip は壊れた行と同じ値 |
| R4 | 手元で実物 | 3 か所に壊れた JSON・object・object でない JSON を渡す | base と tip で返す値・例外が同じ |

- 目的の確かめ: R1

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: bug-fix
- 想定する脅威: 事故だけ（途中で切れた書き込み・壊れた記録・深い入れ子の記録）。敵対的に作った記録は対象にしない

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
