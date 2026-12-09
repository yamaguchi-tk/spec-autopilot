# セッションの記録が読めない形のとき、行列の読み手が traceback で落ちずに 1 行で断る

- ADR: docs/adr/2026-12-09-session-record-399.md

## 目的
人の発言（順に）:「Issueを順次対応して」「直す中身が決まっているものはHITL不要で順次マージして良い」、#249 を閉じて次へ進むかの問いに「閉じて次へ」。直す Issue は #399（#389 の評価役の low から作った Issue）。

観測した事実: セッションの記録 `sessions/<id>.json` が深い入れ子の JSON（読むと RecursionError）や、形の読めない JSON（`{"a":1}` のような並びでないもの。ValueError）のとき、`lineup.py next` と `autopilot.py approve --queue` は traceback で落ちる。block の後の承認し直しも、同じ記録を読むところで RecursionError がすり抜ける。

できあがったら、記録が読めない形でも、これらは traceback で落ちずに、記録が読めないことと元の型名を書いた 1 行で断る（行列は進めない）。Stop hook は今までどおり、記録が読めない理由で止める。

## 要件
- R1: このセッションの記録が深い入れ子の JSON（読むと RecursionError）か、並びでない JSON のとき、`lineup.py next` は traceback で落ちず、どの spec にも着手せずに、記録が読めないことと元の型名（RecursionError・ValueError）を書いた 1 行の ERROR を出して rc 1 で終わる。
- R2: R1 と同じ記録のとき、`autopilot.py approve <dir> --by .. --queue` と `autopilot.py lint <dir> --queue` は traceback で落ちず、記録が読めないことと元の型名を書いた 1 行の ERROR で断り、spec を discovery のまま残す。
- R3: R1 と同じ記録のとき、Stop hook は今までどおり、記録が読めない理由（元の型名つき）で止める。
- R4: このセッションの記録が深い入れ子の JSON のとき、block の後の承認し直し（`autopilot.py approve <dir> --by ..`）は traceback で落ちず、記録が読めないときの今の扱い（ほかの自走中の spec を数えずに承認し、記録を d だけで書き直す）になる。

## 非目標
- 読めない記録を消す・直すこと（記録の書き直しは、今の take_over〔record_spec〕の扱いのまま）
- 見回り役の扱いを変えること（セッションごとに例外を受けて、ほかのセッションを見回り続ける。watch.py の cmd_tick）
- 版数を上げること（ほかの直しと合わせて、版数だけの PR で上げる）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/session.py:17-75（recorded_specs、release）
  - メモ: 読めない形（RecursionError を含む）を、元の型名を書いた ValueError に包んで上げる（state.load_state と同じ形）。記録を読み、読めなければ 1 行の ERROR で断る関数をここに足す（下の層で、scripts からは stages だけを import する。tests/test_import_layers.py の LOWER・OWNERS に名前を足す）。release の NOTE の型名も元の型名にする
- 変える: plugins/spec-autopilot/scripts/lineup.py:192-201（specs）
  - メモ: 記録が読めなければ、読めない spec と同じく broken の 1 行にし、cmd_next が ERROR を出して rc 1 で終わる
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1004-1012（ahead_minutes、dependency_dirs）
  - メモ: 記録は session.py に足した関数で読み、読めなければ 1 行の ERROR で断る。autopilot.py は 1508 行で、行数を増やさない
- 変える: plugins/spec-autopilot/hooks/stop.py:162-168（recorded）
  - メモ: 型名を state.why で出す（recorded_specs が包んでも、元の型名を出す）
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:978
  - メモ: lint --queue が ahead_minutes を呼ぶ
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1021-1036
  - メモ: queue_lint（approve --queue）と enqueue が ahead_minutes と dependency_dirs を呼ぶ
- 呼び出し元: plugins/spec-autopilot/scripts/waits.py:41-57
  - メモ: running_other が recorded_specs を呼び、受け口は (OSError, ValueError, AttributeError)。源で包めば RecursionError も受かる。waits.py は変えない
- 呼び出し元: plugins/spec-autopilot/scripts/session.py:28-75
  - メモ: record_spec・release が recorded_specs を呼び、受け口は (OSError, ValueError)
- 呼び出し元: plugins/spec-autopilot/scripts/watch.py:156-325
  - メモ: reasons・others_alive・tick_one が recorded_specs を呼ぶ。cmd_tick がセッションごとに Exception を受けるので変えない
- 別の実装: plugins/spec-autopilot/scripts/state.py:58-91
  - メモ: load_state が同じ形で包み、read_specs が refuse の 1 行で断る。手本にする
- 同じ入力: recorded_specs
- 手本: plugins/spec-autopilot/tests/test_lineup_missing_state.py:21-50
  - メモ: 深い入れ子の JSON で RecursionError を上げさせる deep の fixture を使い回す
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_lineup_missing_state.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_watch.py plugins/spec-autopilot/tests/test_stale_waiting.py -q -n auto

## 変えない挙動
- next は state.json の無い spec を 1 行出して飛ばし、次に着手する: plugins/spec-autopilot/tests/test_lineup.py::test_next_skips_a_recorded_spec_without_state_json_with_the_reason_and_starts_the_following_one
- next は state.json があるのに読めない spec で、着手せずに ERROR で止まる: plugins/spec-autopilot/tests/test_lineup.py::test_next_stops_without_starting_anything_when_a_recorded_state_json_is_unreadable
- approve --queue は state.json の読めない spec で、その名前を書いた ERROR で断る: plugins/spec-autopilot/tests/test_lineup_missing_state.py::test_queue_refuses_with_one_error_line_naming_the_spec_whose_state_json_cannot_be_read

## 前提
- 目的に届く: 記録を読む源（recorded_specs）で読めない形を ValueError に包み、ValueError を受けない読み手（next・approve --queue・lint --queue）が 1 行で断れば、記録が読めない形で traceback になる経路は無くなる
- 運用: なし（コードの直しだけで、人や main が続けて行う作業は無い）
- 普通のやり方: 読めない形を読む源で 1 つの例外に包み、受け口をそろえるのは、この repo が #389 で load_state・after.pairs に取った形
- 前提: 深い入れ子の記録で、lineup.py next は RecursionError の traceback で落ちる（上がる型は Python の版と深さで変わる。テストは deep の fixture〔json.loads の差し替え〕で RecursionError を上げさせる）
  - コマンド: `python3 -c "import json; json.loads('['*200000)"` → Python 3.14.7 で RecursionError（'[' 100000 個では JSONDecodeError）
  - コマンド: `SPEC_AUTOPILOT_HOME=<一時> CLAUDE_CODE_SESSION_ID=s1 python3 plugins/spec-autopilot/scripts/lineup.py next` → sessions/s1.json を '[' 200000 個にすると RecursionError の traceback
- 前提: 並びでない記録（`{"a":1}`）でも、lineup.py next は ValueError の traceback で落ちる
  - コマンド: `SPEC_AUTOPILOT_HOME=<一時> CLAUDE_CODE_SESSION_ID=s1 python3 plugins/spec-autopilot/scripts/lineup.py next` → sessions/s1.json を {"a":1} にすると ValueError の traceback
- 前提: recorded_specs は json.loads の例外を包まずに上げる
  - path: plugins/spec-autopilot/scripts/session.py:22
- 前提: lineup.specs・ahead_minutes・dependency_dirs は recorded_specs の例外を受けない
  - path: plugins/spec-autopilot/scripts/lineup.py:196
  - path: plugins/spec-autopilot/scripts/autopilot.py:1005
  - path: plugins/spec-autopilot/scripts/autopilot.py:1011
- 前提: running_other の受け口は (OSError, ValueError, AttributeError) で、RecursionError を受けない
  - path: plugins/spec-autopilot/scripts/waits.py:45-50
- 前提: Stop hook は recorded_specs の例外を全部受け、型名を type(e).__name__ で出す
  - path: plugins/spec-autopilot/hooks/stop.py:164-168
- 過去: #389（PR 402）が load_state・after.pairs で同じ包み方を入れ、その評価役が recorded_specs の残りを #399 にした。同じ Issue を直す PR・spec は、gh の検索（PR 402 だけが当たり、#399 を作った PR）と git grep（0 件）で無いと確かめた

## 作り方
recorded_specs で、読めない形（RecursionError を含む）を元の型名を書いた ValueError に包む。session.py に、記録を読み、読めなければ記録が読めないことと元の型名を書いた 1 行の ERROR で断る関数を足し、ahead_minutes・dependency_dirs はそれで読む。lineup.specs は記録が読めなければ broken の 1 行にする。Stop hook の型名は state.why で元の型名にする（docs/adr/2026-12-09-session-record-399.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | lineup.specs が recorded_specs の ValueError を受け、broken の 1 行（元の型名つき）にする。cmd_next は今のまま ERROR を出して rc 1 | 全部 |
| R2 | ahead_minutes・dependency_dirs が session.py に足した関数で記録を読み、読めなければ 1 行の ERROR で断る | 全部 |
| R3 | recorded_specs が包んでも、Stop hook は state.why で元の型名を出す | 全部 |
| R4 | recorded_specs が RecursionError を ValueError に包むので、running_other・record_spec の今の受け口で受かる | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の SPEC_AUTOPILOT_HOME で sessions/s1.json を深い入れ子と `{"a":1}` にし、CLAUDE_CODE_SESSION_ID=s1 で lineup.py next を回す。手元の Python の json.loads が深い入れ子で RecursionError を上げないときは、json.loads を差し替えて同じに回す | base は traceback で落ちる。tip は traceback を出さず、記録が読めないことと元の型名（RecursionError・ValueError）を書いた 1 行の ERROR で rc 1 |
| R2 | 手元で実物 | 同じ記録で、discovery の spec に approve --queue と lint --queue を回す | base は traceback で落ちる。tip は traceback を出さず、元の型名を書いた 1 行の ERROR で断り、spec は discovery のまま |
| R3 | 手元で実物 | 同じ記録で Stop hook（hooks/stop.py）に停止の入力を渡す | base も tip も、記録が読めない理由（元の型名 RecursionError）で止める |
| R4 | 手元で実物 | spec を block にし、記録を深い入れ子にして、block の後の承認し直しを回す | base は traceback で落ちる。tip は traceback を出さずに承認し、記録はその spec だけになる |

- 目的の確かめ: R1

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: bug-fix
- 想定する脅威: 事故だけ（途中で切れた書き込み・壊れた記録）。敵対的に作った記録は対象にしない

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
