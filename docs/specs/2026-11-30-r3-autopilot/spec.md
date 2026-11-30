# autopilot.py と advisor_approval.py の LCOM4 を 2 以下に下げる

- ADR: docs/adr/2026-11-30-r3-autopilot.md

## 目的
人の発言:「結合度　凝集度　複雑さ 等々の必要なソフトウェアメトリクスを指標にして欲しい」「リファクタの spec」「承認する」「次の子へ進む」「次の子へ進む」「親の基準を緩める」「承認する」「入口として扱う」「承認する」「R2 を先に回す」「子を作って」「承認する」「子を作って」。親の spec（2026-11-28-metrics-refactor-goal）の R3・R5 のうち、autopilot.py と advisor_approval.py の分を受け持つ。親の R3 は「変える前に LCOM4 が 4 以上だったモジュール（deploy.py・advisor_approval.py・ladder.py と、R4 の子のマージの後に測り直して 4 以上の autopilot.py）と、それを分けた先のモジュールの LCOM4 は 2 以下になる」と決め、子 4 は「塊が 1 つの関数だけなら、分けずに置き場を移す」と決めた。

観測: main の 9486195 で測ると、autopilot.py の LCOM4 は 9、advisor_approval.py は 4。autopilot.py の 9 つの塊のうち 8 つは、名前で呼び分ける入口から呼ばれる CLI の関数（cmd_init・cmd_active・cmd_anomalies・cmd_block・cmd_wait とそれが呼ぶもの）、main、関数の中の小さい関数（impact の found・main_only の rev）で、どれも autopilot.py の中で名前で呼ばれていない。advisor_approval.py の 4 つのうち 3 つは since_of・scope_sha・human_errors の 1 本ずつで、呼ぶのは autopilot.py の approve・block・status と light.py だけ。ladder.py（r3-ladder）と deploy.py（r3-deploy）の分は前の子で 2 以下になった。

できあがったら、親の R3 の対象のモジュールの LCOM4 は全部 2 以下になり、CLI の出力とエラー文は変わらない。

## 要件
- R1: 測ったとき、autopilot.py の LCOM4 は 9 から 2 以下に、advisor_approval.py の LCOM4 は 4 から 2 以下に下がる。
- R2: 測ったとき、指標の前後の比べ方で悪化が無く、「移しただけ」と出ず、import の輪は 0 のままで、autopilot.py は 1,500 行以下、light.py の fan-out は今の値（9）以下になる。
- R3: テストの全量が通り、テストは名前の向け先だけを変えて期待は変えない。autopilot.py の全部の subcommand（goal を含む）は、変える前と後で同じ引数に同じ出力・終了コード・エラー文を返し、テストが差し替えた cmd_ の関数は差し替えたものが呼ばれる。since_of・scope_sha・human_errors は、変える前と後で同じ入力に同じ値を返し、同じ例外を上げる。

## 非目標
- overnight.py（3）・state.py（3）など、親の R3 の対象でないモジュールの LCOM4
- autopilot.py を役ごとに別のモジュールに分けること（塊は呼び出しの道筋が見えないことで分かれていて、責務の塊ではない。この spec の ADR）
- 複雑度を目標にすること（親の R2 の子で済んだ）
- 判定・文・順・CLI の出力・エラー文を変えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1379-1422（main）
  - メモ: 1422 の `globals()[f"cmd_{a.cmd}"]` の呼び分けを、main の中で cmd_ の関数を名前で並べた表にする
- 変える: plugins/spec-autopilot/scripts/autopilot.py:342-363（impact）
  - メモ: 345 の入れ子の found をトップレベルの関数に上げる
- 変える: plugins/spec-autopilot/scripts/autopilot.py:365-385（main_only）
  - メモ: 369 の入れ子の rev をトップレベルの関数に上げる
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1014-1040（cmd_approve）
  - メモ: 1024・1026・1032 の advisor_approval.scope_sha・human_errors・since_of を autopilot.py の関数で呼ぶ
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1113（cmd_block）
  - メモ: `__import__("advisor_approval")` の human_errors・scope_sha
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1160-1195（status）
  - メモ: 1186 の `__import__("advisor_approval")` の human_errors・scope_sha
- 変える: plugins/spec-autopilot/scripts/advisor_approval.py:33-60（全体）
  - メモ: since_of・scope_sha・human_errors と、scope_sha だけが使う COMMENT_BLOCK を autopilot.py に移す
- 変える: plugins/spec-autopilot/scripts/light.py:44-57（m_errors）
  - メモ: 52 の advisor_approval.since_of を ap. で呼ぶ
- 変える: plugins/spec-autopilot/scripts/light.py:59-96（cmd_approve）
  - メモ: 92 の advisor_approval.scope_sha を ap. で呼ぶ
- 変える: plugins/spec-autopilot/tests/test_advisor_approval.py:318（全体）
  - メモ: advisor_approval.scope_sha の向け先を autopilot にする
- 呼び出し元: plugins/spec-autopilot/scripts/light.py:52
  - メモ: since_of。92 で scope_sha
- 呼び出し元: plugins/spec-autopilot/tests/test_spec_command.py:29
  - メモ: autopilot の cmd_init・cmd_lint・cmd_approve を差し替えて main を呼ぶ
- 呼び出し元: plugins/spec-autopilot/tests/test_goal_command.py:41
  - メモ: autopilot の cmd_approve・cmd_init を差し替えて main を呼ぶ
- 手本: plugins/spec-autopilot/tests/test_import_layers.py:89（test_diff_size_calls_a_top_level_grep_instead_of_a_nested_function。前の子が入れ子の関数をトップレベルに上げた形）
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_spec_command.py plugins/spec-autopilot/tests/test_goal_command.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_size.py -q -n auto
  - メモ: autopilot.py の subcommand・approve・light・入口の差し替え・影響範囲を回すテスト。全量は PR の CI が回す（CLAUDE.md:5）

## 変えない挙動
- テストの全量: plugins/spec-autopilot/tests/
- 承認と承認し直しの門: plugins/spec-autopilot/tests/test_advisor_approval.py
- 軽量フローの承認: plugins/spec-autopilot/tests/test_light.py
- subcommand の呼び分け: plugins/spec-autopilot/tests/test_spec_command.py

## 前提
- 目的に届く: この子の後、親の R3 の対象（deploy.py・advisor_approval.py・ladder.py・autopilot.py）の LCOM4 は全部 2 以下になり、親の R3 に届く。overnight.py・state.py の 3 は対象でないので残る
- 運用: 指標は repo の外の測る道具（refactor-metrics の skill）で測る。評価役は、手元の道具で着手の commit と tip を比べる
  - path: docs/specs/2026-11-28-metrics-refactor-goal/spec.md:85（親の spec の運用）
- 普通のやり方: LCOM4 の高いモジュールはつながりの塊ごとに分け、塊が 1 つの関数だけなら置き場を移す（親の spec の作り方の子 4）。名前で呼び分ける表は、呼ぶ関数の名前をコードに書く
  - メモ: 親の spec の作り方、この spec の ADR
- 過去: 前の子 r3-ladder・r3-deploy は、ほかの関数とつながらない関数を、呼び出し元のモジュールへ中身を変えずに移し、変える前と後の関数を並べて同じ入力の戻り値を突き合わせた。r2 の子は、入れ子の関数をトップレベルに上げた（diff_size の grep）
  - メモ: docs/specs/2026-11-30-r3-deploy/spec.md
- 前提: 測る道具の LCOM4 は、トップレベルの関数を、呼び合うか同じトップレベルの名前（関数でないもの）を使うかでつなぎ、import した名前と入れ子の関数の中の名前はつながりに数えない。autopilot.py の塊は、大きい 1 つ（76 本）と、cmd_init の塊（4 本）・cmd_active の塊（3 本）・cmd_anomalies・cmd_block・cmd_wait・main・impact.found・main_only.rev
  - 未確認: 道具の数え方は repo の外の measure.py の lcom4 を読み、塊は同じ関数で main の 9486195 の写しを数えた。repo の中では確かめられない
- 前提: main は subcommand を `globals()[f"cmd_{a.cmd}"]` で呼び分け、goal だけは goal.cmd を呼ぶ
  - path: plugins/spec-autopilot/scripts/autopilot.py:1422（呼び分け）
- 前提: テストは autopilot の cmd_ の関数を monkeypatch で差し替えてから main を呼ぶので、表は main が呼ばれたときに名前で引く
  - path: plugins/spec-autopilot/tests/test_spec_command.py:29（cmd_init・cmd_lint・cmd_approve を差し替える）
- 前提: since_of・scope_sha・human_errors は advisor_approval.py の中のほかの関数から呼ばれず、呼ぶのは autopilot.py と light.py と test_advisor_approval.py:318 だけ
  - コマンド: `grep -rn "since_of\|scope_sha\|human_errors" plugins/spec-autopilot/scripts plugins/spec-autopilot/hooks plugins/spec-autopilot/tests` → autopilot.py の 1024・1026・1032・1113・1186、light.py の 52・92、test_advisor_approval.py:318 と、advisor_approval.py の定義
- 前提: advisor_approval.py の COMMENT_BLOCK は scope_sha だけが使い、stages.py の COMMENT_BLOCK と同じ正規表現
  - path: plugins/spec-autopilot/scripts/advisor_approval.py:29（COMMENT_BLOCK）
  - path: plugins/spec-autopilot/scripts/stages.py:46（COMMENT_BLOCK）
- 前提: autopilot.py の import 先の数（scripts の 20 本）と `__import__` の形（名前が文字列だけ）を縛るテストは、cmd_approve の `import advisor_approval` が残り、表が `__import__` を使わないので変わらない。scope_sha が使う hashlib は標準ライブラリで、scripts の import 先に数えない
  - path: plugins/spec-autopilot/tests/test_import_layers.py:153（import 先 20）、plugins/spec-autopilot/tests/test_import_layers.py:165-167（`__import__` は文字列だけ）
  - path: plugins/spec-autopilot/scripts/autopilot.py:1016（`import advisor_approval, goal`）
- 前提: 測る道具は、関数の本文の字句にトップレベルの関数の名前があればつなぐので、main の表が cmd_ の関数を名前で書けば、呼ばなくても main とつながる
  - コマンド: `uv run -q --with lizard python <refactor-metrics の skill>/scripts/measure.py <写し>/plugins/spec-autopilot/scripts --json` → main の 9486195 の写しで、main の呼び分けだけを cmd_ の関数を名前で並べた表に替えると、autopilot.py の塊は 9 から 3（大きい 1 つと impact.found・main_only.rev）になった
- 前提: light.py はもう autopilot を ap として import している
  - path: plugins/spec-autopilot/scripts/light.py:25（`import autopilot as ap`）
- 前提: 着手の前の値は、autopilot.py の LCOM4 9・fan-out 20・1,426 行、advisor_approval.py の LCOM4 4・fan-out 1、light.py の fan-out 9、import の輪 0
  - コマンド: `uv run -q --with lizard python <refactor-metrics の skill>/scripts/measure.py plugins/spec-autopilot/scripts --json` → 上の値（main の 9486195 に r3-deploy の done の記録を足した bb40406 で測った）

## 作り方
この spec の ADR のとおり、中身（判定・文・順・戻り値・例外）を変えずに、呼び出しの道筋をコードに書く。main は、subcommand の名前から cmd_ の関数を引く表を main の中に書き（呼ばれたときに名前で引くので、テストの差し替えが効く）、goal は表の中で goal.cmd にする。impact の found と main_only の rev は、前の子の diff_size と同じく、トップレベルの関数に上げる。advisor_approval.py の since_of・scope_sha・human_errors は、呼び出し元の autopilot.py に中身を変えずに移し、scope_sha は stages の COMMENT_BLOCK を使う。autopilot.py の中の `advisor_approval.` と `__import__("advisor_approval")` のこの 3 つの呼び出しは autopilot.py の関数を呼び、light.py は `ap.` で呼ぶ。新しいモジュールは作らない。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | main の表で cmd_ の関数を名前で呼び、入れ子の関数をトップレベルに上げ、advisor_approval.py の 1 本ずつの 3 つを呼び出し元の autopilot.py に移す | 全部 |
| R2 | 新しい import とモジュールを足さず、light.py はもう import している autopilot から呼ぶ | 全部 |
| R3 | 中身を変えずに移し、変える前と後の関数と main を並べて同じ入力の戻り値・出力を突き合わせるテストを先に足す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 着手の commit と tip で指標の道具を回し、autopilot.py と advisor_approval.py の LCOM4 を読む | autopilot.py と advisor_approval.py の LCOM4 が 2 以下 |
| R2 | 手元で実物 | 着手の commit を前、tip を後にして、指標の前後の比べ方を回す | 悪化 0、「移しただけ」と出ない、輪が 0、autopilot.py が 1,500 行以下、light.py の fan-out が 9 以下 |
| R3 | 手元で実物 | 回帰テストと足したテストを回す。着手の commit と tip の autopilot.py・advisor_approval.py を並べて import し、since_of（phase が blocked・done・ほか、done_at が読めない）・scope_sha（コメントと空白の有無）・human_errors（phase・記録が無い・範囲が違う・同じ）の戻り値と例外を突き合わせる。着手の commit と tip で、全部の subcommand（init・lint・done・status・goal・check・approve・block・wait・resume・adopt・fail・review・rework・size・active・anomalies）を同じ一時の repo と引数で回し、出力・終了コード・エラー文を突き合わせる。全量は PR の CI で回す | 回帰テストと足したテストが通り、突き合わせた値と出力が全部同じ（時刻・パスを除く）で、テストの差分に期待の変更が無く、マージの前に CI の全量が通る |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: refactor
- 親 spec: 2026-11-28-metrics-refactor-goal
- 親の要件: R3、R5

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
