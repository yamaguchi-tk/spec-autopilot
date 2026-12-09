# dispatch の記録に実装役の model と effort を残す（#33）

- ADR: docs/adr/2026-12-10-dispatch-effort-33.md

## 目的
人の発言（順に）:「Issueを順次対応して」「直す中身が決まっているものはHITL不要で順次マージして良い」「次へ進む」。直す Issue は #33。

観測した事実: 既定の実装役の effort を low から high に変えた（#31）が、`overnight.py dispatch` が state.json の `dispatches[]` に書く行には、base・tasks・reqs・agent・at・session（試作なら prototype）しか残らない（plugins/spec-autopilot/scripts/overnight.py:335-337）。既定の agent の名前は変える前と同じ `autopilot-implementer` なので、後から state.json を読んでも、どの dispatch が effort low で、どれが high かを分けられない。今は、#33 のコメントのとおり、subagent の transcript の effort や git reflog で分けている（transcript と reflog は期限で消える）。

できあがったら、dispatch の行に、渡した agent の定義の model と effort が残り、既定を変えた前と後を state.json だけで分けられる。

## 要件
- R1: `overnight.py dispatch` は、state.json の `dispatches[]` に足す行に、渡した agent の定義の model と effort を `model`・`effort` のキーで書く（handoff が照らし合わせる定義の値と同じ）。
- R2: agent の定義が読めないとき、dispatch は今と同じく記録し、`model`・`effort` は null にする（dispatch を断らない）。
- R3: dispatch の行のほかのキーと、dispatch・handoff・review の判定と出力は今と同じにする。

## 非目標
- runs.jsonl に effort の欄を足すこと（Issue の直し方の案は dispatch の記録だけ）
- 今までの state.json の dispatch の行を書き直すこと
- 版数を上げること（ほかの直しと合わせて、版数だけの PR で上げる）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/overnight.py:318-344（cmd_dispatch）
  - メモ: 335 行目の dict に `defined(name)` の model と effort を足す。defined は同じファイルの 363 行目で、dispatch より後ろに定義されているが、呼ぶのは実行時なので並べ替えない
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:1107
  - メモ: dispatch の表（`"dispatch": cmd_dispatch`）。cmd_dispatch が呼ぶ defined は同じファイルの 363-370（変えない）
- 別の実装: plugins/spec-autopilot/scripts/overnight.py:449-459
  - メモ: model_effort_errors が同じ defined(name) を読む（変えない）
- 同じ入力: dispatches、agent、model、effort
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_stats.py -q -n auto

## 変えない挙動
- dispatch を打たずに起動した実装役は handoff が断る: plugins/spec-autopilot/tests/test_overnight.py::test_handoff_refuses_when_no_implementer_ran_after_the_dispatch
- agent の名前の無い dispatch は handoff が断る: plugins/spec-autopilot/tests/test_overnight.py::test_handoff_refuses_a_dispatch_without_an_agent_name

## 前提
- 目的に届く: 直した後の dispatch は、state.json だけで model と effort を分けられる。直す前の dispatch の行は分けられない（非目標）
- 運用: なし（コードの直しだけで、人や main が続けて行う作業は無い）
- 普通のやり方: 記録の行に、判断に使った値をそのまま残す（handoff は同じ defined の値で照らし合わせる。出典: plugins/spec-autopilot/scripts/overnight.py:449-459）
- 過去: #3（PR 3）で handoff が定義の model・effort と照らし合わせるようになった。#31 で既定の effort を high に変えた
- 前提: defined(name) は agent 定義の frontmatter の (model, effort) を返し、読めなければ (None, None) を返す
  - path: plugins/spec-autopilot/scripts/overnight.py:363-370
- 前提: dispatches[] の行を読む側は、どれもキーを名指しで読み、知らないキーで落ちない
  - path: plugins/spec-autopilot/scripts/building.py:40
  - path: plugins/spec-autopilot/scripts/carry.py:61-70
  - path: plugins/spec-autopilot/scripts/stats.py:26
  - path: plugins/spec-autopilot/scripts/review_rules.py:154

## 作り方
cmd_dispatch が dispatches[] に足す dict に、`defined(name)` が返す model と effort を足す（docs/adr/2026-12-10-dispatch-effort-33.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | dispatch の行に defined(name) の model と effort を足す | 全部 |
| R2 | defined は読めなければ (None, None) を返すので、そのまま null で書く | 全部 |
| R3 | ほかのキーと判定の道は変えない | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 承認した spec で `overnight.py dispatch` を回し、state.json の最後の dispatch の行を読む | model・effort が agents/autopilot-implementer.md の frontmatter の値と同じ |
| R2 | 手元で実物 | 定義の無い agent の名前で dispatch の行を作る道（AGENTS を一時の空のディレクトリに向ける）で dispatch を回す | dispatch は rc=0 で記録し、model・effort は null |
| R3 | 手元で実物 | 回帰テストを回し、dispatch の行のほかのキーを直す前と比べる | 回帰テストが通り、ほかのキーが同じ |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: feature
- 想定する脅威: 事故だけ（記録の欠け）。敵対的に作った agent 定義は対象にしない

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
