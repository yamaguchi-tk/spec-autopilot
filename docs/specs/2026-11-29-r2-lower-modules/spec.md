# review_rules.py・stages.py・watch.py の複雑度が 20 を超える 3 本を 20 以下に下げる

- ADR: docs/adr/2026-11-29-r2-lower-modules.md

## 目的
人の発言:「結合度　凝集度　複雑さ 等々の必要なソフトウェアメトリクスを指標にして欲しい」「リファクタの spec」「承認する」「次の子へ進む」「次の子へ進む」「親の基準を緩める」「承認する」「入口として扱う」「承認する」「R2 を先に回す」「並列で進められるところは進めて」。親の spec（2026-11-28-metrics-refactor-goal）の R2・R5 のうち、review_rules.py・stages.py・watch.py の分を受け持つ。親の R2 は「循環的複雑度が 20 を超える関数は 0 本になり、変える前に 20 を超えていた関数で値が上がったものは無い」と決め、子 3 は複雑度の高い順に、早期 return・条件の塊の抽出・分岐の表で下げると決めた。

観測: main の f0c8ca4 で測ると、scripts の複雑度が 20 を超える関数は 16 本あり、review_rules.py の input_kinds（36）・stages.py の check（22）・watch.py の tick_one（23）の 3 本は、ほかのセッションの子が変えているファイル（autopilot.py・premises.py・overnight.py・ladder.py）の外にある。

できあがったら、3 本の複雑度は 20 以下になり、入力の表の読み取り・qa.md の段ごとの検査・見回り役の起こす判定と報告の文は変わらない。

## 要件
- R1: 測ったとき、review_rules.py の input_kinds・stages.py の check・watch.py の tick_one の循環的複雑度は 20 以下で、この 3 つのファイルに複雑度が 20 を超える関数は無い。
- R2: 測ったとき、指標の前後の比べ方で悪化が無く、「移しただけ」と出ず、review_rules.py の LCOM4 は 2 以下・stages.py の LCOM4 は 2 以下・watch.py の LCOM4 は 1 以下で、3 つのファイルの fan-out は今の値（2・1・5）以下、import の輪は 0 のままになる。
- R3: テストの全量が通り、テストの期待は変えない。input_kinds の (行, 問題, なしの行だけか)、check のエラーのリスト、tick_one の戻り値と、tick_one が呼ぶ report・save・wake の引数と順は、変える前と後で同じ入力に同じ値を返し、同じ例外を投げる。

## 非目標
- autopilot.py・premises.py・overnight.py・ladder.py の複雑度（ほかのセッションの子が同じファイルを変えるので、その子か後の子で扱う）
- 3 つのファイルの LCOM4 を今より下げること（親の R3 の対象は LCOM4 が 4 以上のモジュールで、この 3 つは当たらない）
- 関数の長さ（nloc）と引数の数（params）を目標にすること（親の作り方のとおり、複雑度を下げる抽出で一緒に下がる分だけ）
- 判定・文・順・CLI の出力・エラー文を変えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/review_rules.py:13-60（input_kinds）
- 変える: plugins/spec-autopilot/scripts/stages.py:354-397（check）
- 変える: plugins/spec-autopilot/scripts/watch.py:252-293（tick_one）
- 呼び出し元: plugins/spec-autopilot/scripts/review_rules.py:70
  - メモ: input_fail_errors が input_kinds を呼ぶ
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:68
  - メモ: dispatch・handoff の前提が input_kinds を呼ぶ。79・249 も。overnight.py は変えない
- 呼び出し元: plugins/spec-autopilot/scripts/deploy.py:357
  - メモ: deploy の検査が stages.check を呼ぶ
- 呼び出し元: plugins/spec-autopilot/scripts/watch.py:307
  - メモ: cmd_tick が tick_one を呼ぶ
- 新規: plugins/spec-autopilot/tests/test_lower_modules_equivalence.py
- 手本: plugins/spec-autopilot/scripts/stages.py:334（checked_in_review。check の 1 つの枝の判定を抜き出した小さい関数）
- 手本: plugins/spec-autopilot/tests/test_deploy_equivalence.py:290（変える前の実装が返した値と突き合わせる同値テスト）
- 同じ入力: inputs、qa.md、evidence、reviews、approved_at、sessions
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_input_kinds.py plugins/spec-autopilot/tests/test_stages.py plugins/spec-autopilot/tests/test_watch.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_merge_qa.py plugins/spec-autopilot/tests/test_deploy_failure.py plugins/spec-autopilot/tests/test_rollback.py plugins/spec-autopilot/tests/test_deploy_equivalence.py plugins/spec-autopilot/tests/test_import_layers.py -q -n auto
  - メモ: 3 つの関数を回すテストと import の層のテスト。全量は PR の CI が回す（CLAUDE.md:5）

## 変えない挙動
- テストの全量: plugins/spec-autopilot/tests/
- 入力の表の読み取り: plugins/spec-autopilot/tests/test_input_kinds.py
- 段ごとの証拠の検査: plugins/spec-autopilot/tests/test_stages.py
- 見回り役: plugins/spec-autopilot/tests/test_watch.py
- import の層と輪: plugins/spec-autopilot/tests/test_import_layers.py

## 前提
- 目的に届く: この子の後、scripts の複雑度が 20 を超える関数は 13 本残る（autopilot.py・premises.py・overnight.py・ladder.py の分）。親の R2 は、後の子が全部を受け持ったときに届く
- 運用: 指標は repo の外の測る道具（refactor-metrics の skill）で測る。評価役は、手元の道具で着手の commit と tip を比べる
- 普通のやり方: 複雑度は、早期 return・条件の塊の抽出・分岐の表への置き換えで下げる（親の spec の作り方の子 3）
  - メモ: 親の spec の作り方、この spec の ADR
- 過去: 前の R2 の子（deploy.py と transcript.py）は、中身を変えずに同じファイルの中の小さい関数と表に分け、変える前の実装が返した値と突き合わせる同値テストを足して確かめた
  - メモ: docs/specs/2026-11-29-r2-deploy/spec.md、docs/specs/2026-11-29-r2-transcript/spec.md
- 前提: input_kinds は、ファイルが無い・読めない・なしの 1 行・空・見出しの誤り・区切りの誤り・表の外の行で早期に返り、そのあと行ごとの欄の数・空の欄・今の結果を見る
  - path: plugins/spec-autopilot/scripts/review_rules.py:18-42（早期の return）、plugins/spec-autopilot/scripts/review_rules.py:43-60（行ごとの検査）
- 前提: stages.check は、要件ごとに段がデプロイ後か・unverified の承認・手元で実物の証拠・デプロイ後の証拠を順に見て、最初に当たったエラーを 1 つ足す
  - path: plugins/spec-autopilot/scripts/stages.py:364-397（要件ごとのループ）
- 前提: tick_one は、host の記録が無いとき・静かでないとき・起こす理由が無いとき・生きているときで早期に返り、そのあと mode・起こした回数・作業の場所で report か wake を選び、最後に save する
  - path: plugins/spec-autopilot/scripts/watch.py:257-264（記録が無い）、plugins/spec-autopilot/scripts/watch.py:265-275（静か・理由・生きている）、plugins/spec-autopilot/scripts/watch.py:276-293（起こすか報告するか）
- 前提: stages.py は carry のほかに scripts のモジュールを import せず、review_rules.py は deploy と stages だけ、watch.py は session・stages・state だけを import する
  - コマンド: `grep -nE "^(import|from) " plugins/spec-autopilot/scripts/stages.py plugins/spec-autopilot/scripts/review_rules.py plugins/spec-autopilot/scripts/watch.py` → stages.py は carry、review_rules.py は deploy・stages、watch.py は session・stages・state（ほかは標準ライブラリ）
- 前提: テストは 3 つのモジュールの関数を名前で差し替えていない
  - コマンド: `grep -rnE "setattr\((watch|stages|review_rules|rr)\b" plugins/spec-autopilot/tests/` → test_stages.py:600 の `stages.subprocess` の run の差し替えだけ
- 前提: test_watch.py には、作業の場所（cwd）が無いときの報告の枝を通すテストが無い
  - コマンド: `grep -nE "作業の場所|cwd" plugins/spec-autopilot/tests/test_watch.py` → 0 件
- 前提: 着手の前の値は、review_rules.py の fan-out 2・fan-in 2・LCOM4 2、stages.py の fan-out 1・fan-in 15・LCOM4 2、watch.py の fan-out 5・fan-in 0・LCOM4 1、input_kinds 36・check 22・tick_one 23
  - コマンド: `uv run -q --with lizard python <refactor-metrics の skill>/scripts/measure.py plugins/spec-autopilot/scripts --json` → 上の値。複雑度が 20 を超える関数は 16 本
- 前提: 抜き出した関数は元の関数から呼ばれるので、3 つのファイルの LCOM4 は上がらない
  - 未確認: 抜き出す前の repo の中では確かめられない。評価役が着手の commit と tip で測る

## 作り方
この spec の ADR のとおり、先に tests/test_lower_modules_equivalence.py に、変える前の実装が返した値（戻り値・例外・tick_one の report・save・wake の呼び出し）で固定した同値テストを、QA の方向性の R3 に挙げた 3 本の各枝（tick_one の作業の場所が無い枝と署名が変わる枝を含む）について足し、変える前の実装で通ることを確かめてから分ける（前の R2 の子の test_deploy_equivalence.py と同じ形）。中身（判定・文・順・戻り値・例外）を変えずに、条件の塊を同じファイルの中の小さい関数に抜き出す。早期 return は、抜き出した関数の中で、元の関数と同じ戻り値になるときだけ使う（元の関数の早期 return の位置と順は変えない）。input_kinds は、ファイルの読み取り・表の形（見出し・区切り・表の外の行）の検査・行ごとの検査を別の関数にし、行の lambda は関数にする。stages.check は、手元で実物の証拠の検査とデプロイ後の証拠の検査を別の関数にし、並んだ elif の条件と文を表（タプルの並び）にしてよい。tick_one は、host の記録が無いときの報告と、mode・起こした回数・作業の場所で report か wake を選ぶ後半を別の関数にする。抜き出した関数も複雑度は 20 以下にし、引数は 5 以下にする。新しいモジュールと新しい import は作らない（stages.py は多くのモジュールが import する下の層で、輪を作らない）。

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 着手の commit と tip で指標の道具を回し、3 つのファイルの関数の複雑度を読む | input_kinds・check・tick_one が 20 以下で、3 つのファイルに 20 を超える関数が 0 本 |
| R2 | 手元で実物 | 着手の commit を前、tip を後にして、指標の前後の比べ方を回す | 悪化 0、「移しただけ」と出ない、LCOM4 が review_rules.py 2 以下・stages.py 2 以下・watch.py 1 以下、fan-out が 2・1・5 以下、輪が 0 |
| R3 | 手元で実物 | 回帰テストを回す。着手の commit と tip の 3 つのファイルを並べて import し、同じ入力で戻り値と例外を突き合わせる。input_kinds は各枝（無い・読めない・なしの行・空・見出しの誤り・区切りの誤り・表の外の行・行が 1 つ・欄の数・空の欄・今の結果の誤り・fail の行が無い・エスケープした縦棒）、check は段ごとの各枝（デプロイ後で PR の前・unverified の承認の有無・park・証拠が無い・空・コマンドの行が無い・巡の tip でない・デプロイの記録が無い・デプロイの前・宣言が無い）、tick_one は report・save・wake を差し替えて呼び出しを記録し、各枝（記録が無い・静かでない・理由が無い・待ち・ほかが生きている・生きている・署名が変わった・上限・mode・回数の上限・場所が無い・起こす・起動の失敗）を通す。全量は PR の CI で回す | 回帰テストが通り、突き合わせた戻り値・例外・呼び出しが全部同じで、テストの差分に期待の変更が無く、マージの前に CI の全量が通る |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: refactor
- 親 spec: 2026-11-28-metrics-refactor-goal
- 親の要件: R2、R5
- 触らない: autopilot.py・premises.py・consent.py・rootcause.py・light.py・overnight.py・ladder.py、tests/test_import_layers.py・tests/test_autopilot.py（ほかのセッションの子が変えている）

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
