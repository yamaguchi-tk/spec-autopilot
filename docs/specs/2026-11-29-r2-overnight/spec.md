# overnight.py の cmd_await・launch_errors・cmd_handoff・impl_name・cmd_rolled_back の複雑度を 20 以下に下げる

- ADR: docs/adr/2026-11-29-r2-overnight.md

## 目的
人の発言:「結合度　凝集度　複雑さ 等々の必要なソフトウェアメトリクスを指標にして欲しい」「リファクタの spec」「並列で進められるところは進めて」。親の spec（2026-11-28-metrics-refactor-goal）の R2・R5 のうち、overnight.py の分を受け持つ。親の R2 は「循環的複雑度が 20 を超える関数は 0 本になり、変える前に 20 を超えていた関数で値が上がったものは無い」と決め、子 3 は複雑度の高い順に、早期 return・条件の塊の抽出・分岐の表で下げると決めた。前の子の deploy.py（PR 150）と transcript.py（PR 145）は終わった。

観測: main の f0c8ca4 で測ると、scripts の複雑度が 20 を超える関数は 15 本あり、overnight.py には cmd_await（41）・launch_errors（25）・cmd_handoff（25）・impl_name（24）・cmd_rolled_back（22）の 5 本がある。autopilot.py の 4 本は、別のセッションの子 2026-11-29-hidden-deps が同じファイルを変えるので、後の子で扱う。

できあがったら、overnight.py の 5 本の複雑度は 20 以下になり、待ちの結果と終了コード・実装役の起動の照合・handoff の判定・実装役の名前の選び方・戻しの記録と、それぞれのエラー文は変わらない。

## 要件
- R1: 測ったとき、overnight.py の cmd_await・launch_errors・cmd_handoff・impl_name・cmd_rolled_back の循環的複雑度は 20 以下で、overnight.py に複雑度が 20 を超える関数は無い。
- R2: 測ったとき、指標の前後の比べ方で悪化が無く、「移しただけ」と出ず、overnight.py の LCOM4 は今の値（3）以下、fan-out は今の値（10）以下、import の輪は 0 のままになる。
- R3: テストの全量が通り、テストの期待は変えない。5 本は、変える前と後で同じ入力（引数・spec・state.json・tasks.md・gh の答え・起動の記録）に同じ戻り値・同じ出力・同じ終了（sys.exit の文と out.refuse）を返し、同じファイル（state.json・awaits.jsonl）を書く。

## 非目標
- autopilot.py の lint・impact・check・evidence_problem の複雑度（別のセッションの子 2026-11-29-hidden-deps と同じファイルなので、その後の子で扱う）
- overnight.py の 5 本以外の関数と、ほかのファイルの複雑度（ほかの子で扱う）
- 関数の長さ（nloc）と引数の数（params）を目標にすること（親の作り方のとおり、複雑度を下げる抽出で一緒に下がる分だけ）
- 判定・文・順・CLI の出力・終了コード・エラー文を変えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/overnight.py:144-207（cmd_await）
- 変える: plugins/spec-autopilot/scripts/overnight.py:329-353（launch_errors）
- 変える: plugins/spec-autopilot/scripts/overnight.py:404-444（cmd_handoff）
- 変える: plugins/spec-autopilot/scripts/overnight.py:554-584（cmd_rolled_back）
- 変える: plugins/spec-autopilot/scripts/overnight.py:612-632（impl_name）
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:750
  - メモ: main の表が await・handoff・rolled-back を cmd_await・cmd_handoff・cmd_rolled_back に向ける
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:432
  - メモ: cmd_handoff が launch_errors を呼ぶ
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:234
  - メモ: cmd_dispatch が impl_name を呼ぶ。648 の cmd_agent も
- 手本: plugins/spec-autopilot/scripts/overnight.py:356（after_close_errors。cmd_handoff から判定の塊を抜き出した小さい関数）
- 同じ入力: dispatches、handoffs、merges、qa_runs、rolled_back、parked、fails、raises、awaits.jsonl、自走の範囲、モデル
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_rollback.py plugins/spec-autopilot/tests/test_input_kinds.py plugins/spec-autopilot/tests/test_carry.py plugins/spec-autopilot/tests/test_agent_gate.py plugins/spec-autopilot/tests/test_prototype_gate.py plugins/spec-autopilot/tests/test_ladder.py plugins/spec-autopilot/tests/test_goal.py plugins/spec-autopilot/tests/test_deploy_failure.py plugins/spec-autopilot/tests/test_merge_qa.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_watch.py plugins/spec-autopilot/tests/test_stages.py plugins/spec-autopilot/tests/test_import_layers.py -q -n auto
  - メモ: overnight を参照するテスト（test_autopilot.py は別のセッションが変えているので、全量は PR の CI が回す。CLAUDE.md:5）

## 変えない挙動
- テストの全量: plugins/spec-autopilot/tests/
- 待ち・handoff・dispatch・park の出力と判定: plugins/spec-autopilot/tests/test_overnight.py
- 戻しの記録: plugins/spec-autopilot/tests/test_rollback.py
- 実装役の段: plugins/spec-autopilot/tests/test_ladder.py

## 前提
- 目的に届く: この子の後、scripts の複雑度が 20 を超える関数は 10 本残る（autopilot.py の 4 本と、ほかのファイルの 6 本）。親の R2 は、後の子が全部を受け持ったときに届く
- 運用: 指標は repo の外の測る道具（refactor-metrics の skill）で測る。評価役は、手元の道具で着手の commit と tip を比べる
- 普通のやり方: 複雑度は、早期 return・条件の塊の抽出・分岐の表（dict）への置き換えで下げる（親の spec の作り方の子 3）
  - メモ: 親の spec の作り方、この spec の ADR
- 過去: R2 の子の deploy.py と transcript.py は、変える前の実装の値をテストに写すか、着手の commit と tip の実装を並べて import して、同じ入力で戻り値と例外を突き合わせて確かめた
  - メモ: plugins/spec-autopilot/tests/test_deploy_equivalence.py（変える前の値と突き合わせるテスト）
- 前提: cmd_await は、引数と spec の検査で sys.exit・out.refuse してから、待ちのファイルを書き、gh を繰り返し読むループで結果を決め、finally で awaits.jsonl に 1 行足して待ちのファイルを消し、結果から終了コードを返す
  - path: plugins/spec-autopilot/scripts/overnight.py:145-166（検査）、plugins/spec-autopilot/scripts/overnight.py:171-192（ループ）、plugins/spec-autopilot/scripts/overnight.py:193-207（記録と終了コード）
- 前提: launch_errors と impl_name は、早く返す枝（名前が無い・セッションが分からない・起動の記録が無い、tasks.md に無い・park を言う・渡すものが無い）を持ち、その順で返す。抜き出すときも返す順を変えない
  - path: plugins/spec-autopilot/scripts/overnight.py:336-344（launch_errors の早く返す枝）、plugins/spec-autopilot/scripts/overnight.py:617-632（impl_name の枝）
- 前提: cmd_handoff は、最後の dispatch が開いている・閉じて HEAD が同じ・閉じて HEAD が違う、の 3 つの形で確かめる中身を分ける
  - path: plugins/spec-autopilot/scripts/overnight.py:419-433（3 つの形）
- 前提: overnight.py の 5 本は、テストの中でモジュールの名前を差し替えて（monkeypatch して）呼ばれていない。テストは subprocess で overnight.py を打ち、gh は PATH に置いた偽物で答える
  - コマンド: `grep -rnE "setattr\((overnight|ov)\b" plugins/spec-autopilot/tests/` → 0 件
  - path: plugins/spec-autopilot/tests/test_overnight.py:62（偽の gh を PATH の先頭に置く）
- 前提: 着手の前の値は、overnight.py の fan-out 10・fan-in 1・LCOM4 3、cmd_await 41・launch_errors 25・cmd_handoff 25・impl_name 24・cmd_rolled_back 22
  - コマンド: `uv run -q --with lizard python <refactor-metrics の skill>/scripts/measure.py plugins/spec-autopilot/scripts --json` → overnight.py は fan_out 10・fan_in 1・lcom4 3、20 を超える関数は scripts 全体で 15 本
- 前提: 抜き出した関数は元の関数から呼ばれるので、overnight.py の LCOM4 は上がらない
  - 未確認: 抜き出す前の repo の中では確かめられない。評価役が着手の commit と tip で測る

## 作り方
この spec の ADR のとおり、中身（判定・文・順・戻り値・例外）を変えずに、条件の塊を overnight.py の中の小さい関数に抜き出し、結果から終了コード・文を引く分岐を表（dict）にする。早期 return は、抜き出した関数の中で、元の関数と同じ戻り値・終了になるときだけ使う（元の関数の返す位置と順は変えない）。cmd_await は、引数と spec の検査（待つ sha と workflow を決める部分）、gh を読むループの 1 巡の判定、awaits.jsonl への記録を別の関数にする。launch_errors は、早く返す枝と、model・effort の照合を別の関数にする。cmd_handoff は、開いている dispatch の確かめ（commit の増分と起動の照合）と、どの形でも見る確かめ（入力・commit していないコード・[x]）を別の関数にする。impl_name は、Fable で試した要件を数える部分を別の関数にする。cmd_rolled_back は、宣言と証拠の検査と、証拠が新しいかの検査を別の関数にする。抜き出した関数も複雑度は 20 以下にし、引数は 5 以下にする。新しいモジュールは作らない。

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 着手の commit と tip で指標の道具を回し、overnight.py の関数の複雑度を読む | 5 本が 20 以下で、overnight.py に 20 を超える関数が 0 本 |
| R2 | 手元で実物 | 着手の commit を前、tip を後にして、指標の前後の比べ方を回す | 悪化 0、「移しただけ」と出ない、overnight.py の LCOM4 が 3 以下、fan-out が 10 以下、輪が 0 |
| R3 | 手元で実物 | 回帰テストを回す。着手の commit と tip の overnight.py を並べて import し、テストの fixture と同じ形の spec・state.json・tasks.md・起動の記録と、差し替えた gh・時刻の答えで 5 本を回して（gh は実物を打たず差し替える）、戻り値・標準出力・SystemExit の値・書いたファイルと、gh に渡した引数の列と回数を突き合わせる。筋書きには、cmd_await の各枝（相対パス・building でない・--pr が無い・deploy のマージ無し・--workflow・spec の変更・workflow 無し・success・failure・flake・timeout・not_required・error）、launch_errors の各枝（名前無し・セッション不明・起動無し・別の段・読めない記録・model 違い・effort 違い・合う）、cmd_handoff の 3 つの形と各エラー、impl_name の各枝（tasks.md に無い・park を言う・全部積んだ・Fable で試した要件・渡す）、cmd_rolled_back の各枝（building でない・空の reason・spec の変更・revert の宣言・証拠に行が無い・古い証拠・記録済み・記録する）を入れる。全量は PR の CI で回す | 回帰テストが通り、突き合わせた値（gh の呼び出しの列と回数を含む）が全部同じで、テストの差分に期待の変更が無く、マージの前に CI の全量が通る |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: refactor
- 親 spec: 2026-11-28-metrics-refactor-goal
- 親の要件: R2、R5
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
