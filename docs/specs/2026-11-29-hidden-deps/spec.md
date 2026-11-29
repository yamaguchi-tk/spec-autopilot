# autopilot.py が premises・rootcause にモジュールごとを渡す形と、変数の `__import__` の振り分けを無くす

- ADR: docs/adr/2026-11-29-hidden-deps.md

## 目的
人の発言:「結合度　凝集度　複雑さ 等々の必要なソフトウェアメトリクスを指標にして欲しい」「リファクタの spec」「承認する」「次の子へ進む」「次の子へ進む」「親の基準を緩める」「承認する」「入り口として扱うとどうなる？」「入口として扱う」「承認する」「人として承認する」「次に取りかかって」。親の spec（2026-11-28-metrics-refactor-goal）の R4・R5 のうち、9 本目を受け持つ。親の R4 は、輪を「モジュールごとを渡す引数（`sys.modules[__name__]` など）」と「変数で名前を渡す `__import__`」に替えて道具に見えなくする形を無くすと決めた。

観測: 8 本目（2026-11-29-cycle-overnight-morning、PR 141）の後、import の輪は 0。残る隠れた依存は 3 か所で、autopilot.py:515 が premises.check に、551 が rootcause.consent に `sys.modules[__name__]` を渡し、1335 が `__import__(a.cmd)` で subcommand の名前の module（goal だけ）を引く。premises.check が受けたモジュールから使うのは、前提の節の文法（PREMISE_ROWS・HOW_ROWS・PREMISE_KINDS・HOW_PATH）と at_start と classify（stages.py にある）で、rootcause.consent が使うのは adr_error と ADR_LINE（consent.py にある）と repo_root（stages.py にある）。

10 本目（2026-11-29-reexports-entries）の後、light.py・lineup.py・overnight.py は autopilot.py に定義のある名前だけを `ap.` で使う（tests/test_import_layers.py:399 が確かめる）。adr_error を consent.py に移すと light.py:41 の ap.adr_error がこのテストに落ちるので、この子で consent から使うよう向け直す。

できあがったら、autopilot.py は premises・rootcause にモジュールごとを渡さず、subcommand の module を変数の名前で引かない。premises.py・rootcause.py は使う名前を下の層から直接 import する。

## 要件
- R1: autopilot.py を読んだとき、`sys.modules[__name__]` を使う式は無く、`__import__` に文字列の定数でない名前（変数・式）を渡す呼び出しも無い。
- R2: premises.py・rootcause.py・consent.py を読んだとき、scripts のモジュールを lineup・overnight・autopilot・light・goal から import せず、関数の引数でモジュールごとを受けない（premises.check と rootcause.consent の引数からモジュールの引数が無くなる）。
- R3: 測ったとき、import の輪は 0 のままで、premises.py・consent.py・rootcause.py の LCOM4 は 2 以下になる。
- R4: テストの全量が通り、CLI の lint・approve・goal の出力とエラー文（前提の節の行の ERROR、ADR の段の行の ERROR と NOTE、goal の表）を、変える前と後で同じ spec に回した出力が同じで、指標の前後の比べ方で、親の R5 のただし書きの autopilot.py の LCOM4 と fan-out を除いて悪化が無く、「移しただけ」と出ない。除いた 2 つの値は前と後を証拠に書く。テストは名前の向け先だけを変え、期待は変えない（tests/test_import_layers.py の `sys.modules` の数と、変数の `__import__` が入口の振り分けだけという期待は、親の R5 のとおり新しい値に直す）。

## 非目標
- watch.py・hooks の、autopilot.py 経由の出し直し（autopilot.<下の層の名前>）を向け直すこと（R4 の後の子で扱う。light.py:41 の ap.adr_error だけは、この子の移しで出し直しになるので、この子で向け直す）
- autopilot.py の関数の中の、文字列の定数を渡す `__import__("…")` を直すこと（親の R4 は変数で名前を渡す形だけを禁じる。複雑度の子で扱う）
- 複雑度・凝集度を目標にすること（親の R2・R3 の子で扱う）
- 挙動・CLI の出力・エラー文を変えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py（全体）
  - メモ: 64 の _RANGE、78-95 の前提の節の文法（PREMISE_ROWS・_HOW_ITEM・_HOW_LIST・_NONE・HOW_ROWS・PREMISE_KINDS・HOW_PATH）、299 の at_start を premises.py に移し、autopilot.py は影響範囲の文法と impact のために premises から RANGE（_RANGE を改名）と at_start を import する。135 の adr_error を consent.py に移して import する。515・551 は premises.check・rootcause.consent をモジュールを渡さずに呼ぶ。1335 は goal を明示して呼ぶ（`goal.cmd if a.cmd == "goal" else globals()[f"cmd_{a.cmd}"]`。goal はトップレベルで import する）
- 変える: plugins/spec-autopilot/scripts/premises.py（全体）
  - メモ: check の引数 ap を外し、前提の節の文法と at_start をここに置き、classify を stages から import する
- 変える: plugins/spec-autopilot/scripts/rootcause.py:53-59（consent）
  - メモ: 引数 ap を外し、adr_error・ADR_LINE を consent から、repo_root を stages から import する
- 変える: plugins/spec-autopilot/scripts/consent.py（全体）
  - メモ: adr_error を置き、repo_root を stages から import する
- 変える: plugins/spec-autopilot/tests/test_import_layers.py:156-159（test_autopilot_passes_sys_modules_only_to_premises_and_rootcause）
  - メモ: `sys.modules` の数の期待を 0 に直し、R1・R2 のテストを足す
- 変える: plugins/spec-autopilot/tests/test_import_layers.py:202-208（test_autopilot_does_not_import_light_even_inside_functions_or_by_name）
  - メモ: 207 の `== ["__import__(a.cmd)"]` を空に直す
- 変える: plugins/spec-autopilot/tests/test_import_layers.py:247-254（test_autopilot_does_not_import_or_name_lineup_even_inside_functions_or_by_name）
  - メモ: 250 の `== ["__import__(a.cmd)"]` を空に、254 の `module_passes() == (2, {"premises", "rootcause"})` を `(0, set())` に直す
- 変える: plugins/spec-autopilot/tests/test_autopilot.py:3158-3170（test_lint_reports_instead_of_crashing_when_git_fails_on_a_premise_path）
  - メモ: 3163 の real と 3170 の monkeypatch で差し替える先を、autopilot.at_start から premises.at_start に向け直す（期待は変えない）
- 変える: plugins/spec-autopilot/scripts/light.py:41（cmd_approve）
  - メモ: ap.adr_error を consent.adr_error に向け直し、light.py のトップレベルで `import consent` する（light.py に consent という局所変数・引数は無い）
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:600
  - メモ: 600 と 951 が adr_error を呼ぶ。consent から import した名前で呼ぶので、呼び出しの行は変えない
- 手本: plugins/spec-autopilot/scripts/review_rules.py:1-20（入口から出した、下の層だけを import するモジュール）
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_consent.py plugins/spec-autopilot/tests/test_consent_adr.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_rootcause.py plugins/spec-autopilot/tests/test_goal.py plugins/spec-autopilot/tests/test_goal_command.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_size.py plugins/spec-autopilot/tests/test_spec_command.py -q -n auto
  - メモ: premises・rootcause・consent・goal と autopilot の lint・approve を回すテスト。全量は PR の CI が回す（CLAUDE.md:5）

## 変えない挙動
- テストの全量: plugins/spec-autopilot/tests/
- 前提の節の lint: plugins/spec-autopilot/tests/test_autopilot.py::test_lint_refuses_a_directory_as_a_path_to_check
- git が失敗したときの前提の ERROR: plugins/spec-autopilot/tests/test_autopilot.py::test_lint_reports_instead_of_crashing_when_git_fails_on_a_premise_path

## 前提
- 目的に届く: 3 か所を直すと、親の R4 の隠れた依存のうち scripts に残るものは無くなり、R4 の残りは autopilot.py 経由の出し直しだけになる
- 運用: 指標は repo の外の測る道具（refactor-metrics の skill）で測る。評価役は、手元の道具で着手の commit と tip を比べる
  - path: docs/specs/2026-11-28-metrics-refactor-goal/spec.md:85（親の spec の運用）
- 普通のやり方: モジュールごとを引数で渡す形は、受ける側が使う名前を、名前の持ち主のモジュールから直接 import する形に直す。親の spec は、`sys.modules[__name__]` を下の層の import に直し、呼び出しを引数で渡すのは関数を渡す場合に限ると決めた
  - メモ: 親の spec の作り方の子 2、この spec の ADR
- 過去: 3 本目の子（2026-11-28-fold-evidence-size-note）は、size_note.py が受けていた `sys.modules[__name__]` を、関数を autopilot.py に戻して無くした
  - メモ: docs/specs/2026-11-28-fold-evidence-size-note/spec.md
- 前提: autopilot.py の `sys.modules[__name__]` は 515 と 551 の 2 か所で、変数の `__import__` は 1335 の 1 か所。cmd_ の無い subcommand は goal だけ
  - コマンド: `grep -n "sys.modules\[__name__\]\|__import__(a\." plugins/spec-autopilot/scripts/autopilot.py` → 515・551・1335
  - path: plugins/spec-autopilot/scripts/autopilot.py:1296（lint・done・status・goal の 4 つのうち、cmd_ の無いのは goal。goal.py:155 に cmd）
- 前提: premises.check が受けたモジュールから使う名前は classify・PREMISE_KINDS・PREMISE_ROWS・HOW_ROWS・HOW_PATH・at_start だけで、classify は stages.py にあり、ほかは autopilot.py にある。PREMISE_KINDS・PREMISE_ROWS・HOW_ROWS・HOW_PATH は autopilot.py の中では定義の行のほかに使われない
  - path: plugins/spec-autopilot/scripts/premises.py:7（classify と PREMISE_KINDS。ほかは 12・15・33・39・41）
  - コマンド: `grep -c "\bPREMISE_KINDS\b\|\bHOW_ROWS\b\|\bHOW_PATH\b" plugins/spec-autopilot/scripts/autopilot.py` → 3（定義の行だけ）
- 前提: _RANGE は影響範囲の文法（_PATH）と前提の節の文法（_HOW_ITEM）の両方が使い、at_start は impact（312）と premises.check の両方が使う
  - path: plugins/spec-autopilot/scripts/autopilot.py:64（_RANGE。at_start は 299）
- 前提: rootcause.consent が受けたモジュールから使う名前は adr_error・ADR_LINE・repo_root だけで、ADR_LINE は consent.py に、repo_root は stages.py にあり、adr_error は autopilot.py にあって ADR_LINE と repo_root だけを使う
  - path: plugins/spec-autopilot/scripts/rootcause.py:53（consent）
  - path: plugins/spec-autopilot/scripts/consent.py:24（ADR_LINE）
  - path: plugins/spec-autopilot/scripts/autopilot.py:135（adr_error）
- 前提: consent.py・premises.py・rootcause.py は今 scripts のモジュールを import せず、stages.py は carry だけを import する。goal.py は autopilot を import しない
  - コマンド: `grep -E '^(import|from) ' plugins/spec-autopilot/scripts/{consent,premises,rootcause,stages}.py` → 標準ライブラリと carry だけ
- 前提: テストで差し替える（monkeypatch する）のは autopilot.at_start の 1 か所で、premises.check と rootcause.consent をモジュールの引数つきで呼ぶテストは無い
  - path: plugins/spec-autopilot/tests/test_autopilot.py:3163（autopilot.at_start を差し替える。3170 も）
  - path: plugins/spec-autopilot/tests/test_import_layers.py:207（`__import__(a.cmd)` だけを許す期待。250・254 も同じ期待）
  - コマンド: `grep -rn "premises\.check\|rootcause\.consent(" plugins/spec-autopilot/tests/` → 0 件
- 前提: 入口の light.py・lineup.py・overnight.py が `ap.` で使う名前は autopilot.py に定義のある名前だけで、autopilot.py が下の層から import した名前は使えない。adr_error を呼ぶのは autopilot.py のほかに light.py:41 と rootcause.py:55 だけ
  - path: plugins/spec-autopilot/tests/test_import_layers.py:399（test_entries_use_only_names_defined_in_autopilot_and_none_re_exported_from_lower_modules）
  - コマンド: `grep -n adr_error plugins/spec-autopilot/scripts/*.py plugins/spec-autopilot/hooks/*.py` → autopilot.py:135・600・951、light.py:41、rootcause.py:55
- 前提: 移した後の指標は、悪化が autopilot.py の LCOM4 8 → 9 だけ（親の R5 のただし書きで数えない）で、autopilot.py の fan-out は 20 のまま、premises.py・consent.py・rootcause.py の LCOM4 は 1、輪は 0、「移しただけ」と出ない
  - 未確認: main の 5635abb の写しで移して指標の道具で測った値（_RANGE は stages.py に置いた版で測った）で、その後に子が 4 本マージされた今の main では測り直していない。着手の前の repo の中では確かめられない

## 作り方
この spec の ADR のとおり、前提の節の文法と at_start と _RANGE（RANGE に改名）を premises.py に、adr_error を consent.py に移し、premises.check と rootcause.consent はモジュールの引数をやめて、使う名前を下の層から import する。autopilot.py は premises・consent から使う名前を import し、goal はトップレベルで import して振り分けで名指しする。判定・文・順は変えない。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 515・551 は premises.check・rootcause.consent をモジュールを渡さずに呼び、1335 は goal をトップレベルで import して名指しする | 全部 |
| R2 | 前提の節の文法・at_start・RANGE を premises.py に、adr_error を consent.py に移し、premises.py・rootcause.py は stages・consent から名前を import する | 全部 |
| R3 | 移す名前は premises.check・adr_error だけが使うので、移した先で 1 つの塊になる | 全部 |
| R4 | 中身を変えずに移し、テストは差し替え先と `sys.modules`・変数の `__import__` の数の期待だけを直し、light.py:41 は consent.adr_error に向け直す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | tests/test_import_layers.py で autopilot.py の AST を読み、`sys.modules` の添字と、`__import__` に文字列の定数でない引数を渡す呼び出しを数える | どちらも 0 件 |
| R2 | 手元で実物 | premises.py・rootcause.py・consent.py の import と、premises.check・rootcause.consent の引数を AST で読む | 入口のモジュールの import が無く、モジュールを受ける引数が無い |
| R3 | 手元で実物 | 着手の commit を前、tip を後にして、指標の前後の比べ方を回し、輪と LCOM4 を読む | 輪が 0 で、3 つのモジュールの LCOM4 が 2 以下 |
| R4 | 手元で実物 | 回帰テストと足したテストを回し、着手の commit と tip で同じ spec に CLI の lint・approve・goal を一時の SPEC_AUTOPILOT_HOME で回して出力を突き合わせ（前提の節の誤り・ADR の段の行の誤りと NOTE・goal の表を含む）、指標の前後の比べ方を回す。全量は PR の CI で回す | 回帰テストと足したテストが通り、出力が同じ（時刻・パスを除く）で、autopilot.py の LCOM4 と fan-out を除いて悪化 0、「移しただけ」と出ず、除いた値の前と後が証拠にあり、マージの前に CI の全量が通る |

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
