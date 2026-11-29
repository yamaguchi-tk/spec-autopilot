# deploy.py の production・scope_lint・scope_errors の複雑度を 20 以下に下げる

- ADR: docs/adr/2026-11-29-r2-deploy.md

## 目的
人の発言:「結合度　凝集度　複雑さ 等々の必要なソフトウェアメトリクスを指標にして欲しい」「リファクタの spec」「承認する」「次の子へ進む」「次の子へ進む」「親の基準を緩める」「承認する」「入口として扱う」「承認する」「R2 を先に回す」。親の spec（2026-11-28-metrics-refactor-goal）の R2・R5 のうち、deploy.py の分を受け持つ。親の R2 は「循環的複雑度が 20 を超える関数は 0 本になり、変える前に 20 を超えていた関数で値が上がったものは無い」と決め、子 3 は複雑度の高い順に、早期 return・条件の塊の抽出・分岐の表で下げ、M に収まらなければ autopilot.py とほかのファイルに分けると決めた。

観測: main の 70a9254 で測ると、scripts の複雑度が 20 を超える関数は 19 本あり、deploy.py には production（51）・scope_lint（39）・scope_errors（25）の 3 本がある。autopilot.py の 4 本は、止まっている子 2026-11-29-hidden-deps が同じファイルを変えるので、後の子で扱う。

できあがったら、deploy.py の 3 本の複雑度は 20 以下になり、本番の状態の判定・自走の範囲の検査・完了条件の出力とエラー文は変わらない。

## 要件
- R1: 測ったとき、deploy.py の production・scope_lint・scope_errors の循環的複雑度は 20 以下で、deploy.py に複雑度が 20 を超える関数は無い。
- R2: 測ったとき、指標の前後の比べ方で悪化が無く、「移しただけ」と出ず、deploy.py の LCOM4 は今の値（5）以下、import の輪は 0 のままになる。
- R3: テストの全量が通り、テストの期待は変えない。production の戻り値、scope_lint の (errors, warnings)、scope_errors の戻り値は、変える前と後で同じ入力に同じ値を返す。

## 非目標
- autopilot.py の lint・impact・check・evidence_problem の複雑度（止まっている子 2026-11-29-hidden-deps と同じファイルなので、その後の子で扱う）
- deploy.py 以外のファイルの複雑度（後の子で扱う）
- deploy.py の LCOM4 を 2 以下にすること（親の R3 の子で扱う）
- 関数の長さ（nloc）と引数の数（params）を目標にすること（親の作り方のとおり、複雑度を下げる抽出で一緒に下がる分だけ）
- 判定・文・順・CLI の出力・エラー文を変えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/deploy.py:103-143（scope_lint）
- 変える: plugins/spec-autopilot/scripts/deploy.py:173-205（scope_errors）
- 変える: plugins/spec-autopilot/scripts/deploy.py:322-376（production）
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:542
  - メモ: lint が scope_lint を呼ぶ
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:648
  - メモ: check が scope_errors を呼ぶ
- 呼び出し元: plugins/spec-autopilot/scripts/deploy.py:382
  - メモ: production_label と production_errors（395）が production を呼ぶ
- 手本: plugins/spec-autopilot/scripts/deploy.py:379（production_label。production の値から表示を導く小さい関数。deploy.py に表〔dict〕で分岐する手本は無い）
- 同じ入力: merges、awaits、rolled_back、parked、qa_runs、自走の範囲
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_deploy_failure.py plugins/spec-autopilot/tests/test_merge_qa.py plugins/spec-autopilot/tests/test_rollback.py plugins/spec-autopilot/tests/test_stages.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_carry.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_import_layers.py -q -n auto
  - メモ: deploy を参照するテスト。全量は PR の CI が回す（CLAUDE.md:5）

## 変えない挙動
- テストの全量: plugins/spec-autopilot/tests/
- デプロイの失敗と本番の状態: plugins/spec-autopilot/tests/test_deploy_failure.py
- マージの後の QA: plugins/spec-autopilot/tests/test_merge_qa.py
- 戻し: plugins/spec-autopilot/tests/test_rollback.py

## 前提
- 目的に届く: この子の後、scripts の複雑度が 20 を超える関数は 16 本残る（autopilot.py の 4 本と、ほかのファイルの 12 本）。親の R2 は、後の子が全部を受け持ったときに届く
- 運用: 指標は repo の外の測る道具（refactor-metrics の skill）で測る。評価役は、手元の道具で着手の commit と tip を比べる
- 普通のやり方: 複雑度は、早期 return・条件の塊の抽出・分岐の表（dict）への置き換えで下げる（親の spec の作り方の子 3）
  - メモ: 親の spec の作り方、この spec の ADR
- 前提: 人は、親の spec の R4 の残り（2026-11-29-hidden-deps と出し直しの 0 件の判定の子）より先に、R2 の子を回すと決めた（目的の人の発言「R2 を先に回す」）
  - 未確認: 人の発言で、repo のファイルには親の spec の順（R4 → R2）しか無い
- 過去: R4 の子（2026-11-28 から 2026-11-29 の 6 本）は、中身を変えずに関数とモジュールを移し、着手の commit と tip で同じ筋書きの出力を突き合わせて確かめた
  - メモ: docs/specs/2026-11-29-reexports-entries/spec.md
- 前提: production は、マージ・デプロイの終わり・積んだ deploy・コマンドでの戻し・smoke の記録を時刻の順に並べ、1 本のループの中で種類ごとに状態を移す
  - path: plugins/spec-autopilot/scripts/deploy.py:337-353（記録を events に並べる）、plugins/spec-autopilot/scripts/deploy.py:354-376（種類ごとの分岐）
- 前提: production は、merge・deploy・rolled を足した後、parked・smoke を足す前に、events が空なら None を返す。並べ替えは時刻だけを鍵にする安定な sort で、同じ時刻の記録は足した順（merge・deploy・rolled・parked・smoke）に処理する。抜き出すときも、この順と「parked・smoke だけでは None」を変えない
  - path: plugins/spec-autopilot/scripts/deploy.py:349-356（空なら None、parked・smoke を足す、時刻で sort）
- 前提: scope_lint は、範囲・通知・AWS の profile・ロールバック・デプロイの起動の値の形を 1 つずつ if で見てから、範囲ごとの要る行を見る
  - path: plugins/spec-autopilot/scripts/deploy.py:111-125（値の形）、plugins/spec-autopilot/scripts/deploy.py:127-145（範囲ごと）
- 前提: deploy.py の 3 本は、テストの中でモジュールの名前を差し替えて（monkeypatch して）呼ばれていない
  - コマンド: `grep -rn "setattr(deploy" plugins/spec-autopilot/tests/` → 0 件
- 前提: 着手の前の値は、deploy.py の fan-out 2・fan-in 9・LCOM4 5
  - コマンド: `uv run -q --with lizard python <refactor-metrics の skill>/scripts/measure.py plugins/spec-autopilot/scripts --json` → deploy.py は fan_out 2・fan_in 9・lcom4 5、production 51・scope_lint 39・scope_errors 25
- 前提: 抜き出した関数は元の関数から呼ばれるので、deploy.py の LCOM4 は上がらない
  - 未確認: 抜き出す前の repo の中では確かめられない。評価役が着手の commit と tip で測る

## 作り方
この spec の ADR のとおり、中身（判定・文・順）を変えずに、条件の塊を deploy.py の中の小さい関数に抜き出し、値の形の検査を表（dict）にする。早期 return は、抜き出した関数の中で、元の関数と同じ戻り値になるときだけ使う（元の関数の早期 return の位置と順は変えない）。production は、記録を並べる部分と、種類ごとに状態を移す部分を分け、種類ごとの移り方を種類の名前から引く表にする。scope_lint は、値の形の検査（範囲・通知・AWS の profile・ロールバック・デプロイの起動）と、範囲ごとの要る行の検査を別の関数にする。scope_errors は、デプロイの待ちと QA の記録を見る後半を別の関数にする。抜き出した関数も複雑度は 20 以下にし、引数は 5 以下にする。新しいモジュールは作らない。

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 着手の commit と tip で指標の道具を回し、deploy.py の関数の複雑度を読む | production・scope_lint・scope_errors が 20 以下で、deploy.py に 20 を超える関数が 0 本 |
| R2 | 手元で実物 | 着手の commit を前、tip を後にして、指標の前後の比べ方を回す | 悪化 0、「移しただけ」と出ない、deploy.py の LCOM4 が 5 以下、輪が 0 |
| R3 | 手元で実物 | 回帰テストを回す。着手の commit と tip の deploy.py を並べて import し、テストの fixture と同じ形の spec と state.json（マージ・デプロイの成功と失敗・積んだ deploy・コマンドでの戻し・smoke の pass と fail、範囲の 3 つ、デプロイの起動の 3 つ）に production・scope_lint・scope_errors を回して戻り値を突き合わせる。筋書きには、同じ時刻の記録（マージとデプロイ、parked と smoke）、parked・smoke だけの記録、scope_lint の各エラーの枝（節が無い・行が無い・2 本以上ある・範囲・通知・AWS の profile・ロールバック・デプロイの起動の値の誤り・デプロイの確かめが空でない・範囲ごとの要る行が空）、scope_errors の各枝（マージの確かめ無し・デプロイの待ち無し・修正の上限・qa_runs 無し・merge・deploy・qa の park）を入れる。全量は PR の CI で回す | 回帰テストが通り、突き合わせた戻り値が全部同じで、テストの差分に期待の変更が無く、マージの前に CI の全量が通る |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: なし（refactor の playbook は手元の plugin を更新するまで lint が読めない）
- 親 spec: 2026-11-28-metrics-refactor-goal
- 親の要件: R2、R5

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
