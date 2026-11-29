# overnight.py の複雑度の合計を、PR 157 の前の値以下に戻す

- ADR: docs/adr/2026-11-29-r2-overnight-total.md

## 目的
人の発言:「lowも修正して」。前の子（2026-11-29-r2-overnight、PR 157）は、overnight.py の複雑度が 20 を超える 5 本を 20 以下にした。ただし、分岐を新しい関数へ移した分と、関数が 1 本増えるごとの +1 で、複雑度の合計は増えた。評価役はこれを low として残した。この spec は、その low を直す。

観測: <refactor-metrics の skill> が使う lizard で測ると、overnight.py の全関数の循環的複雑度の合計は、PR 157 の前（88b9997）が 342、今（0011b9c）が 360 で、18 増えた。今の overnight.py には、`s.get("<キー>") or []` の形（記録が無いか空なら空のリストを使う）が 20 か所余りあり、それぞれ `or` の 1 つが分岐として数えられている。

できあがったら、overnight.py の複雑度の合計は PR 157 の前以下になり、どの関数も 20 以下のままで、挙動は変わらない。

## 要件
- R1: 測ったとき、overnight.py の全関数の循環的複雑度の合計は 342 以下で、overnight.py に複雑度が 20 を超える関数は無い。
- R2: 測ったとき、今の tip（0011b9c）と比べた指標の前後の比べ方で悪化が無く、「移しただけ」と出ず、overnight.py の LCOM4 は 3 以下、fan-out は 10 以下、import の輪は 0 のままになる。
- R3: テストの全量が通り、テストの期待は変えない。PR 157 で足した同値テスト（tests/test_overnight_equivalence.py）と、その期待値の JSON は変えずに通る。

## 非目標
- overnight.py 以外のファイルの複雑度
- 判定・文・順・CLI の出力・終了コード・エラー文を変えること
- 関数の長さ（nloc）を目標にすること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/overnight.py（全体）
  - メモ: `s.get("<キー>") or []`・`or {}` の形の 20 か所余り（63・146・467-482・522・596-603・656-663・679-681・698-699・714・732-754）と、PR 157 で抜き出した関数
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:838
  - メモ: main の表が各コマンドを cmd_* に向ける。関数の名前と引数は変えないので、呼び出し元は変わらない
- 手本: plugins/spec-autopilot/scripts/overnight.py:691（model_section。spec の節を読む 1 行の小さい関数）
- 同じ入力: dispatches、handoffs、merges、qa_runs、rolled_back、parked、fails、raises、reviews
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_overnight_equivalence.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_rollback.py plugins/spec-autopilot/tests/test_input_kinds.py plugins/spec-autopilot/tests/test_carry.py plugins/spec-autopilot/tests/test_agent_gate.py plugins/spec-autopilot/tests/test_prototype_gate.py plugins/spec-autopilot/tests/test_ladder.py plugins/spec-autopilot/tests/test_goal.py plugins/spec-autopilot/tests/test_deploy_failure.py plugins/spec-autopilot/tests/test_merge_qa.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_watch.py plugins/spec-autopilot/tests/test_stages.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_light.py -q -n auto
  - メモ: overnight を参照するテスト。全量は PR の CI が回す（CLAUDE.md:5）

## 変えない挙動
- テストの全量: plugins/spec-autopilot/tests/
- 5 本の戻り値・出力・書いたファイル・gh の呼び出し: plugins/spec-autopilot/tests/test_overnight_equivalence.py
- 待ち・handoff・dispatch・park の出力と判定: plugins/spec-autopilot/tests/test_overnight.py

## 前提
- 目的に届く: 合計が 342 以下に戻れば、PR 157 の low（合計が増えた）は無くなる。scripts のほかのファイルの合計は、この spec では扱わない
- 運用: 指標は repo の外の測る道具（refactor-metrics の skill）で測る。合計は、その道具が使う lizard で overnight.py の全関数の値を足して出す
- 普通のやり方: 同じ形の既定値の読み方は、1 つの小さい関数にまとめる（重複を減らす）
  - メモ: plugins/spec-autopilot/scripts/overnight.py:691 の model_section（spec の節を読む同じ式を 1 行の関数にまとめた手本）
- 過去: PR 157 は、5 本から条件の塊を 16 本の関数に抜き出し、1 本ごとの複雑度は下げたが、合計は 342 から 360 に増えた
  - メモ: PR 157 の本文の「直していない low」（評価役の報告。qa.md には書いていない）
- 前提: 今の overnight.py の複雑度の合計は 360、PR 157 の前は 342、最大は after_close_errors の 19
  - コマンド: `uv run -q --with lizard python -c "import lizard; fs = lizard.analyze_file('<commit の overnight.py の写し>').function_list; print(len(fs), sum(f.cyclomatic_complexity for f in fs))"` → 88b9997 は 38 関数・合計 342（最大 41）、0011b9c は 54 関数・合計 360（最大 19）
- 前提: overnight.py には、state の記録が無いか空なら空のリスト（か空の dict）を使う `or []`・`or {}` の形が 23 行ある
  - コマンド: `grep -c "or \[\]\|or {}" plugins/spec-autopilot/scripts/overnight.py` → 23
- 前提: `s.get(k) or []` は、値が None・空のリスト・0・空の文字列のどれでも空のリストを返す。小さい関数にまとめても、同じ式を 1 か所で評価するだけなので、戻り値は変わらない
  - path: plugins/spec-autopilot/scripts/overnight.py:146（deploy_target の merges）
- 前提: 着手の前の値は、overnight.py の fan-out 10・fan-in 1・LCOM4 3
  - コマンド: `uv run -q --with lizard python <refactor-metrics の skill>/scripts/measure.py plugins/spec-autopilot/scripts --json` → overnight.py は fan_out 10・fan_in 1・lcom4 3

## 作り方
この spec の ADR のとおり、`s.get("<キー>") or []`（と `or {}`）の形を、overnight.py の中の 1 つの小さい関数（キーと既定値を受けて同じ式を返す）にまとめて、各所から呼ぶ。足りなければ、PR 157 で抜き出した関数のうち、同じ式の重複を同じ関数で読む形にする。関数を元の関数に戻す（インラインにする）ことは、元の関数の複雑度が上がり、前後の比べ方で悪化に数えられうるので、道具で悪化が出ないときだけ使う。判定・文・順・戻り値・例外は変えない。新しいモジュールは作らない。

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 着手の commit と tip の overnight.py を lizard で測り、全関数の複雑度を足す。指標の道具で 20 を超える関数を読む | 合計が 342 以下で、overnight.py に 20 を超える関数が 0 本 |
| R2 | 手元で実物 | 着手の commit を前、tip を後にして、指標の前後の比べ方を回す | 悪化 0、「移しただけ」と出ない、overnight.py の LCOM4 が 3 以下、fan-out が 10 以下、輪が 0 |
| R3 | 手元で実物 | 回帰テストを回し、テストの差分を読む。着手の commit と tip の overnight.py を並べて import し、まとめた式の各所を通る入力（キーが無い・None・空のリスト・値がある）で戻り値と例外を突き合わせる。全量は PR の CI で回す | 回帰テストと同値テストが通り、既存のテストと同値テストの期待値の JSON に差分が無く、突き合わせた値が全部同じで、マージの前に CI の全量が通る |

- 目的の確かめ: R1

## 制約
- 予算: 45 分
- 大きさ: M
- playbook: refactor
- 手戻り元: 2026-11-29-r2-overnight
- 触らない: scripts の autopilot.py・premises.py・consent.py・rootcause.py・light.py・ladder.py・review_rules.py・stages.py・watch.py と tests/test_import_layers.py・tests/test_autopilot.py（別のセッションの子が変えている）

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
- 合意した要件を満たす方法が無いと分かったとき（park に積む。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
- 指標の前後の比べ方で悪化が出て、直すと別の指標が悪化するとき（その要件を park に積み、朝の報告に書く）
