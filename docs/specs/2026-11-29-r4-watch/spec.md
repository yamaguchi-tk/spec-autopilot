# 見回り役の watch.py が、下の層の名前を autopilot.py 経由でなく持ち主から直接使う

- ADR: docs/adr/2026-11-29-r4-watch.md

## 目的
人の発言:「結合度　凝集度　複雑さ 等々の必要なソフトウェアメトリクスを指標にして欲しい」「リファクタの spec」「承認する」「次の子へ進む」「次の子へ進む」「親の基準を緩める」「承認する」「入り口として扱うとどうなる？」「入口として扱う」「承認する」「人として承認する」。親の spec（2026-11-28-metrics-refactor-goal）の R4・R5 のうち、11 本目を受け持つ。親の R4 は「下の層に出した名前を autopilot.py 経由で使い続ける出し直し（re-export）は無い」と決め、出し直しは途中の子で残してよく、0 件は R4 の最後の子で判定すると決めた。

観測: 10 本目（2026-11-29-reexports-entries、PR 142）の後、見回り役の watch.py は、前の子で下の層（session・state・stages）に出した名前を、`ap.<名前>`・`autopilot.<名前>` で使い続けている（8 か所）。

できあがったら、watch.py は下の層の名前を持ち主のモジュールから使い、`ap`・`autopilot` を使うのは hooks の stop.py の関数に渡すときだけになる。

## 要件
- R1: watch.py を読んだとき、`ap.<名前>`・`autopilot.<名前>` の <名前> は、autopilot.py が scripts のほかのモジュールから import した名前ではない。
- R2: 測ったとき、import の輪は 0 のままで、watch.py の fan-out は 10 以下、LCOM4 は今の値以下になる。
- R3: テストの全量が通り、watch.py の tick・plist の出力とエラー文を、変える前と後で同じ筋書きに回した出力が同じで、指標の前後の比べ方で悪化が無く、「移しただけ」と出ない。autopilot.py の LCOM4 と fan-out の前と後を証拠に書く。テストは名前の向け先だけを変え、期待は変えない。

## 非目標
- watch.py の関数が autopilot・deploy のモジュールごとを引数で受け取り、hooks の stop.py の judge・lineup_demand に autopilot のモジュールごとを渡す形を直すこと（stop.py の引数の形を変えるので、hooks とそのテストにまたがる。後の子で扱う）
- premises.py・rootcause.py の出し直しを向け直すこと（止まっている子 2026-11-29-hidden-deps が扱う）
- hooks とテストの autopilot.<名前> を向け直すこと（親の spec の非目標の hooks/ と tests/）
- autopilot.py が使わずに import している名前を消すこと（R4 の最後の子で扱う）
- 複雑度・凝集度を目標にすること（親の R2・R3 の子で扱う）
- 挙動・CLI の出力・エラー文を変えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/watch.py（全体）
  - メモ: 53 の session_file、159・185・252 の recorded_specs を session、161・201・224 の load_state を state、199 の repo_root を stages から使う
- 変える: plugins/spec-autopilot/tests/test_import_layers.py（全体）
  - メモ: R1 のテストを足す
- 呼び出し元: plugins/spec-autopilot/hooks/session_start.py:123
  - メモ: `__import__("watch").record_host(payload)`。record_host が host_file を呼ぶ
- 呼び出し元: plugins/spec-autopilot/hooks/stop.py:477
  - メモ: `__import__("watch").note_stop(payload, deadline)`。Stop hook の時間の上限の中で動く。watch.py のトップレベルの import が増えるので、test_stop_bounds.py を回帰テストに入れる
- 手本: plugins/spec-autopilot/scripts/lineup.py:30（モジュールの名前が引数と重なるので、名前で import する。前の子の形）
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_watch.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_stop_bounds.py -q -n auto
  - メモ: watch を回すテストと import の層のテストと Stop hook の時間の上限のテスト。全量は PR の CI が回す（CLAUDE.md:5）

## 変えない挙動
- テストの全量: plugins/spec-autopilot/tests/
- 見回り役の起こし直しと報告: plugins/spec-autopilot/tests/test_watch.py

## 前提
- 目的に届く: この子の後、scripts の出し直しは premises.py・rootcause.py（止まっている子が直す）の分だけが残る。watch.py がモジュールごとを引数で渡す形は残り、R4 の最後の子の前に後の子で直す
- 運用: 指標は repo の外の測る道具（refactor-metrics の skill）で測る。評価役は、手元の道具で着手の commit と tip を比べる
- 普通のやり方: 名前は定義のあるモジュールから import する。親の spec は、下の層に出した名前を各モジュールが直接 import すると決めた
  - メモ: 親の spec の作り方の子 2、この spec の ADR
- 過去: 10 本目の子（2026-11-29-reexports-entries）は、light・lineup・overnight の出し直しを持ち主のモジュールに向け直し、モジュールの名前が引数・局所変数と重なる箇所は名前で import した
  - メモ: docs/specs/2026-11-29-reexports-entries/spec.md
- 前提: watch.py が `ap.`・`autopilot.` で使う名前のうち、autopilot.py がほかのモジュールから import したのは recorded_specs・session_file（session）、load_state（state）、repo_root（stages）だけ
  - path: plugins/spec-autopilot/scripts/autopilot.py:55（session から recorded_specs・release・session_file を import する）
  - path: plugins/spec-autopilot/scripts/session.py:9（session_file。recorded_specs は 17）
  - path: plugins/spec-autopilot/scripts/state.py:7（load_state）
  - path: plugins/spec-autopilot/scripts/stages.py:50（repo_root）
- 前提: watch.py の関数は session を引数・局所変数の名前に使うので、`import session` にすると関数の中でモジュールが隠れる
  - path: plugins/spec-autopilot/scripts/watch.py:154（reasons の引数 session。177・217・239・250 も）
  - path: plugins/spec-autopilot/scripts/watch.py:77（局所変数 session）
- 前提: watch.py は scripts と hooks の置き場を sys.path に足してから import する
  - path: plugins/spec-autopilot/scripts/watch.py:30-31（scripts と hooks を sys.path の先頭に足す）
- 前提: watch.py は SessionStart・Stop hook から関数の中で import され、Stop hook は時間の上限（deadline）を持つ。session・state・stages は標準ライブラリと carry・stages だけを import するので、トップレベルに置いても読み込みは軽い
  - path: plugins/spec-autopilot/hooks/stop.py:477（note_stop に deadline を渡す）、plugins/spec-autopilot/hooks/session_start.py:123（record_host）
- 前提: session・state・stages は watch・autopilot を import しないので、向け直しても輪はできない
  - コマンド: `grep -E '^(import|from) ' plugins/spec-autopilot/scripts/{state,stages,session}.py` → 標準ライブラリと carry・stages だけ
- 前提: テストは watch の関数に autopilot の名前を差し替えて渡していない
  - コマンド: `grep -rn "watch\." plugins/spec-autopilot/tests/` → test_overnight.py の watch.awaiting(deploy, …) と test_watch.py の CLI の起動だけ
- 前提: 向け直した後の指標は、悪化 0、「移しただけ」と出ない、輪 0、watch.py の fan-out は 2 から 5、LCOM4 は 1 のまま
  - 未確認: main の 3c83f9a の写しで向け直して指標の道具で測った値で、着手の前の repo の中では確かめられない

## 作り方
この spec の ADR のとおり、watch.py の `ap.<名前>`・`autopilot.<名前>` のうち、autopilot.py が下の層から import した名前を、持ち主のモジュールから `from <モジュール> import <名前>` で import して名前で使う（watch.py の関数は session を引数・局所変数に使うので、モジュールの import にするとモジュールが隠れる）。import は sys.path に置き場を足した後のトップレベルに置く。host_file の関数の中の `import autopilot` は消す。stop.py の関数に `ap` を渡す呼び出しと、autopilot.py に定義のある名前の呼び出しは変えない。判定・文・順は変えない。

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | tests/test_import_layers.py で autopilot.py がほかのモジュールから import した名前を AST で読み、watch.py の `ap.`・`autopilot.` の属性の名前と突き合わせる | 属性の名前に autopilot.py が import した名前が 0 件 |
| R2 | 手元で実物 | 着手の commit を前、tip を後にして、指標の前後の比べ方を回し、輪・fan-out・LCOM4 を読む | 輪が 0、watch.py の fan-out が 10 以下、LCOM4 が今の値以下 |
| R3 | 手元で実物 | 回帰テストと足したテストを回し、着手の commit と tip で同じ筋書き（起こす・報告する・起こさない）に watch.py の tick と plist を一時の SPEC_AUTOPILOT_HOME と、偽の claude・osascript を PATH の先頭に置いて（tests/test_watch.py の bin_dir と同じ。実物の claude を起動せず、実物の通知を出さない）回して出力を突き合わせ、指標の前後の比べ方を回す。全量は PR の CI で回す | 回帰テストと足したテストが通り、出力が同じ（時刻・パスを除く）で、悪化 0、「移しただけ」と出ず、autopilot.py の値の前と後が証拠にあり、マージの前に CI の全量が通る |

- 目的の確かめ: R1

## 制約
- 予算: 45 分
- 大きさ: M
- playbook: なし（refactor の playbook は手元の plugin を更新するまで lint が読めない）
- 親 spec: 2026-11-28-metrics-refactor-goal
- 親の要件: R4、R5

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
