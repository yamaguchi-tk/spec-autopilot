# dispatch の記録に実装役の model と effort を残す（#33）

- ADR: docs/adr/2026-12-10-dispatch-effort-33.md

## 目的
人の発言（順に）:「Issueを順次対応して」「直す中身が決まっているものはHITL不要で順次マージして良い」「次へ進む」。直す Issue は #33。

観測した事実: 既定の実装役の effort を low から high に変えた（#31）が、`overnight.py dispatch` が state.json の `dispatches[]` に書く行には、base・tasks・reqs・agent・at・session（試作なら prototype）しか残らない（plugins/spec-autopilot/scripts/overnight.py:335-337）。既定の agent の名前は変える前と同じ `autopilot-implementer` なので、後から state.json を読んでも、どの dispatch が effort low で、どれが high かを分けられない。今は、#33 のコメントのとおり、subagent の transcript の effort や git reflog で分けている（transcript と reflog は期限で消える）。

できあがったら、dispatch の行に、渡した agent の定義の model と effort が残り、既定を変えた前と後を state.json だけで分けられる。

## 要件
- R1: `overnight.py dispatch` は、state.json の `dispatches[]` に足す行に、渡した agent の定義の model と effort を `model`・`effort` のキーで書く（handoff が照らし合わせる定義の値と同じ）。
- R2: agent の定義のファイルが無い・読めない・UTF-8 として読めないとき、または定義の frontmatter に model・effort の行が無いとき、dispatch は今と同じく記録し、無い値は null にする（dispatch を断らない）。
- R3: dispatch の行のほかのキーと、dispatch・handoff・review の判定と出力は今と同じにする。例外は、定義のファイルが UTF-8 として読めないときの handoff で、今の traceback の代わりに、定義が読めないときと同じく「定義は None」で断る。

## 非目標
- runs.jsonl に effort の欄を足すこと（Issue の直し方の案は dispatch の記録だけ）
- runs.jsonl に予算と巡の数の欄を足すこと（docs/specs/2026-11-27-ladder-counted-by-script/spec.md の非目標と docs/adr/2026-11-25-implementer-default-high.md の Consequences は #33 に回したと書くが、#33 の本文とコメントは dispatch の記録だけを求め、runs.jsonl の欄は求めていない。要るなら別の Issue にする）
- 定義を読めない agent を dispatch が断ること（dispatch の判定を変えるので R3 の外）
- 今までの state.json の dispatch の行を書き直すこと
- 版数を上げること（ほかの直しと合わせて、版数だけの PR で上げる）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/overnight.py:318-344（cmd_dispatch）
  - メモ: 335 行目の dict に `defined(name)` の model と effort を足す。defined は同じファイルの 363 行目で、dispatch より後ろに定義されているが、呼ぶのは実行時なので並べ替えない
- 変える: plugins/spec-autopilot/scripts/overnight.py:363-370（defined）
  - メモ: 368 行目の `except OSError:` を `except (OSError, ValueError):` にする（UnicodeDecodeError は ValueError の子）
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:1107
  - メモ: dispatch の表（`"dispatch": cmd_dispatch`）
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:451
  - メモ: model_effort_errors が defined を呼ぶ。UTF-8 として読めない定義で、traceback の代わりに「定義は None」で断るようになる
- 別の実装: plugins/spec-autopilot/scripts/overnight.py:449-459
  - メモ: model_effort_errors（変えない）
- 同じ入力: dispatches、agent、model、effort
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_stats.py plugins/spec-autopilot/tests/test_overnight_equivalence.py plugins/spec-autopilot/tests/test_ladder.py plugins/spec-autopilot/tests/test_input_kinds.py plugins/spec-autopilot/tests/test_prototype_gate.py plugins/spec-autopilot/tests/test_carry.py plugins/spec-autopilot/tests/test_agent_gate.py plugins/spec-autopilot/tests/test_small_fixes.py -q -n auto

## 変えない挙動
- dispatch を打たずに起動した実装役は handoff が断る: plugins/spec-autopilot/tests/test_overnight.py::test_handoff_refuses_when_no_implementer_ran_after_the_dispatch
- agent の名前の無い dispatch は handoff が断る: plugins/spec-autopilot/tests/test_overnight.py::test_handoff_refuses_a_dispatch_without_an_agent_name

## 前提
- 目的に届く: 直した後の dispatch は、state.json だけで model と effort を分けられる。直す前の dispatch の行は分けられない（非目標）
- 運用: なし（コードの直しだけで、人や main が続けて行う作業は無い）
- 普通のやり方: 記録の行に、判断に使った値をそのまま残す（handoff は同じ defined の値で照らし合わせる。出典: plugins/spec-autopilot/scripts/overnight.py:449-459）
- 過去: #3（PR 3）で handoff が定義の model・effort と照らし合わせるようになった。#31 で既定の effort を high に変えた
- 前提: defined(name) は agent 定義の frontmatter の (model, effort) を返し、ファイルが無い・読めなければ (None, None) を返す。UTF-8 として読めないときは UnicodeDecodeError を上げる（この spec で (None, None) にそろえる）
  - path: plugins/spec-autopilot/scripts/overnight.py:363-370
- 前提: dispatches[] の行を読む側は、どれもキーを名指しで読み、知らないキーで落ちない
  - path: plugins/spec-autopilot/scripts/building.py:40
  - path: plugins/spec-autopilot/scripts/carry.py:61-70
  - path: plugins/spec-autopilot/scripts/stats.py:26
  - path: plugins/spec-autopilot/scripts/review_rules.py:154
  - path: plugins/spec-autopilot/hooks/agent_gate.py:105-112
  - path: plugins/spec-autopilot/scripts/autopilot.py:1349
  - path: plugins/spec-autopilot/scripts/overnight.py:523-538

## 作り方
cmd_dispatch が dispatches[] に足す dict に、`defined(name)` が返す model と effort を足す。defined は UTF-8 として読めない定義でも (None, None) を返すようにする（docs/adr/2026-12-10-dispatch-effort-33.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | dispatch の行に defined(name) の model と effort を足す | 全部 |
| R2 | defined が UTF-8 として読めないときも (None, None) を返すようにし、その値をそのまま null で書く | 全部 |
| R3 | ほかのキーと判定の道は変えない | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 承認した spec で `overnight.py dispatch` を回し、state.json の最後の dispatch の行を読む | model・effort が agents/autopilot-implementer.md の frontmatter の値と同じ |
| R2 | 手元で実物 | 同じプロセスで overnight の main を呼び、AGENTS を一時のディレクトリに向けて dispatch を回す（定義が無いとき・UTF-8 として読めないとき・frontmatter に effort の行が無いとき） | dispatch は rc=0 で記録し、無い値は null |
| R3 | 手元で実物 | 回帰テストを回し、dispatch の行のキーの集まりを直す前と比べる（試作の行も） | 回帰テストが通り、キーの差が model と effort だけ |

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
