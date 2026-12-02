# handoff が回帰テストを回して state.json に記録する

- ADR: docs/adr/2026-12-02-faster-runs-regression-record.md

## 目的
人の発言:「段ごとの時間の内訳を測って改善を模索して」「マージしながら計画を全部実装して」「このセッションで出した改善で良い」。

目的の spec（docs/specs/2026-12-01-faster-runs）の R1 を受け持つ子。transcript で数えると、評価役の pytest は 30 分（評価役 8 本の 72 分のうち）で、実装役と同じ commit のテストを回し直していた。実装役の報告を信じて省く案は PR 231 の独立レビューで fail-open の high になった。この子で、テストの結果を script が commit の sha と一緒に記録する。評価役がその記録で回し直しを省くのは、次の子（親の R2）が受け持つ。できあがったら、評価役が実装役の言葉ではなく script の記録を読める。

## 要件
- R1: spec に `- 回帰テスト:` の行があり、実装役が返った後に `overnight.py handoff` が通るとき、handoff は、そのコマンドを、commit していないコードが無い HEAD で上限 540 秒（handoff 全体を Bash の上限 600 秒に収めるため。親の R1 の 600 秒より短い）で回し、sha・コマンド・終了コード・passed・failed・error の件数を state.json の handoffs の行に記録する。`- 回帰テスト:` の行が無い spec では記録しない。回したコマンドが通らなくても、時間切れでも、起動できなくても、handoff の判定（通す・止める）と終了コードは変えず、終了コードの無い記録にする。

## 非目標
- 評価役が記録を使って回し直しを省くこと（次の子が受け持つ）
- 評価役の判定の基準（pass・fail・high）を変えること
- CI の回し方を変えること
- 実装役の自己申告（報告の文）を記録に使うこと
- `- 回帰テスト:` の行が無い spec で全テストを回すこと
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/overnight.py:482-513（cmd_handoff）
  - メモ: 判定が通って handoffs の行を足すときだけ、regression.py を呼んで記録の欄を足す。overnight.py は 883 行なので回す処理は置かない
- 新規: plugins/spec-autopilot/scripts/regression.py
  - メモ: spec の `- 回帰テスト:` の行を読み、shlex で分けて shell を通さずに repo の root で回し、出力の最後の pytest の要約の行から件数を読む
- 変える: plugins/spec-autopilot/commands/autopilot.md（全体）
  - メモ: C の 3 の handoff の項に、handoff が回帰テストを回して記録することと、handoff を Bash の timeout の上限（600000 ms）で打つことを書く
- 変える: plugins/spec-autopilot/tests/test_overnight.py（全体）
  - メモ: R1 のテスト
- 変える: plugins/spec-autopilot/tests/test_overnight_equivalence.py（全体）
  - メモ: handoffs の行の形を完全一致で確かめる。回帰テストの行のある spec なら欄が増える
- 変える: plugins/spec-autopilot/tests/overnight_equivalence_expected.json（全体）
- 変える: plugins/spec-autopilot/tests/test_carry.py（全体）
  - メモ: handoff を打つテスト。回帰テストの行のある spec では handoff がテストを回すので、時間と期待を見直す
- 変える: plugins/spec-autopilot/tests/test_input_kinds.py（全体）
- 変える: plugins/spec-autopilot/tests/test_prototype_gate.py（全体）
- 変える: plugins/spec-autopilot/tests/test_tasks_comment_rows.py（全体）
- 呼び出し元: plugins/spec-autopilot/hooks/agent_gate.py:150
  - メモ: 評価役の起動の前に handoff を求める
- 呼び出し元: plugins/spec-autopilot/scripts/review_rules.py:140-155
  - メモ: 今の HEAD で閉じた handoff を求める。記録の欄は読まない
- 別の実装: plugins/spec-autopilot/scripts/autopilot.py:68
  - メモ: `- 回帰テスト:` の行があるかだけを見る正規表現。変えない
- 別の実装: plugins/spec-autopilot/scripts/autopilot.py:553-557
  - メモ: 影響範囲の節だけを、コメントを除いて読む。regression.py は同じ読み方にする
- 手本: plugins/spec-autopilot/scripts/lineup.py:67-68
  - メモ: git を timeout つきの subprocess で呼ぶ
- 同じ入力: regression
  - メモ: handoffs の行に足す欄の名前。handoffs の行を読む review_rules.py・carry.py・building.py・deploy.py は足した欄を読まない
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_agent_gate.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_overnight_equivalence.py plugins/spec-autopilot/tests/test_carry.py plugins/spec-autopilot/tests/test_input_kinds.py plugins/spec-autopilot/tests/test_prototype_gate.py plugins/spec-autopilot/tests/test_tasks_comment_rows.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py -q -n auto

## 変えない挙動
- handoff が実装役の commit と起動の記録を確かめる判定: plugins/spec-autopilot/tests/test_overnight.py
- review は今の HEAD で閉じた handoff を求める: plugins/spec-autopilot/tests/test_agent_gate.py
- テストの全量: plugins/spec-autopilot/tests/

## 前提
- 目的に届く: この子だけでは評価役の時間は減らない（記録を使うのは次の子）。handoff は実装役が返るたびに回すので、途中のタスクの記録は評価役が読まず、子 3（実装役を 1 本にする）が入るまでは時間が増える。pytest 以外のコマンドの repo でも省けず増える。量は作った後に state.json の at の差で数える。`- 回帰テスト:` の行が無い spec（新しく作る repo など）では記録が無い
- 運用: 人は今までどおり spec を承認する。main は handoff を Bash の timeout の上限（600000 ms）で打つ
  - 人の発言: 「段ごとの時間の内訳を測って改善を模索して」
- 普通のやり方: CI の結果を commit の sha に結び付けて、同じ sha では回し直さない（GitHub の status checks が head の sha ごとに結果を持つ形。https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/about-status-checks）
- 過去: PR 231 で、評価役が実装役の報告を信じて回し直しを省く案を入れ、独立レビューの high（fail-open）で外した（PR 231 の本文と commit 6d83f25 で確かめた）
- 前提: handoff は実装役の commit と起動の記録だけを確かめ、テストを回さない。判定が通ったときだけ handoffs に tip・tasks・dispatch・at の行を足す
  - path: plugins/spec-autopilot/scripts/overnight.py:482-513（cmd_handoff）
- 前提: handoff は commit していないコードがあると通さない
  - path: plugins/spec-autopilot/scripts/overnight.py:526-534（every_handoff_errors）
- 前提: 既存の repo の spec は `- 回帰テスト:` の行を持ち、新しい repo の spec は持たないことがある
  - path: plugins/spec-autopilot/scripts/autopilot.py:557-558
- 前提: Bash ツールの timeout は最大 600000 ms
  - path: plugins/spec-autopilot/agents/autopilot-implementer.md:13
- 前提: main は評価役の前に、実装役が返るたびに handoff を打つ
  - path: plugins/spec-autopilot/commands/autopilot.md:102（C の 3）

## 作り方
この spec の ADR のとおり、handoff の判定が通った後に、新しい regression.py が spec の `- 回帰テスト:` のコマンドを HEAD で回し、handoffs の行に `regression` の欄（sha・command・exit・passed・failed・error）を足す。コマンドは、影響範囲の節だけをコメントを除いて読み（autopilot.py:553-557 と同じ読み方）、shlex で分けて shell を通さずに repo の root で回し、540 秒で打ち切る（handoff 全体が Bash の上限 600 秒に収まるため）。判定が通った行を save した後に回し、回した後に state.json を load し直して欄を足す（間にほかの書き手が足した変更を上書きしない）。回した後に HEAD か作業ツリーが回す前と変わっていたら記録しない。打ち切りと起動できない（実行ファイルが無い・権限が無い）ときは exit を null にし、件数を 0 にする。件数は出力の最後の pytest の要約の行（`N passed`・`N failed`・`N error(s)`）から読み、読めなければ 0 にする。commands/autopilot.md の C の 3 に、handoff がテストを回すので Bash の timeout を上限の 600000 ms にすることを書く。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | handoff の判定が通った後に regression.py がコマンドを timeout つきで回し、pytest の要約の行から件数を読み、handoffs の行の `regression` に足す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の repo で、回帰テストが通る spec・落ちる spec・時間切れの spec（上限を小さくして）・起動できないコマンドの spec に handoff を打つテスト。`- 回帰テスト:` の無い spec と、コメントの中にだけ行がある spec も | 前の 3 つで handoffs の行に sha・コマンド・終了コード（時間切れと起動できないときは null）・件数が残り、handoff の終了コードと出力は記録の無いときと同じ。行の無い spec とコメントの中にだけ行がある spec は `regression` の欄が無い |

- 目的の確かめ: R1

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: feature
- 親 spec: 2026-12-01-faster-runs
- 親の要件: R1
- 想定する脅威: 事故（記録の sha の取り違え・テストの要約の読み違い）。state.json の偽造は防がない。回すコマンドは今の spec.md の行で、承認の後の書き換えは見ない（実装役はもともと任意のコードを書いて回せるので、handoff が回しても権限は増えない）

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
