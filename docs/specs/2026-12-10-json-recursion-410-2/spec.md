# 深い入れ子の JSON を、残りの読み手でも ValueError に包む（#410 の 2 本目）

- ADR: docs/adr/2026-12-10-json-recursion-410-2.md

## 目的
人の発言（順に）:「Issueを順次対応して」「直す中身が決まっているものはHITL不要で順次マージして良い」「次へ進む」。直す Issue は #410。

観測した事実: 深い入れ子の JSON（`'[' * 200000`）を json.loads に渡すと、Python 3.14 では RecursionError が上がる。#410 の 1 本目（PR 417）は scripts/stages.py に loads を足し、transcript・runlog・watch の 6 か所をそれで読むようにした。2 本目の塊の autopilot.py・said.py・overnight.py・advisor_approval.py・preflight.py には、json.loads が RecursionError を受けずに読む箇所が 12 か所残る（try が直に囲む 10 か所と、try の外で読む overnight.read_launch の 2 か所。今の main を grep と ast で数えた）。どれも読めない記録を「空・None・飛ばす・読めない記録として扱う」つもりで ValueError を受けているが、RecursionError はすり抜けて関数の外へ出る。

できあがったら、この 5 ファイルの読み手は、深い入れ子の JSON を今の壊れた JSON と同じ扱いにする。残りの 3 か所（hooks/stop.py・deploy.py）は 3 本目で直す。

## 要件
- R1: autopilot.prompt_record（人の発言の記録を読む）と autopilot.session_transcript は、記録が深い入れ子の JSON のとき、壊れた JSON のときと同じ値（{}・None）を返す。
- R2: autopilot.human_said_at と said.collect は、transcript の行が深い入れ子の JSON のとき、壊れた行と同じ扱いにする（origin を含まない行は飛ばす。origin を含む行は、human_said_at は ValueError で上げ、collect は壊れた行として数える）。
- R3: overnight.launches は、subagent の meta.json か transcript が深い入れ子の JSON のとき、壊れた JSON のときと同じ扱いにする（meta.json なら数えない。transcript なら読めない記録として返す）。overnight.gh_json は、gh の出力が深い入れ子の JSON のとき、壊れた JSON と同じ RuntimeError を上げる。
- R4: advisor_approval.launches は、相談役の meta.json か transcript が深い入れ子の JSON のとき、壊れた JSON のときと同じ扱いにする（照合の起点より後に書いたなら ValueError、前なら読み飛ばす）。
- R5: preflight.load（SSO のキャッシュ）と preflight.gdd_plugin_on（Claude Code の設定）は、読む JSON が深い入れ子のとき、壊れた JSON のときと同じ値（{}・True）を返す。
- R6: 上の 12 か所は、壊れた JSON・object・object でない JSON のとき、今と同じ値・例外を返す。

## 非目標
- 3 本目（deploy.py・hooks/stop.py の 3 か所）を直すこと（変えるファイルが 6 以上で大きさ L になるので、同じ Issue #410 の 3 本目の spec で、この spec のマージの後に扱う。この spec の PR は Issue を閉じず `Refs #410` にし、commit のメッセージにも `fix: #410` の形で書かない）
- goal.recorded_goals・session.recorded_specs の自前の包みを stages.loads に寄せること（どちらも今は漏れていない）
- 版数を上げること（ほかの直しと合わせて、版数だけの PR で上げる）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:135-151（prompt_record）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:193-215（human_said_at）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1432-1440（session_transcript）
  - メモ: 3 つの関数の json.loads を stages.loads に替える（import stages は既にある）。autopilot.py は 1508 行で行数を増やさない
- 変える: plugins/spec-autopilot/scripts/said.py:24-38（collect）
  - メモ: said.py は stages を import していないので、先頭の import に `import stages` を足す（stages は carry だけを import するので輪はできない）
- 変える: plugins/spec-autopilot/scripts/overnight.py:112-120（gh_json）
- 変える: plugins/spec-autopilot/scripts/overnight.py:378-418（launches、read_launch）
  - メモ: 386・407・410 の json.loads を替える（410 は map の引数）
- 変える: plugins/spec-autopilot/scripts/advisor_approval.py:92-117（launches）
- 変える: plugins/spec-autopilot/scripts/preflight.py:61-195（gdd_plugin_on、load）
  - メモ: preflight.py は stages を関数の中で import する形を使っている（preflight.py:53・133）。gdd_plugin_on と load でも同じ形で関数の中に `import stages` を足す
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:155
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:244
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:247
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1154
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1186
- 呼び出し元: plugins/spec-autopilot/scripts/said.py:68
- 呼び出し元: plugins/spec-autopilot/scripts/said.py:74
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:149
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:391
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:431
- 呼び出し元: plugins/spec-autopilot/scripts/lineup.py:256
- 呼び出し元: plugins/spec-autopilot/scripts/advisor_approval.py:228
- 呼び出し元: plugins/spec-autopilot/scripts/advisor_approval.py:248
- 呼び出し元: plugins/spec-autopilot/scripts/preflight.py:39
- 呼び出し元: plugins/spec-autopilot/scripts/preflight.py:199
- 呼び出し元: plugins/spec-autopilot/scripts/preflight.py:203
- 呼び出し元: plugins/spec-autopilot/scripts/preflight.py:208
- 別の実装: plugins/spec-autopilot/scripts/stages.py:20-30
  - メモ: 1 本目で足した loads（変えない）
- 同じ入力: transcript_path、agentType、timestamp、startUrl、enabledPlugins
- 手本: plugins/spec-autopilot/scripts/transcript.py:87-93
  - メモ: 1 本目で stages.loads に替えた形（受け口の except ValueError はそのまま）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_said.py plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_watch.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_rollback.py plugins/spec-autopilot/tests/test_json_recursion_410.py plugins/spec-autopilot/tests/test_counter_evidence.py plugins/spec-autopilot/tests/test_autopilot.py::test_approve_refuses_when_the_transcript_cannot_be_read plugins/spec-autopilot/tests/test_autopilot.py::test_a_broken_row_without_origin_after_a_human_row_does_not_stop_the_gate plugins/spec-autopilot/tests/test_autopilot.py::test_a_broken_row_that_has_origin_still_stops_the_gate -q -n auto

## 変えない挙動
- transcript が読めないとき approve は断る: plugins/spec-autopilot/tests/test_autopilot.py::test_approve_refuses_when_the_transcript_cannot_be_read
- settings.json が読めないとき GDD の plugin は有効とみなす: plugins/spec-autopilot/tests/test_rollback.py::test_approve_refuses_an_active_gdd_marker_when_a_settings_file_cannot_be_read
- origin を含まない壊れた行は門を止めない: plugins/spec-autopilot/tests/test_autopilot.py::test_a_broken_row_without_origin_after_a_human_row_does_not_stop_the_gate
- origin を含む壊れた行は門を止める: plugins/spec-autopilot/tests/test_autopilot.py::test_a_broken_row_that_has_origin_still_stops_the_gate
- said は origin を含む壊れた行を数えて知らせる: plugins/spec-autopilot/tests/test_said.py::test_a_broken_line_with_origin_is_reported_with_its_count_and_the_rest_is_kept
- 実装役の記録が読めないとき handoff は断る: plugins/spec-autopilot/tests/test_overnight.py::test_handoff_refuses_an_unreadable_implementer_record
- 照合の起点より後の読めない相談役の記録で approve は断る: plugins/spec-autopilot/tests/test_advisor_approval.py::test_approve_by_advisor_refuses_when_a_later_record_has_an_unreadable_meta_json
- 照合の起点より前の読めない相談役の記録は読み飛ばす: plugins/spec-autopilot/tests/test_advisor_approval.py::test_approve_by_advisor_ignores_an_unreadable_meta_json_written_before_the_last_change

## 前提
- 目的に届く: この 5 ファイルの 12 か所は、深い入れ子の JSON を壊れた JSON と同じ扱いにする。残りの 3 か所（3 本目）は届かない（非目標）
- 運用: なし（コードの直しだけで、人や main が続けて行う作業は無い）
- 普通のやり方: 1 本目（PR 417）が transcript・runlog・watch で取った形と同じ
- 過去: #410 の 1 本目（PR 417）で stages.loads を足した。PR 417 の commit の「fix: #410」で Issue が閉じ、開き直した
- 前提: stages.loads は ValueError をそのまま上げ、それ以外の例外を元の型名を書いた ValueError に包む
  - path: plugins/spec-autopilot/scripts/stages.py:20-30
- 前提: 12 か所の受け口（呼び出し元を含む）は ValueError を受け、RecursionError と Exception を受けない
  - path: plugins/spec-autopilot/scripts/autopilot.py:146-150
  - path: plugins/spec-autopilot/scripts/autopilot.py:203-208
  - path: plugins/spec-autopilot/scripts/autopilot.py:1435-1438
  - path: plugins/spec-autopilot/scripts/said.py:32-36
  - path: plugins/spec-autopilot/scripts/overnight.py:117-120
  - path: plugins/spec-autopilot/scripts/overnight.py:385-388
  - path: plugins/spec-autopilot/scripts/overnight.py:390-392
  - path: plugins/spec-autopilot/scripts/advisor_approval.py:38
  - path: plugins/spec-autopilot/scripts/preflight.py:68-71
  - path: plugins/spec-autopilot/scripts/preflight.py:191-195
- 前提: stages は carry だけを import し、preflight を import しない（preflight が stages を import しても輪はできない）
  - path: plugins/spec-autopilot/tests/test_import_layers.py:70-75

## 作り方
5 ファイルの json.loads を stages.loads に替える（overnight.read_launch の `map(json.loads, lines)` は `map(stages.loads, lines)`）。said.py は先頭の import に `import stages` を足し、preflight.py は今の形（関数の中の import）にそろえて gdd_plugin_on と load の中で import する。読み手の受け口は変えない。autopilot.py の行数は増やさない（docs/adr/2026-12-10-json-recursion-410-2.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | prompt_record と session_transcript が stages.loads で読み、今の受け口が受ける | 全部 |
| R2 | human_said_at と collect が stages.loads で読み、今の except ValueError が受ける | 全部 |
| R3 | launches・read_launch・gh_json が stages.loads で読み、今の受け口が受ける | 全部 |
| R4 | advisor_approval.launches が stages.loads で読み、READ_ERRORS が受ける | 全部 |
| R5 | preflight の 2 か所が stages.loads で読み、今の受け口が受ける | 全部 |
| R6 | stages.loads は ValueError をそのまま上げ、成功した値はそのまま返す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 人の発言の記録を `'[' * 200000` にして prompt_record・session_transcript を呼ぶ | base は RecursionError、tip は {}・None |
| R2 | 手元で実物 | transcript に深い入れ子の行（origin を含む・含まない）を置き、human_said_at・collect を呼ぶ。approve と said.py の入口からも 1 回回す | base は RecursionError、tip は壊れた行と同じ（飛ばす・ValueError・数える）で、入口の出力も壊れた行と同じ |
| R3 | 手元で実物 | 一時の CLAUDE_CONFIG_DIR に深い入れ子の meta.json・transcript を置いて launches を呼ぶ。gh の出力を深い入れ子にして gh_json を呼ぶ。handoff の入口からも 1 回回す | base は RecursionError、tip は壊れた JSON と同じ値・RuntimeError で、handoff の出力も壊れた JSON と同じ |
| R4 | 手元で実物 | 相談役の meta.json・transcript を深い入れ子にし、起点の前と後で advisor_approval.launches を呼ぶ | base は RecursionError、tip は後なら ValueError、前なら読み飛ばす（壊れた JSON と同じ） |
| R5 | 手元で実物 | 深い入れ子の SSO のキャッシュと settings.json を置き、preflight.load・gdd_plugin_on を呼ぶ | base は RecursionError、tip は {}・True |
| R6 | 手元で実物 | 12 か所に壊れた JSON・object・object でない JSON を渡す | base と tip で返す値・例外が同じ |

- 目的の確かめ: R2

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
