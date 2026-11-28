# 入口の light・lineup・overnight が、下の層の名前を autopilot.py 経由でなく持ち主から直接使う

- ADR: docs/adr/2026-11-29-reexports-entries.md

## 目的
人の発言:「結合度　凝集度　複雑さ 等々の必要なソフトウェアメトリクスを指標にして欲しい」「リファクタの spec」「承認する」「次の子へ進む」「次の子へ進む」「親の基準を緩める」「承認する」「入り口として扱うとどうなる？」「入口として扱う」「承認する」「人として承認する」。親の spec（2026-11-28-metrics-refactor-goal）の R4・R5 のうち、10 本目を受け持つ。親の R4 は「下の層に出した名前を autopilot.py 経由で使い続ける出し直し（re-export）は無い」と決め、出し直しは途中の子で残してよく、0 件は R4 の最後の子で判定すると決めた。

観測: 8 本目（2026-11-29-cycle-overnight-morning、PR 141）の後、入口の light.py・lineup.py・overnight.py は、前の子で下の層（state・stages・out・session・building）に出した名前を、`ap.<名前>`・`autopilot.<名前>` で使い続けている（light.py 6 か所、lineup.py 17 か所、overnight.py 50 か所ほど）。

できあがったら、light.py・lineup.py・overnight.py は、下の層の名前を持ち主のモジュールから使い、autopilot.py を使うのは autopilot.py に定義のある名前だけになる。

## 要件
- R1: light.py・lineup.py・overnight.py を読んだとき、`ap.<名前>`・`autopilot.<名前>` の <名前> は、autopilot.py に定義（def・class・トップレベルの代入）のある名前だけで、autopilot.py が scripts のほかのモジュールから import した名前は無い。
- R2: 測ったとき、import の輪は 0 のままで、light.py・lineup.py・overnight.py の fan-out は 10 以下、LCOM4 は今の値以下になる。
- R3: テストの全量が通り、light.py の approve、lineup.py の next・hold、overnight.py の dispatch・handoff・agent・report・ready・merged・park の出力とエラー文を、変える前と後で同じ spec に回した出力が同じで、指標の前後の比べ方で悪化が無く、「移しただけ」と出ない。autopilot.py の LCOM4 と fan-out の前と後を証拠に書く。テストは名前の向け先だけを変え、期待は変えない。

## 非目標
- premises.py・rootcause.py の出し直し（classify・ADR_LINE・repo_root）を向け直すこと（止まっている子 2026-11-29-hidden-deps が、モジュールの引数ごと直す）
- watch.py の出し直しと、watch.py が hooks の stop にモジュールごとを渡す形を直すこと（形が違うので後の子で扱う）
- hooks（agent_gate.py・stop.py・session_start.py）とテストの autopilot.<名前> を向け直すこと（親の spec の非目標の hooks/ と tests/、R4 は scripts を測る）
- autopilot.py が使わずに import している名前を消すこと（出し直しの呼び出し元が残る間は消せない。R4 の最後の子で扱う）
- 複雑度・凝集度を目標にすること（親の R2・R3 の子で扱う）
- 挙動・CLI の出力・エラー文を変えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/light.py（全体）
  - メモ: 32・60 の load_state・save_state を state、44 の stated_size・COMMENT_BLOCK・section を stages、48・61 の report を out から使う
- 変える: plugins/spec-autopilot/scripts/lineup.py（全体）
  - メモ: save_state・load_state を state、release・recorded_specs を session、repo_root を stages、107 の sha を building、221 の refuse を out から使う
- 変える: plugins/spec-autopilot/scripts/overnight.py（全体）
  - メモ: load_state・save_state を state、refuse・report を out、160・560 の sha を building、stated_size・COMMENT_BLOCK・section・repo_root・git_lines・SESSION_ID・requirements を stages から使う。report は morning から import した名前とぶつかるので、`import out` にして `out.report` と書く
- 変える: plugins/spec-autopilot/tests/test_import_layers.py（全体）
  - メモ: R1 のテストを足す
- 呼び出し元: なし
- 手本: plugins/spec-autopilot/scripts/goal.py:20-25（autopilot を import せず、state・out・session・stages から直接 import する入口のモジュール）
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_rollback.py plugins/spec-autopilot/tests/test_merge_qa.py plugins/spec-autopilot/tests/test_deploy_failure.py plugins/spec-autopilot/tests/test_ladder.py plugins/spec-autopilot/tests/test_input_kinds.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_agent_gate.py plugins/spec-autopilot/tests/test_prototype_gate.py plugins/spec-autopilot/tests/test_carry.py -q -n auto
  - メモ: light・lineup・overnight を回すテストと import の層のテスト。全量は PR の CI が回す（CLAUDE.md:5）

## 変えない挙動
- テストの全量: plugins/spec-autopilot/tests/
- 着手と載せ替え: plugins/spec-autopilot/tests/test_lineup.py
- dispatch・handoff と入力の種類の判定: plugins/spec-autopilot/tests/test_overnight.py
- 軽量フローの承認: plugins/spec-autopilot/tests/test_light.py

## 前提
- 目的に届く: この子の後、scripts の出し直しは premises.py・rootcause.py（止まっている子が直す）と watch.py（後の子）の分だけが残り、R4 の最後の子で 0 件を判定できる
- 運用: 指標は repo の外の測る道具（refactor-metrics の skill）で測る。評価役は、手元の道具で着手の commit と tip を比べる
- 普通のやり方: 名前は定義のあるモジュールから import する。親の spec は、下の層に出した名前を各モジュールが直接 import すると決めた
  - メモ: 親の spec の作り方の子 2、この spec の ADR
- 過去: 4 本目の子（2026-11-28-cycle-goal）は、goal.py が autopilot を import せず、state・out・session・stages から直接 import する形にした
  - メモ: docs/specs/2026-11-28-cycle-goal/spec.md
- 前提: autopilot.py が scripts のほかのモジュールから import した名前のうち、light.py・lineup.py・overnight.py が `ap.`・`autopilot.` で使うのは load_state・save_state（state）、refuse・report（out）、release・recorded_specs（session）、sha（building）、stated_size・COMMENT_BLOCK・section・repo_root・git_lines・SESSION_ID・requirements（stages）だけ
  - path: plugins/spec-autopilot/scripts/state.py:7（load_state。save_state は 11）
  - path: plugins/spec-autopilot/scripts/out.py:5（report。refuse は 20）
  - path: plugins/spec-autopilot/scripts/session.py:17（recorded_specs。release は 28）
  - path: plugins/spec-autopilot/scripts/building.py:22（sha）
  - path: plugins/spec-autopilot/scripts/stages.py:50（repo_root。section 58・requirements 86・stated_size 90・git_lines 103・COMMENT_BLOCK 36・SESSION_ID 40）
- 前提: state・stages・out・session・building は light・lineup・overnight・autopilot を import しないので、向け直しても輪はできない
  - コマンド: `grep -E '^(import|from) ' plugins/spec-autopilot/scripts/{state,stages,out,session,building}.py` → 標準ライブラリと carry・stages・consent・deploy だけ
- 前提: overnight.py は morning から report を import しているので、out の report は名前で import すると重なる
  - path: plugins/spec-autopilot/scripts/overnight.py:55（morning から notify・report・task_rows を import する）
- 前提: lineup.py の specs は引数の名前が session で、`import session` にすると関数の中でモジュールが隠れる。overnight.py と lineup.py には局所変数 out がある（今は out.report・out.refuse を使う関数の中には無い）
  - path: plugins/spec-autopilot/scripts/lineup.py:128（specs。ap.recorded_specs(session) を呼ぶ）
  - path: plugins/spec-autopilot/scripts/overnight.py:98（局所変数 out。135・288・357 も）
- 前提: テストは autopilot の名前を差し替えて（monkeypatch して）light・lineup・overnight の動きを変えていない
  - コマンド: `grep -rn "setattr(\(autopilot\|ap\)" plugins/spec-autopilot/tests/` → test_spec_command.py・test_goal_command.py の cmd_ と test_autopilot.py の at_start だけ
- 前提: 向け直した後の指標は、悪化 0、「移しただけ」と出ない、fan-out は light.py 6・lineup.py 10・overnight.py 10、LCOM4 は変わらず、autopilot.py は fan-out 20・LCOM4 8 のまま
  - 未確認: main の 5635abb の写しで向け直して指標の道具で測った値で、着手の前の repo の中では確かめられない

## 作り方
この spec の ADR のとおり、light.py・lineup.py・overnight.py の `ap.<名前>`・`autopilot.<名前>` のうち、autopilot.py が下の層から import した名前を、`<持ち主のモジュール>.<名前>` に書き換え、持ち主のモジュールを `import <モジュール>` で import する（名前で import すると overnight.py の report がぶつかるので、モジュールで import する形にそろえる）。ただし、モジュールの名前が、使う関数の引数か局所変数と重なる箇所（lineup.py:128 の specs の引数 session、overnight.py・lineup.py の局所変数 out など）は、その関数ではモジュールが隠れるので、`from <モジュール> import <名前>` で名前を import する（overnight.py の report の重なりの無い名前に限る）。autopilot.py に定義のある名前の呼び出しは変えない。判定・文・順は変えない。

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | tests/test_import_layers.py で autopilot.py の定義の名前と import した名前を AST で読み、light.py・lineup.py・overnight.py の `ap.`・`autopilot.` の属性の名前と突き合わせる | 属性の名前がどれも autopilot.py の定義の名前で、import した名前が 0 件。`<モジュール>.<名前>` を使う関数の中で、そのモジュールの名前を引数・局所変数として束ねていない |
| R2 | 手元で実物 | 着手の commit を前、tip を後にして、指標の前後の比べ方を回し、輪・fan-out・LCOM4 を読む | 輪が 0、3 つの fan-out が 10 以下、LCOM4 が今の値以下 |
| R3 | 手元で実物 | 回帰テストと足したテストを回し、着手の commit と tip で同じ spec に light.py・lineup.py・overnight.py の CLI を一時の SPEC_AUTOPILOT_HOME で回して出力を突き合わせ、指標の前後の比べ方を回す。全量は PR の CI で回す | 回帰テストと足したテストが通り、出力が同じ（時刻・パスを除く）で、悪化 0、「移しただけ」と出ず、autopilot.py の値の前と後が証拠にあり、マージの前に CI の全量が通る |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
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
