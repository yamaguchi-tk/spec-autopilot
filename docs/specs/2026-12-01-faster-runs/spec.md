# /autopilot の 1 本の spec の待ち時間を減らす（テストの回し直し・遅いテスト・実装役の起動し直し）

- ADR: docs/adr/2026-12-01-faster-runs.md

## 目的
人の発言:「段ごとの時間の内訳を測って改善を模索して」「マージしながら計画を全部実装して」「このセッションで出した改善で良い」。

transcript で、同じセッションで回した spec 5 本（subagent 26 本）の段ごとの時間を数えた。実装役と評価役の時間 156 分のうち 47%（74 分・97 回）が pytest だった。評価役の pytest は 30 分で、実装役と同じ commit でテストを回し直していた。この repo の全量のテストは `-n auto` で約 8 分（2,943 件）で、遅いテストは 1 件で script を十数回 subprocess で起動していた（test_lineup で 1 件 10〜13 秒）。実装役は既存の repo の M 以上でタスクごとに起動し直し、spec 1 本で 4〜7 回起動していた。実装役が回帰テストの一式を途中で回さない直し（案 1）は PR 231 でマージ済み。利用者は PR 231 で一度「案1だけにする」と狭め、その後「このセッションで出した改善で良い」で残りの案（評価役の回し直し・テストの呼び方・実装役の本数）に広げた。

できあがったら、評価役が実装役と同じ commit のテストを回し直す時間と、テストそのものの時間と、実装役の起動し直しの時間が減り、1 本の spec の承認から PR までが短くなる。どれだけ減ったかは、作った後に同じ数え方で測る。

## 要件
- R1: spec に `- 回帰テスト:` の行があり、実装役が返った後に `overnight.py handoff` が通るとき、handoff は、そのコマンドを、commit していないコードが無い HEAD で上限 600 秒で回し、sha・コマンド・終了コード・passed・failed・error の件数を state.json に記録する。`- 回帰テスト:` の行が無い spec では記録しない。回したコマンドが通らなくても、時間切れでも、handoff の判定（通す・止める）は変えない（時間切れは終了コードの無い記録にする）。
- R2: R1 の記録が評価役に渡され、記録の sha が渡された tip と同じで、終了コードが 0、passed が 1 以上、failed と error が 0 のとき、評価役は spec の回帰テストのコマンドを回し直さず、その記録を証拠の実行に数える。差分で足したテストのうち記録のコマンドに入っていないもの、旧い値で引いたテスト、変異のテストは、そのときも回す。記録が無いか条件に合わないときは、今までどおり自分で回す。実装役の報告の文は使わない。
- R3: この repo のテストのうち、CLI と hook を subprocess で起動するテストで時間の長いもの（まず test_lineup.py）は、入口（`__main__`・引数の読み取り・環境変数・終了コード・hook の stdin と stdout）を確かめるテストを入口ごとに subprocess のまま少数残し、ほかは R4 で測る所要時間が減る形に変える。変えたテストは、同じ入力に同じ終了コードと出力を確かめる。
- R4: R3 の前と後で、変えたテストのファイルの所要時間と全量の所要時間を、同じ機械で続けて測り、spec のディレクトリの evidence に残す。変えたファイルで所要時間が減らないなら、そのファイルの書き換えを外す。
- R5: 既存の repo の大きさ M 以上の spec で、main は実装役を spec 1 本につき 1 本起動し、tasks.md のタスクを全部受け持たせる。評価役の high の直しで渡し直すときも、受け持つタスクの番号を渡して 1 本で直させる。`NIGHT dispatch` と handoff と段の上げ方は、複数のタスクを 1 本に渡す形で今のまま動く。
- R6: R5 の前と後で、実装役の起動の回数・承認から done までの時間・実装の直後の評価役の high の数を、spec の state.json（dispatches・handoffs・reviews）から 1 本のコマンドで数えられ、そのコマンドを commands/autopilot.md の C の 6 の報告の手順に書く。

## 非目標
- 評価役の判定の基準（pass・fail・high）を変えること
- CI の回し方を変えること
- 実装役の自己申告（報告の文）を評価役に渡すこと（PR 231 の独立レビューで fail-open の high になった）
- test_lineup.py 以外のテストのファイルを、R4 で効果を測る前に書き換えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/overnight.py:482-513（cmd_handoff）
  - メモ: R1。テストを回す関数は overnight.py に置かず、新しいモジュールに置く（overnight.py は 883 行）
- 新規: plugins/spec-autopilot/scripts/regression.py
- 変える: plugins/spec-autopilot/agents/autopilot-reviewer.md（全体）
  - メモ: R2。本文の手順 2 だけ（frontmatter と出力の節は変えない）。写しの 2 本も同じ文にする
- 変える: plugins/spec-autopilot/agents/autopilot-reviewer-fable.md（全体）
- 変える: plugins/spec-autopilot/agents/autopilot-reviewer-xhigh.md（全体）
- 変える: plugins/spec-autopilot/commands/autopilot.md（全体）
  - メモ: C の 2（R5）と C の 3 の評価役に渡すもの（R2）
- 変える: plugins/spec-autopilot/tests/test_lineup.py（全体）
  - メモ: R3
  - メモ: R3。同じプロセスで呼ぶ道具は test_lineup.py の中に置く（test_autopilot.py の run は 37 ファイルが読むので、R4 の前に変えない）
- 変える: plugins/spec-autopilot/tests/test_overnight.py（全体）
  - メモ: R1 のテスト
- 変える: plugins/spec-autopilot/tests/test_overnight_equivalence.py（全体）
  - メモ: handoffs の行の形を完全一致で確かめる。R1 で欄が増える
- 変える: plugins/spec-autopilot/tests/overnight_equivalence_expected.json（全体）
- 変える: plugins/spec-autopilot/tests/test_carry.py（全体）
  - メモ: handoff を打つテスト。回帰テストの行のある spec では handoff がテストを回すので、時間と期待を見直す
- 変える: plugins/spec-autopilot/tests/test_input_kinds.py（全体）
- 変える: plugins/spec-autopilot/tests/test_prototype_gate.py（全体）
- 変える: plugins/spec-autopilot/tests/test_tasks_comment_rows.py（全体）
- 呼び出し元: plugins/spec-autopilot/hooks/agent_gate.py:150
  - メモ: 評価役の起動の前に handoff を求める
- 呼び出し元: plugins/spec-autopilot/scripts/review_rules.py:140-155
  - メモ: 今の HEAD で閉じた handoff を求める
- 手本: plugins/spec-autopilot/tests/test_lineup.py:22-26（line）
- 手本: plugins/spec-autopilot/scripts/lineup.py:67-68
  - メモ: git を timeout つきの subprocess で呼ぶ
- 同じ入力: handoffs、dispatches、回帰テスト
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_agent_gate.py plugins/spec-autopilot/tests/test_ladder.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_overnight_equivalence.py plugins/spec-autopilot/tests/test_carry.py plugins/spec-autopilot/tests/test_input_kinds.py plugins/spec-autopilot/tests/test_prototype_gate.py plugins/spec-autopilot/tests/test_tasks_comment_rows.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_reviewer_tools.py -q -n auto
  - メモ: 子ごとに、変えるファイルを読むテストに絞る。全量は締めに 1 回と PR の CI で回す（CLAUDE.md:5）

## 変えない挙動
- handoff が実装役の commit と起動の記録を確かめる判定: plugins/spec-autopilot/tests/test_overnight.py
- review は今の HEAD で閉じた handoff を求める: plugins/spec-autopilot/tests/test_agent_gate.py
- 段ごとの写しの本文が同じ: plugins/spec-autopilot/tests/test_ladder.py::test_every_rung_has_an_agent_with_the_declared_model_and_the_same_body
- テストの全量: plugins/spec-autopilot/tests/

## 前提
- 目的に届く: 3 つとも入れても、評価役の検査スクリプト・ブラウザの確かめ・CI の待ちの時間は減らない。R3 は test_lineup.py の効果を測ってから広げるので、全量の時間はこの spec では一部しか減らない
- 運用: 人は今までどおり spec を承認する。R5 の効果は、main が done の報告で R6 のコマンドの出力を書き、人がそれを読む
  - 人の発言: 「段ごとの時間の内訳を測って改善を模索して」
- 普通のやり方: CI の結果を commit の sha に結び付けて、同じ sha では回し直さない（GitHub の status checks が head の sha ごとに結果を持つのと同じ形。https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/about-status-checks）
- 過去: PR 231 で、評価役が実装役の報告を信じて回し直しを省く案を入れ、独立レビューの high（fail-open）で外した。テストを同じプロセスで呼ぶ案は docs/adr/2026-11-26-test-time.md で退けてあり、利用者がこの会話で進めると決めた
- 前提: テストを同じプロセスで呼ぶ案は、入口の確かめが抜けるとして退けてある
  - path: docs/adr/2026-11-26-test-time.md:15
- 前提: 新しい repo の spec は `- 回帰テスト:` を持たないことがあり、handoff が回すコマンドを決める場所は spec のほかに無い
  - path: plugins/spec-autopilot/scripts/autopilot.py:557-558
- 前提: 朝の報告と runs.jsonl は、実装役の起動の回数も時間も持たない。state.json は dispatches・handoffs・reviews を持つ
  - path: plugins/spec-autopilot/scripts/runlog.py:53-57、plugins/spec-autopilot/scripts/morning.py:117-139
- 前提: handoff は実装役の commit と起動の記録だけを確かめ、テストを回さない
  - path: plugins/spec-autopilot/scripts/overnight.py:482-513（cmd_handoff）
- 前提: 評価役は spec の回帰テストのコマンドを毎回自分で 1 回回す
  - path: plugins/spec-autopilot/agents/autopilot-reviewer.md:18
- 前提: 既存の repo の M 以上は、実装役をタスクごとに 1 本、順に起動する
  - path: plugins/spec-autopilot/commands/autopilot.md:99
- 前提: テストは CLI を `subprocess.run([sys.executable, CLI, ...])` で起動する
  - path: plugins/spec-autopilot/tests/test_autopilot.py:76-81（run）、plugins/spec-autopilot/tests/test_lineup.py:22-26（line）
- 前提: 全量のテストは `-n auto` で約 8 分、test_lineup.py の遅いテストは 1 件 10 秒を超える
  - コマンド: `python3 -m pytest plugins/spec-autopilot/tests/ -q -n auto` → 2943 passed in 473.07s
  - コマンド: `python3 -m pytest plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_lineup.py -q -n auto --durations=15` → 最も遅い 15 件が test_lineup で 10.64〜13.18 秒

## 作り方
この spec の ADR のとおり、3 つを別の子にし、承認の後に子へ分けて 1 本ずつ回す（依る spec は持たず、前の子のマージの後に main から着手する）。

- 子 1（M）: R1・R2。handoff が回帰テストを回して記録する（新しい `scripts/regression.py`）。main は評価役の起動の prompt に、state.json の記録の欄を写して渡す。評価役の手順 2 と commands/autopilot.md の C の 3 に、記録を使う条件を書く
- 子 2（M）: R3・R4。test_lineup.py の中に、CLI の main を同じプロセスで呼ぶ道具を置き、入口のテストを残してほかをその道具に替え、前と後の時間を測る。docs/adr/2026-11-26-test-time.md の退けた案を覆す理由を子の ADR に書く
- 子 3（M）: R5・R6。commands/autopilot.md の C の 2 で、既存の repo の M 以上も実装役を 1 本にする。state.json から起動の回数・時間・high を数える CLI（`overnight.py report` の 1 行に足すか、新しいサブコマンド）を置き、C の 6 の報告に書く

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | handoff の最後で regression.py が回帰テストのコマンドを timeout つきで回し、pytest の要約の行から件数を読み、state.json の handoffs の行に足す | 全部 |
| R2 | 評価役の手順 2 に、渡された記録で回し直しを省く条件を書き、C の 3 で main が state.json の記録を渡す | 全部 |
| R3 | test_lineup.py の中に同じプロセスで main を呼ぶ道具を置き、入口ごとの subprocess のテストを残す | 全部 |
| R4 | 前と後を続けて測り、evidence に残す | 全部 |
| R5 | C の 2 の分け方の文を、既存の repo の M 以上も 1 本にする文に変える | 全部 |
| R6 | state.json の dispatches・handoffs・reviews から数える CLI を置き、C の 6 に書く | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の repo で、回帰テストの通る spec・落ちる spec・時間切れの spec に handoff を打つテスト。`- 回帰テスト:` の無い spec も | 前の 3 つで state.json に sha・コマンド・終了コード（時間切れは無し）・件数が残り、判定は今のまま。行の無い spec は記録が無い |
| R2 | 手元で実物 | 評価役 3 本と commands/autopilot.md の差分を読み、記録の sha が tip と違う・終了コードが 0 でない・passed が 0 の形で省かない条件が書いてあるか | 省く条件が記録の欄だけで決まり、実装役の報告の文を使わない |
| R3 | 手元で実物 | 変えた test_lineup.py を回す | 全部通り、入口ごとの subprocess のテストが残る |
| R4 | 手元で実物 | 前と後の時間を同じ機械で続けて測る | evidence に両方の時間がある。減らないファイルは書き換えを外してある |
| R5 | 手元で実物 | commands/autopilot.md の差分を読む | 既存の repo の M 以上も 1 本にする文になっている |
| R6 | 手元で実物 | dispatch・handoff・review を記録した一時の spec に、数えるコマンドを回すテスト | 起動の回数・時間・high の数が出る |

- 目的の確かめ: R4

## 制約
- 予算: 240 分
- 大きさ: L
- playbook: feature、refactor
- 想定する脅威: 事故（記録の sha の取り違え・テストの要約の読み違いで、評価役が落ちるテストを回し直さない）。state.json の偽造は防がない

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
