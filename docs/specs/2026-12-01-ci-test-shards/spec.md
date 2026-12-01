# CI のテストを 4 本の job に分けて速くする

- ADR: docs/adr/2026-12-01-ci-test-shards.md

## 目的
依頼:「spec-autopilot の CI のテストを速くしたい。テストが遅い。」。PR を 6 本続けてマージしたとき、どの PR でも CI の 1 本（約 5 分）の待ちが、マージまでの時間の大きな部分を占めていた。できあがったら、PR ごとの CI の待ちが短くなり、マージまでが早くなる。テストの網羅は減らさない。

## 要件
- R1: 環境変数 `SPEC_AUTOPILOT_TEST_SHARD` が `<i>/<n>`（n は 1 以上、i は 1〜n の整数）のとき、tests の収集は、全量を n 個に分けた i 番目の分だけを回し、ほかを回さない。環境変数が無いか空のときは、全部を回す。
- R2: `SPEC_AUTOPILOT_TEST_SHARD` が R1 の形に合わない（整数でない・n が 1 未満・i が 1〜n の外）とき、pytest は値と正しい形を挙げた usage error で止まり、テストを 1 本も回さない。
- R3: n を 4 にして i を 1〜4 で回したとき、4 回の収集で残るテストの和は、環境変数が無いときの収集と同じ集合で、どのテストもちょうど 1 回だけ残る。
- R4: CI の workflow は、spec-autopilot の job を 4 本の並べて回る job に分け、各 job に `SPEC_AUTOPILOT_TEST_SHARD` を `<i>/4`（i は 1〜4）で渡し、各 job の中は今までどおり pip install の行と `python3 -m pytest plugins/spec-autopilot/tests/ -q -n auto` を回す。1 本が落ちてもほかの job を止めない。PR の CI の run 全体（作られてから終わるまで）は、直す前の pull_request の run の中央値 373 秒より短い。

## 非目標
- テストを減らす・assert を弱める・テストを消すこと
- テストが CLI を subprocess で起こすのをやめること
- scripts の import や git の呼び出しを減らす本体の直し
- pip のキャッシュ
- 手元のテストの回し方（CLAUDE.md のテストの行）を変えること
- 版数を上げること

## 影響範囲
- 変える: .github/workflows/test.yml（全体）
  - メモ: 16-31 行の job（spec-autopilot）に matrix と env を足す
- 新規: plugins/spec-autopilot/tests/conftest.py
- 新規: plugins/spec-autopilot/tests/test_shard.py
  - メモ: R1〜R3 のテスト。pytest を subprocess で `--collect-only -q` で起こし、環境変数を変えて収集の一覧を比べる
- 変える: plugins/spec-autopilot/tests/test_ci_workflow.py（全体）
  - メモ: workflow の matrix の値と、渡す環境変数の n を突き合わせるテストを足す（R4）。今のテストの期待は変えない
- 呼び出し元: なし
  - メモ: conftest.py は pytest が読む。workflow は GitHub が読む
- 同じ入力: なし
  - メモ: 新しく作る環境変数 SPEC_AUTOPILOT_TEST_SHARD を conftest.py と workflow だけが読む
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_ci_workflow.py plugins/spec-autopilot/tests/test_shard.py -q -n auto

## 変えない挙動
- workflow の pip install の版の固定と `-n auto`: plugins/spec-autopilot/tests/test_ci_workflow.py::test_workflow_pins_every_pip_installed_tool_with_double_equals、plugins/spec-autopilot/tests/test_ci_workflow.py::test_workflow_runs_pytest_in_parallel_with_n_auto
- CLAUDE.md のテストの行: plugins/spec-autopilot/tests/test_ci_workflow.py::test_claude_md_test_command_uses_n_auto_and_points_to_the_workflow_install_line
- 環境変数の無い手元の全量: plugins/spec-autopilot/tests/
  - メモ: 収集される本数が今と同じ。R3 のテスト（test_shard.py で足す）が、環境変数の無い収集と 4 本の和を突き合わせて確かめる

## 前提
- 目的に届く: CI の待ちは pytest の 1/4 ほどと job の立ち上げになる見込みで、PR ごとのマージまでが数分早くなる。4 本の中で一番遅い job が待ちを決めるので、遅いテストが 1 本の job に寄ると縮みが減る
- 運用: CI は PR と main への push で GitHub が回す。人と /autopilot は今までどおり PR の checks を待ってマージする。手元のテストは環境変数を付けずに今のまま回す
  - path: .github/workflows/test.yml:3-7（on: の pull_request と push）
  - path: CLAUDE.md:5（手元のテストの行）
- 普通のやり方: CI のテストを matrix で分けて並べて回すのは普通の方法で、GitHub Actions の matrix（docs.github.com の「Using a matrix for your jobs」）と pytest の収集の hook（pytest_collection_modifyitems）で振り分ける
- 過去: workflow は 7e83901 で道具の版を固定して `-n auto` にしたのが最後の変更。CI を分ける PR・spec は無い（`gh pr list --state all --search shard` と「CI 速」で 0 件。開いている PR 231 は実装役の agent 定義だけを変え、重ならない）
- 前提: CI の job の時間のほぼ全部が pytest の 1 段で、pip install は 5 秒
  - コマンド: `gh run view <id> --json jobs` → 直近 10 本で job 287〜467 秒、そのうち pytest 270〜457 秒。pull_request の 7 本の job の中央値 373 秒。main の run 46633525130 は pip install 5 秒・checkout 4 秒・setup-python 1 秒
- 前提: テストはほぼ全部が scripts と hooks を subprocess で起動し、1 本のテストで CLI を約 20 回起こす
  - コマンド: `python3 -m pytest -p subtrace plugins/spec-autopilot/tests/test_rollback.py::test_a_rollback_merge_on_a_command_deploy_spec_still_demands_a_check -s` → subtrace は subprocess.run と sleep を包んで時間を出す手元の plugin。CLI 21 回で合計 5.0 秒、sleep は合計 0.12 秒
- 前提: tests に conftest.py は無く、収集を変える仕組みは今は無い
  - コマンド: `ls plugins/spec-autopilot/tests | grep conftest` → 0 件
- 前提: main に branch protection は無く、必須の check の名前に頼る設定は無い
  - コマンド: `gh api repos/yamaguchi-tk/spec-autopilot/branches/main/protection` → 404 Branch not protected。`gh api repos/yamaguchi-tk/spec-autopilot/rulesets` → []
- 前提: pytest-xdist の worker は各自で収集し、全 worker の収集の結果が同じでないと止まるので、余りで決まる deselect は worker の間でそろう
  - URL: https://pytest-xdist.readthedocs.io/en/stable/how-it-works.html
- 前提: GitHub が回す公開 repo の ubuntu-latest のランナーは 4 コアで、`-n auto` は 4 worker になる
  - 未確認: CI のログは -q で worker の数を出さない。PR の CI で確かめる

## 作り方
この spec の ADR のとおり、job を matrix で 4 本に分け、conftest.py の `pytest_collection_modifyitems` で、環境変数の `<i>/<n>` から、収集したテストを nodeid で並べ替えた順の番号（0 始まり）を n で割った余りが i-1 のテストだけを残す（ランナーごとに収集の順が違っても、同じ nodeid の集合なら分け方が同じになるように）（残さないものは `config.hook.pytest_deselected` に渡す）。遅いテストはファイルにまとまっているので、ファイルごとでなく 1 本ずつ順に配って、4 本の job の重さをならす。形に合わない値は `pytest.UsageError` で止める。workflow の job は `strategy.matrix.shard: [1, 2, 3, 4]`・`fail-fast: false` にし、pytest の step に `env: SPEC_AUTOPILOT_TEST_SHARD: ${{ matrix.shard }}/4` を渡す。pip install の行と pytest のコマンドは変えない。

PR の本文には、直す前の CI の時間（上の前提の 10 本）と、この PR の CI の時間（4 本の job のそれぞれと、run の全体）を並べる。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | conftest.py の pytest_collection_modifyitems で、並べた順の番号の余りが i-1 のものだけ残し、ほかを pytest_deselected に渡す | 全部 |
| R2 | 同じ hook で値を読み、形に合わなければ値と正しい形を挙げて pytest.UsageError を上げる | 全部 |
| R3 | 余りで分けるので、i を 1〜n で回すと各テストがちょうど 1 回残る | 全部 |
| R4 | workflow の job に strategy.matrix.shard と fail-fast: false を足し、pytest の step の env に shard/4 を渡す。1 本ずつ順に配って job の重さをならす | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | `SPEC_AUTOPILOT_TEST_SHARD` を 2/3 にして test_ci_workflow.py を `--collect-only -q` で収集するテストと、環境変数の無い収集のテスト | 2/3 では、無いときの一覧の 1・4・7…番目（0 始まり）だけが残る。無いときは全部が残る |
| R2 | 手元で実物 | `abc`・`0/4`・`5/4`・`1/0`・`1/x` で pytest を起動するテスト | どれも終了コードが usage error（4）で、出力に値と `<i>/<n>` の形があり、passed の行が無い |
| R3 | 手元で実物 | tests の全量を `--collect-only -q` で、環境変数なしと 1/4〜4/4 で収集するテスト | 4 回の和が、無いときの一覧と同じ集合で、重なりが 0 |
| R4 | 手元で実物 | test.yml を読み、matrix の値と env の値と fail-fast を突き合わせるテスト。PR の CI の run を `gh run view` で読む | matrix が 1〜4 を漏れなく並べ、env の分母が matrix の本数と同じ。PR の CI で 4 本の job が全部通り、4 本の passed と skipped の合計が直す前の main の run（2997 passed・4 skipped）と同じ本数。run 全体の時間が 373 秒より短い |

- 目的の確かめ: R4

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: feature
- 想定する脅威: 事故（振り分けの誤りでテストが回らないまま CI が通る）。R2 の止め方と R3 の和の検査で防ぐ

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
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
