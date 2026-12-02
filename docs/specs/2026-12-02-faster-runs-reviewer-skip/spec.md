# 評価役は handoff の記録が今の tip で通っていれば回帰テストを回し直さない

- ADR: docs/adr/2026-12-02-faster-runs-reviewer-skip.md

## 目的
人の発言:「段ごとの時間の内訳を測って改善を模索して」「マージしながら計画を全部実装して」「このセッションで出した改善で良い」。

目的の spec（docs/specs/2026-12-01-faster-runs）の R2 を受け持つ子。前の子（docs/specs/2026-12-02-faster-runs-regression-record）で、handoff が回帰テストを回して state.json の handoffs の行の `regression` に sha・コマンド・終了コード・件数を記録する。transcript で数えると、評価役の pytest は 30 分（評価役 8 本の 72 分のうち）で、実装役と同じ commit のテストを回し直していた。できあがったら、評価役は記録が今の tip で通っているときだけ回帰テストの 1 回を省き、評価役の 1 本が短くなる。

## 要件
- R1: 今の tip で閉じた handoff の回帰テストの記録があり、記録の sha が起動の prompt で渡された tip と同じで、終了コードが 0、passed が 1 以上、failed と error が 0 のとき、評価役は spec の回帰テストのコマンドを回し直さず、その記録を証拠の実行に数える。差分で足したテストのうち記録のコマンドに入っていないもの、旧い値で引いたテスト、変異のテストは、そのときも回す。記録が無いか条件に合わないときは、今までどおり自分で回す。実装役の報告の文は使わない。

## 非目標
- 評価役の判定の基準（pass・fail・high）を変えること
- handoff の記録の形を変えること
- 実装役の自己申告（報告の文）を評価役に渡すこと
- main が記録を起動の prompt に写して渡すこと
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/agents/autopilot-reviewer.md（全体）
  - メモ: 本文の手順 2 だけ（frontmatter と出力の節は変えない）
- 変える: plugins/spec-autopilot/agents/autopilot-reviewer-fable.md（全体）
  - メモ: 本文は autopilot-reviewer.md と同じ文にする
- 変える: plugins/spec-autopilot/agents/autopilot-reviewer-xhigh.md（全体）
- 呼び出し元: plugins/spec-autopilot/commands/autopilot.md:101
  - メモ: C の 3 で評価役に spec のディレクトリと base・tip を渡す。変えない
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_ladder.py plugins/spec-autopilot/tests/test_reviewer_tools.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py -q -n auto

## 変えない挙動
- 段ごとの写しの本文が同じ: plugins/spec-autopilot/tests/test_ladder.py::test_every_rung_has_an_agent_with_the_declared_model_and_the_same_body
- テストの全量: plugins/spec-autopilot/tests/

## 前提
- 目的に届く: 評価役の検査スクリプト・ブラウザの確かめ・変異のテストの時間は減らない。`- 回帰テスト:` の行が無い spec では記録が無いので省けない
- 運用: 人は今までどおり spec を承認する。評価役は起動のたびに state.json を読む。省いた後の評価役の所要時間は、親 spec の R6 のコマンドと transcript の数え方で、前と同じ形で測る
  - 人の発言: 「段ごとの時間の内訳を測って改善を模索して」
- 普通のやり方: CI の結果を commit の sha に結び付けて、同じ sha では回し直さない（GitHub の status checks が head の sha ごとに結果を持つ形。https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/about-status-checks）
- 過去: PR 231 で、評価役が実装役の報告を信じて回し直しを省く案を入れ、独立レビューの high（fail-open）で外した（PR 231 の本文と commit 6d83f25 で確かめた）
- 前提: 評価役は spec の回帰テストのコマンドを毎回自分で 1 回回す
  - path: plugins/spec-autopilot/agents/autopilot-reviewer.md:18
- 前提: 評価役の起動の prompt には spec のディレクトリと base・tip が渡り、評価役は Read で state.json を読める
  - path: plugins/spec-autopilot/commands/autopilot.md:101（C の 3）
- 前提: handoff の記録の `regression` の欄は前の子が足す（この spec の着手の時点で、依る spec の先端にある）
  - path: docs/specs/2026-12-02-faster-runs-regression-record/spec.md:11（regression.py は依る spec の先端で作る）

## 作り方
この spec の ADR のとおり、評価役 3 本の手順 2 に、state.json の handoffs の最後の行の `regression` を読み、R1 の条件のときだけ回帰テストのコマンドを回し直さず、記録を `cmd: state.json の regression（<sha>）を tip と照合して回帰テストを省いた` の形（CLI check の読む `cmd:` の形）で証拠の実行に書く文を足す。条件に合わないとき・記録が無いときは今の文のまま回す。足したテスト・旧い値のテスト・変異のテストを回す文は今のまま残す。3 本の本文は同じ文にする。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 評価役 3 本の手順 2 に、state.json の最後の handoff の `regression` が tip と同じで通っているときだけ回し直さない条件を書く | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 評価役 3 本の差分を読み、test_ladder を回す。通る記録・sha が違う記録・passed が 0 の記録を入れた一時の state.json で評価役を 1 本ずつ回し、回帰テストを回したかを transcript で見る | 省く条件が記録の欄（sha が tip と同じ・exit 0・passed 1 以上・failed と error 0）だけで決まり、足したテスト・旧い値のテスト・変異のテストは回す文があり、実装役の報告の文を使わない。3 本の本文が同じ |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: feature
- 親 spec: 2026-12-01-faster-runs
- 親の要件: R2
- 依る spec: 2026-12-02-faster-runs-regression-record
- 想定する脅威: 事故（記録の sha の取り違えで、評価役が落ちるテストを回し直さない）。state.json の偽造は防がない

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
