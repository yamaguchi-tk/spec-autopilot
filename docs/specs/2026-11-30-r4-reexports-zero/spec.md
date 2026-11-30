# scripts の、下の層の名前を autopilot.py 経由で使う出し直しを 0 件にする

- ADR: docs/adr/2026-11-30-r4-reexports-zero.md

## 目的
人の発言:「結合度　凝集度　複雑さ 等々の必要なソフトウェアメトリクスを指標にして欲しい」「リファクタの spec」「承認する」「次の子へ進む」「次の子へ進む」「親の基準を緩める」「承認する」「入口として扱う」「承認する」「R2 を先に回す」「子を作って」。親の spec（2026-11-28-metrics-refactor-goal）の R4・R5 のうち、最後の子を受け持つ。親の R4 は「下の層に出した名前を autopilot.py 経由で使い続ける出し直し（re-export）は無い」と決め、出し直しの 0 件は R4 の最後の子で判定すると決めた。

観測: main の 16df09d で、scripts のうち autopilot.py の外で、autopilot.py がほかのモジュールから import した名前を `autopilot.<名前>` で使うのは said.py の transcript_lines の 1 か所だけ。autopilot.py は stages から BUDGET・COMMENT・REQ・SESSION_ID を import しているが、autopilot.py の中では使っていない。外で使うのは、tests/test_qa_evidence.py が `getattr(autopilot, "COMMENT")` で COMMENT を取る 1 か所だけ。

できあがったら、scripts に出し直しは無くなり、それを tests/test_import_layers.py が落とすので、親の R4 の判定ができる。

## 要件
- R1: scripts のどのファイルを読んだときも、`ap.<名前>`・`autopilot.<名前>` の <名前> は、autopilot.py が scripts のほかのモジュールから import した名前ではない。
- R2: autopilot.py を読んだとき、autopilot.py が scripts のほかのモジュールから import した名前は、どれも autopilot.py の中で使われている。
- R3: 測ったとき、import の輪は 0 のままで、指標の前後の比べ方で悪化が無く、「移しただけ」と出ず、said.py の fan-out は 2 以下、LCOM4 は 1 以下になる。
- R4: テストの全量が通り、テストの期待は変えない。said.py の出力とエラー文は、変える前と後で同じ筋書きに同じになる。

## 非目標
- hooks とテストの `autopilot.<名前>` を向け直すこと（親の spec の非目標の hooks/ と tests/）
- watch.py と hooks の stop.py が autopilot・deploy のモジュールごとを引数で渡す形を直すこと（輪を隠す形ではない。この spec の ADR）
- LCOM4 と複雑度を目標にすること（親の R3 の子で扱う）
- 挙動・CLI の出力・エラー文を変えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/said.py:21-29（collect）
  - メモ: 29 の `autopilot.transcript_lines` を、21 の `from transcript import` に transcript_lines を足して名前で使う
- 変える: plugins/spec-autopilot/scripts/autopilot.py:51-53（全体）
  - メモ: stages の import から、使わない BUDGET・COMMENT・REQ・SESSION_ID を消す
- 変える: plugins/spec-autopilot/tests/test_qa_evidence.py:333-335（test_each_line_regex_of_check_ends_in_linear_time_on_the_longest_lines）
  - メモ: COMMENT を持ち主の stages から取る。ほかの 6 つの正規表現の取り先と、期待は変えない
- 変える: plugins/spec-autopilot/tests/test_import_layers.py（全体）
  - メモ: R1・R2 のテストを足す
- 呼び出し元: なし
- 手本: plugins/spec-autopilot/tests/test_import_layers.py:463（test_watch_uses_no_name_autopilot_imported_from_the_lower_modules_and_imports_them_from_their_owners。watch.py の出し直しを落とす前の子のテスト）
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_said.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_qa_evidence.py -q -n auto
  - メモ: said と import の層と autopilot.py を回すテストと、COMMENT を取るテスト。全量は PR の CI が回す（CLAUDE.md:5）

## 変えない挙動
- テストの全量: plugins/spec-autopilot/tests/
- 人の発言の原文の書き出し: plugins/spec-autopilot/tests/test_said.py

## 前提
- 目的に届く: この子の後、親の R4 の判定（輪が 0、`importlib`・変数の `__import__`・`sys.modules` が 0 件、出し直しが 0 件）は全部 tests/test_import_layers.py で落とせるようになる。hooks が `autopilot.load_state` などを使う形は、autopilot.py が自分でも使う名前なので残る
- 運用: 指標は repo の外の測る道具（refactor-metrics の skill）で測る。評価役は、手元の道具で着手の commit と tip を比べる
  - path: docs/specs/2026-11-28-metrics-refactor-goal/spec.md:85（親の spec の運用）
- 普通のやり方: 名前は定義のあるモジュールから import し、使わない import は消す。親の spec は、下の層に出した名前を各モジュールが直接 import すると決めた
  - メモ: 親の spec の作り方の子 2、この spec の ADR
- 過去: 前の子（2026-11-29-reexports-entries・2026-11-29-r4-watch）は、light・lineup・overnight・watch の出し直しを持ち主のモジュールに向け直し、それぞれのファイルに限ったテストを tests/test_import_layers.py に足した
  - メモ: docs/specs/2026-11-29-r4-watch/spec.md
- 前提: scripts のうち autopilot.py の外で、autopilot.py が import した名前を `ap.`・`autopilot.` で使うのは said.py:29 の transcript_lines だけ
  - コマンド: `grep -rnE '\b(ap|autopilot)\.(transcript_lines|load_state|save_state|recorded_specs|session_file|release|refuse|report|repo_root|section|requirements|stated_size|git_lines|sha|after_name|begin|pairs|anomalies)\b' plugins/spec-autopilot/scripts` → said.py:29 の transcript_lines の 1 件（名前は autopilot.py の `from` の import を AST で集めた一覧の一部。全部の突き合わせは R1 のテストがする）
- 前提: transcript_lines は transcript.py に定義があり、said.py はすでに transcript から _text を import している
  - path: plugins/spec-autopilot/scripts/transcript.py:52（transcript_lines）
  - path: plugins/spec-autopilot/scripts/said.py:21（`from transcript import _text`）
- 前提: autopilot.py が stages から import した BUDGET・COMMENT・REQ・SESSION_ID は、autopilot.py の中で使われず、scripts・hooks・tests のどこも `ap.`・`autopilot.` の属性で使っていない。`getattr` で取るのは tests/test_qa_evidence.py:335 の COMMENT だけ
  - コマンド: `grep -rnE '\b(ap|autopilot)\.(BUDGET|COMMENT|REQ|SESSION_ID)\b' plugins/spec-autopilot/scripts plugins/spec-autopilot/hooks plugins/spec-autopilot/tests` → 0 件
  - コマンド: `grep -rnE '(getattr|setattr|hasattr)\(\s*(ap|autopilot)\b' plugins/spec-autopilot/scripts plugins/spec-autopilot/hooks plugins/spec-autopilot/tests` → test_qa_evidence.py:335 の `getattr(autopilot, name)`（name に COMMENT を含む）と、test_spec_command.py:29 の cmd_ の差し替えだけ
  - path: plugins/spec-autopilot/scripts/autopilot.py:52（stages の import の並び）
  - path: plugins/spec-autopilot/scripts/stages.py（COMMENT の定義。`grep -nE '^COMMENT\s*=' plugins/spec-autopilot/scripts/stages.py` で 1 件）
- 前提: 着手の前の値は、import の輪 0、said.py の fan-out 2・LCOM4 1、autopilot.py の fan-out 20・LCOM4 9
  - コマンド: `uv run -q --with lizard python <refactor-metrics の skill>/scripts/measure.py plugins/spec-autopilot/scripts --json` → 上の値（main の 16df09d で測った）
- 前提: watch.py と stop.py がモジュールごとを引数で渡す形は、autopilot.py が watch・stop を import しないので、輪を道具に見えなくする形ではない
  - コマンド: `grep -nE '^\s*(import|from) (watch|stop)\b|__import__\("(watch|stop)"\)' plugins/spec-autopilot/scripts/autopilot.py` → 0 件

## 作り方
この spec の ADR のとおり、said.py は transcript_lines を transcript から名前で import して使い、autopilot.py は使わない BUDGET・COMMENT・REQ・SESSION_ID の import を消し、tests/test_qa_evidence.py は COMMENT を持ち主の stages から取る（テストは名前の向け先だけを変え、期待は変えない）。tests/test_import_layers.py に、scripts の全部のファイルについて `ap.`・`autopilot.` の属性の名前が autopilot.py の import した名前でないことと、autopilot.py の import した名前が autopilot.py の中で使われていることを AST で確かめるテストを足す。判定・文・順は変えない。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | said.py の transcript_lines を持ち主の transcript から名前で import し、scripts の全部のファイルを読むテストを足す | 全部 |
| R2 | autopilot.py の使わない 4 つの import を消し、COMMENT を取るテストを stages に向け、import した名前が中で使われるかを読むテストを足す | 全部 |
| R3 | 新しい import 先を足さない（said.py はもう transcript を import している） | 全部 |
| R4 | 名前の向け先だけを変え、処理を変えない | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | tests/test_import_layers.py で autopilot.py の import した名前を AST で読み、scripts の全部のファイルの `ap.`・`autopilot.` の属性の名前と突き合わせる | 属性の名前に autopilot.py の import した名前が 0 件 |
| R2 | 手元で実物 | 同じテストで、autopilot.py の import した名前と、autopilot.py の中で使う名前を突き合わせる | 使われない import の名前が 0 件 |
| R3 | 手元で実物 | 着手の commit を前、tip を後にして、指標の前後の比べ方を回し、輪・said.py の fan-out と LCOM4 を読む | 輪が 0、悪化 0、「移しただけ」と出ない、said.py の fan-out が 2 以下・LCOM4 が 1 以下 |
| R4 | 手元で実物 | 回帰テストと足したテストを回し、着手の commit と tip で said.py を同じ筋書き（human の行がある・origin の無い transcript・記録が無い・壊れた行がある）に一時の SPEC_AUTOPILOT_HOME で回して出力を突き合わせる。全量は PR の CI で回す | 回帰テストと足したテストが通り、出力が同じ（時刻・パスを除く）で、テストの差分に期待の変更が無く、マージの前に CI の全量が通る |

- 目的の確かめ: R1

## 制約
- 予算: 30 分
- 大きさ: M
- playbook: refactor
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
