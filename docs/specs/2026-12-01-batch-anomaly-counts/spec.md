# 「承認後に人へ問い」の件数を、数える時点で変わらないようにする

- ADR: docs/adr/2026-12-01-batch-anomaly-counts.md

## 目的
人の発言:「目的の spec でまとめて」「OK、承認」（目的の spec 2026-12-01-open-issues-batch の承認）。親の R10（#187）を受け持つ。

「承認後に人へ問い」の件数は、人の発言の時点で裏の agent が走っていたかを、数える時点のファイルの mtime で決める。そのため、agent が長い tool の間に書かない発言は Stop hook の時点で数えられ、done で数え直すと 0 でも、朝の報告に 1 が残る。終わりの知らせを読みそこねた agent は、15 分の間、人の発言を数えさせない。できあがったら、朝の報告のこの件数が、同じ transcript なら数える時点に依らず同じになる。

## 要件
- R1: 「承認後に人へ問い」の件数で、人の発言の時点で裏の agent が走っていたかの判定は、subagent の transcript の mtime を読まず、数える時点（Stop hook か done か）に依らず、同じ transcript と meta.json なら同じになる。
- R2: Stop hook の時点で数えた発言でも、その発言の時点で走っていたと後から分かった（発言より後に agent が書いた）ものは、done の報告の件数に入れない。
- R3: 発言より前に終わったと記録された agent の後の発言は、その agent が走っていたことにしない。途中の完了の知らせ（interim）の後の finished と、再開より前の finished は、終わりとみなさない。
- R4: 数えた発言の控えの無い state.json（この版より前の記録）の spec では、done は今までどおり記録と数え直しの大きいほうを出す。

## 非目標
- 終わりの知らせも meta.json の finished も残さずに消えた agent を見分けること（行の時刻で決める）
- 「承認後に人へ問い」以外の型の数え方を変えること
- この件数を止める・放すの判定に使うこと
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/transcript.py:157-228（_tool_results、_finish、_alive、_human）
  - メモ: 再開（resumedAgentId）と途中の完了の知らせ（interim）の時刻を、_alive が finished と比べるために持つ
- 変える: plugins/spec-autopilot/hooks/stop.py:427-452（anomaly_notice）
  - メモ: 数えた発言の時刻を state.json に控える（R2）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1424-1434（done_anomalies）
  - メモ: autopilot.py は 1493 行。行が足りないときだけ、done_anomalies を transcript.py に移す（挙動を変えない別の commit）。移すなら transcript の path を引数で受け、autopilot.py:1137 の done が session_transcript() を渡す。移した後に autopilot.py が anomalies を使わなくなるなら import を外す（test_import_layers.py:494 が使わない import を止める）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1132-1140（cmd_done）
  - メモ: done_anomalies を移したときだけ、引数に session_transcript() を渡す
- 変える: plugins/spec-autopilot/scripts/building.py:30-50（begin）
  - メモ: 数えた発言の控えの欄を、anomalies と同じく承認し直しで history に移し、新しい巡では消す（R2）
- 変える: plugins/spec-autopilot/README.md（全体）
  - メモ: 36 行目の自走の異常の説明。done が控えを判定し直すことを書く
- 変える: plugins/spec-autopilot/tests/test_anomalies.py（全体）
  - メモ: 415 行の mtime の窓で決めるテストを、行の時刻で決める形に書き直す
- 変える: plugins/spec-autopilot/tests/test_autopilot.py（全体）
  - メモ: 2622-2624 行が承認し直しで anomalies を history に移すことを見る。控えの欄も同じく見る
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1137
  - メモ: done が done_anomalies を呼ぶ
- 別の実装: plugins/spec-autopilot/hooks/stop.py:336-346
  - メモ: _running。meta.json の finished を読む手本
- 同じ入力: anomalies、finished、resumedAgentId
  - メモ: state.json の欄と、subagent の meta.json
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_anomalies.py plugins/spec-autopilot/tests/test_stop_bounds.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_import_layers.py -q -n auto
  - メモ: 全量は締めに 1 回と PR の CI で回す（CLAUDE.md:5）

## 変えない挙動
- 本文の問いの後の人の返事を数える: plugins/spec-autopilot/tests/test_anomalies.py::test_cli_counts_the_answer_to_a_question_asked_while_the_agent_runs
- 待ちの間の人の返事を数えない: plugins/spec-autopilot/tests/test_anomalies.py::test_cli_does_not_count_the_human_reply_while_waiting
- 承認の後に人へ問うと数える: plugins/spec-autopilot/tests/test_anomalies.py::test_cli_counts_asking_the_human_after_approve
- テストの全量: plugins/spec-autopilot/tests/

## 前提
- 目的に届く: 同じ transcript なら、Stop hook と done で走っていたかの判定がそろう。知らせも finished も残さずに消えた agent の間の発言は見分けない（非目標）
- 運用: 人は朝の報告（done の出力）で自走の異常の件数を読む。件数は知らせるだけで止める判定に使わない
  - 人の発言: 「目的の spec でまとめて」
  - path: plugins/spec-autopilot/hooks/stop.py:12（知らせるだけ）
- 普通のやり方: なし（spec-autopilot に固有の数え方の直しで、外に同じ種類のものが無い）
- 過去: #187 を直す PR・spec は無い（目的の spec の着手の前に gh と git grep で確かめた）。#187 は「承認後に人へ問い」の誤検知を直す PR の独立レビューで見つかった
  - メモ: 親の spec の `- 過去:` の行
- 前提: 承認後に人へ問いの数え方は、agent が走っていたかを subagent の transcript の mtime で決め、done は記録と数え直しの大きいほうを出す
  - path: plugins/spec-autopilot/scripts/transcript.py:202、plugins/spec-autopilot/scripts/autopilot.py:1424-1434
- 前提: Stop hook は件数が記録を超えたときだけ state.json の anomalies に書く
  - path: plugins/spec-autopilot/hooks/stop.py:442-448
- 前提: meta.json の finished は真偽で時刻を持たず、書かれた時刻は meta.json の mtime でしか分からない。host は途中の完了でも finished を書き、Stop hook の _running は起動・再開より前の finished と途中の完了の後の finished を終わりとみなさない
  - path: plugins/spec-autopilot/hooks/stop.py:336-346、plugins/spec-autopilot/scripts/transcript.py:157-190、plugins/spec-autopilot/tests/test_anomalies.py:279-285
- 前提: subagent の transcript の行の多くは時刻（timestamp）を持つ
  - コマンド: `python3 -c "import json,sys; rows=[json.loads(l) for l in open(sys.argv[1]) if l.strip()]; print(len(rows), sum('timestamp' in r for r in rows))" <最新の subagent の jsonl>` → 215 174（meta.json の欄にも finished がある）
  - path: plugins/spec-autopilot/hooks/stop.py:336-346（finished を読む今の実装）
- 前提: autopilot.py は 1493 行で、1500 行の目安まで 7 行しかない
  - コマンド: `wc -l plugins/spec-autopilot/scripts/autopilot.py` → 1493

## 作り方
この spec の ADR のとおり、走っていたかを、subagent の transcript の行の時刻（発言の後に書いた行があるか、発言の ALIVE_SEC 前より後の行があるか）と meta.json の finished で決める。finished の時刻は meta.json の mtime とし、起動・再開より前のものと、途中の完了の知らせの後のものは終わりとみなさない（stop._running と同じ扱い）。Stop hook は数えた発言の時刻を state.json に控え、done は読める transcript で控えた発言を判定し直し、走っていたと分かったものを外す。控えの無い state.json は今までどおり大きいほう。done_anomalies を transcript.py に移すのは、autopilot.py の行が足りないときだけ（挙動を変えない別の commit）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | _alive を subagent の transcript の行の時刻と meta.json の finished で決め、mtime を読まない | 全部 |
| R2 | Stop hook が数えた発言の時刻を state.json に控え、done が読める transcript で控えを判定し直す | 全部 |
| R3 | _alive が終わりの記録の時刻を発言の時刻と比べ、起動・再開より前と途中の完了の後の記録を終わりとみなさない | 全部 |
| R4 | 控えの欄が無ければ、done は今の大きいほうの出し方を使う | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 偽の transcript で、同じ発言を、ファイルの mtime だけを変えて 2 回数えるテスト | 2 回の件数が同じ |
| R2 | 手元で実物 | agent が 15 分を超えて書かない間の人の発言を、Stop の時点と、agent が発言の後に行を書いた後の done の時点で数えるテスト | Stop で控えた発言が done で外れ、件数が 0 になる |
| R3 | 手元で実物 | 発言より前に終わった agent と人の発言のテストと、途中の完了の知らせの後と再開より前に終わりが記録された agent のテスト | 前者は発言を数え、後者は 15 分の間の発言を数えない |
| R4 | 手元で実物 | 控えの欄の無い state.json に anomalies の記録を置いて done を打つテスト | 記録と数え直しの大きいほうが出る |

- 目的の確かめ: R2

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: bug-fix
- 親 spec: 2026-12-01-open-issues-batch
- 親の要件: R10
- 着手の順: 2026-12-01-batch-wait-readers → 2026-12-01-batch-approval-texts → 2026-12-01-batch-origin-wording → 2026-12-01-batch-anomaly-counts → 2026-12-01-batch-after-done-docs（親の子 1 → 子 2 → 子 3 の順を、分けた子に広げたもの。lineup.py next が承認した順に着手する）
- 想定する脅威: 事故（部品が人か agent に誤った案内・件数・止まりを返し、夜の自走が要らない block や誤った操作をする）。state.json・transcript・awaits.jsonl の偽造は防がない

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
