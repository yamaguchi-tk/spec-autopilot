# state.json を直に読む 2 か所も、load_state で読む（#413 の 2 本目）

- ADR: docs/adr/2026-12-10-load-state-direct-413.md

## 目的
人の発言（順に）:「Issueを順次対応して」「直す中身が決まっているものはHITL不要で順次マージして良い」「次へ進む」。直す Issue は #413 の残り（1 本目の PR 415 が非目標にした 2 か所）。

観測した事実: PR 415 の後も、hooks/agent_gate.py の problem と scripts/consent.py の record は state.json を json.loads で直に読む。今の main で、state.json が `[1]`・`null`・`"x"` のとき、problem は AttributeError を関数の外へ出し（実装役の起動の門の理由は「判定の途中で例外が出た（AttributeError: …）」）、record は「state.json が読めない（AttributeError）ので、承認の中身の記録は残さない」を返す。深い入れ子の state.json では、problem は「state.json が読めない（RecursionError）」を返し、record は RecursionError の traceback を出す。

できあがったら、state.json を読む箇所はすべて load_state を通り、object でない state.json は壊れた JSON と同じ「読めない」の扱いになる。#413 を閉じる。

## 要件
- R1: 実装役の起動の対象の spec の state.json が `[1]`・`null`・`"x"` のとき、hooks/agent_gate.py は deny し、理由は `<spec のディレクトリ> の state.json が読めない（ValueError）` を含み、`判定の途中で例外が出た` を含まない。
- R2: 実装役の起動の対象が 2 つの spec で、1 つ目の state.json が `[1]`・`null`・`"x"` で、2 つ目が dispatch 済みで通せるとき、hooks/agent_gate.py は通す（1 つ目が壊れた JSON のときと同じ）。
- R3: consent.record は、spec の state.json が `[1]`・`null`・`"x"` のとき `state.json が読めない（ValueError）ので、承認の中身の記録は残さない` を返し、深い入れ子のとき `state.json が読めない（RecursionError）ので、承認の中身の記録は残さない` を返す（traceback にしない）。state.json は書き換えない。
- R4: object・壊れた JSON・非 UTF-8・深い入れ子・無いファイルの state.json のときの、hooks/agent_gate.py の実装役と評価役の起動の出力は今と同じ。consent.record の出力は、object・壊れた JSON・非 UTF-8・無いファイルで今と同じ。
- R5: hooks/agent_gate.py と scripts/consent.py に、state.json を json.loads で直に読む行が無い。

## 非目標
- CLI（lint・status・check・done・approve など）で、読めない state.json を traceback でなく 1 行で知らせること（Issue #413 に無く、state.enter の「やらないこと」を変える別の設計）
- この 2 か所のほかの受け口の `except` から AttributeError を外すこと（AttributeError は object の中の値の形からも出うる。record の受け口は、load_state が object を約束した後は try の中から AttributeError が出ないので外す）
- 版数を上げること（ほかの直しと合わせて、版数だけの PR で上げる）

## 影響範囲
- 変える: plugins/spec-autopilot/hooks/agent_gate.py:96-113（problem）
  - メモ: json.loads の直読みを autopilot.load_state（120・135 行と同じ呼び方）に替え、受け口は except Exception のまま、型名を state.why(e) で出す（深い入れ子は今と同じ RecursionError）
- 変える: plugins/spec-autopilot/scripts/consent.py:109-130（record）
  - メモ: flock の中の json.loads の直読みを load_state に替え、受け口を (OSError, ValueError) にして型名を why で出す（state から import する）
- 呼び出し元: plugins/spec-autopilot/hooks/agent_gate.py:168
  - メモ: decide が名指しした spec ごとに problem を呼び、1 つでも None なら通す
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:986
  - メモ: lint が通ったときに record を呼ぶ。lint は先に load_state を読むので、object でない state.json では record に届く前に止まる（record に届くのは、lint の後に state.json が変わったとき）
- 別の実装: plugins/spec-autopilot/scripts/state.py:58-73
  - メモ: load_state と why（#413 の 1 本目で object の確かめを足した）
- 同じ入力: state.json
- 手本: plugins/spec-autopilot/scripts/stats.py:51-57
  - メモ: 1 本目で json.loads の直読みを state.load_state に替えた形
- 手本: plugins/spec-autopilot/tests/test_load_state_object_413.py:115-125
  - メモ: 3 形の state.json で agent_gate に実装役の起動の入力を渡すテスト
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_agent_gate.py plugins/spec-autopilot/tests/test_consent.py plugins/spec-autopilot/tests/test_consent_adr.py plugins/spec-autopilot/tests/test_load_state_object_413.py plugins/spec-autopilot/tests/test_import_layers.py -q -n auto

## 変えない挙動
- 壊れた JSON の state.json の spec では、実装役の起動を deny し、理由に state.json を含む: plugins/spec-autopilot/tests/test_agent_gate.py::test_gate_denies_when_state_json_is_broken
- 読めない state.json の spec でも、評価役の起動は通し、何も記録しない: plugins/spec-autopilot/tests/test_agent_gate.py::test_reviewer_launch_with_an_unreadable_state_json_still_passes_and_records_nothing
- object でない state.json の spec では、実装役の起動を deny する: plugins/spec-autopilot/tests/test_load_state_object_413.py::test_agent_gate_denies_an_implementer_whose_spec_has_a_state_json_that_is_not_an_object
- 壊れた承認の記録は脇に残して置き換え、門は開けない: plugins/spec-autopilot/tests/test_consent.py::test_a_broken_record_is_kept_aside_and_replaced_and_does_not_open_the_gate

## 前提
- 目的に届く: 2 か所を load_state で読めば、scripts・hooks で state.json を読む箇所はすべて load_state を通る。CLI の traceback は残る（非目標）
- 運用: なし（コードの直しだけで、人や main が続けて行う作業は無い）
- 普通のやり方: #413 の 1 本目（PR 415）の stats.line と同じく、読み込みを load_state にそろえ、型名を state.why で出す
- 過去: #413 の 1 本目（PR 415）が load_state に object の確かめを足し、この 2 か所を大きさの都合で 2 本目に回した（PR 415 の本文と spec の非目標）
- 前提: problem は state.json を json.loads で直に読み、`s.get` は try の外にある
  - path: plugins/spec-autopilot/hooks/agent_gate.py:96-102
  - コマンド: `今の main で agent_gate.problem に 3 形の state.json を渡す` → 3 形とも AttributeError を上げる。深い入れ子は「<d> の state.json が読めない（RecursionError）」を返す
- 前提: main は decide の例外を Exception で受け、「判定の途中で例外が出た（型名: 文）」で deny する
  - path: plugins/spec-autopilot/hooks/agent_gate.py:176-179
- 前提: record は flock の中で state.json を json.loads で直に読み、(OSError, ValueError, AttributeError) を受ける
  - path: plugins/spec-autopilot/scripts/consent.py:124-130
  - コマンド: `今の main で consent.record に 3 形と深い入れ子の state.json を渡す` → 3 形は「state.json が読めない（AttributeError）ので、承認の中身の記録は残さない」、深い入れ子は RecursionError を上げる
- 前提: why は load_state が包んだ例外の元の型名を返す
  - path: plugins/spec-autopilot/scripts/state.py:71-73
- 前提: agent_gate は autopilot と state を import している
  - path: plugins/spec-autopilot/hooks/agent_gate.py:21-24

## 作り方
problem と record の json.loads の直読みを load_state に替え、受け口の型名を why で出す（docs/adr/2026-12-10-load-state-direct-413.md）。problem の `s.get` は、load_state が object を約束するので try の外のままでよい。起動の対象の spec は、今と同じく decide が prompt に名指しされたディレクトリから引き、spec ごとに problem を呼ぶ（R2 の 2 つの spec は prompt に 2 つ名指しした形）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | problem が load_state の ValueError を受けて「state.json が読めない（ValueError）」を返す | 全部 |
| R2 | problem が例外を外へ出さず理由を返すので、decide が次の spec を確かめる | 全部 |
| R3 | record が load_state の ValueError を受け、why の型名を出す | 全部 |
| R4 | 受け口の型名を why で出すので、深い入れ子は今の RecursionError のまま | 全部 |
| R5 | 2 か所の json.loads を load_state に替える | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の repo で dispatch 済みの building の spec の state.json を 3 形にし、hooks/agent_gate.py に実装役の起動の入力を渡す | base は「判定の途中で例外が出た（AttributeError」、tip は「<dir> の state.json が読めない（ValueError）」で、どちらも deny |
| R2 | 手元で実物 | prompt に 2 つの spec を名指しし、1 つ目を 3 形、2 つ目を dispatch 済みにして hooks/agent_gate.py に渡す。1 つ目が壊れた JSON のときも回す | base は 3 形で deny・壊れた JSON で通す、tip はどれも通す |
| R3 | 手元で実物 | consent.record に 3 形と深い入れ子の state.json の spec を渡す | tip は 3 形で（ValueError）、深い入れ子で（RecursionError）の 1 行を返し、state.json は変わらない。base は 3 形で（AttributeError）、深い入れ子で traceback |
| R4 | 手元で実物 | object・壊れた JSON・非 UTF-8・深い入れ子・無いファイルで、R1 の入口と評価役の起動、consent.record を base と tip で回す | 出力が base と tip で同じ（consent.record の深い入れ子は R3 のとおり） |
| R5 | 手元で実物 | tip の 2 ファイルで、state.json を json.loads で読む行を git grep で数える | tip で 0 件（base は 2 件） |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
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
