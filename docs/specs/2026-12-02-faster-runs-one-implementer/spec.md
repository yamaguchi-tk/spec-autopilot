# 既存の repo の M 以上も実装役を spec 1 本につき 1 本にし、起動の回数と時間を数える

- ADR: docs/adr/2026-12-02-faster-runs-one-implementer.md

## 目的
人の発言:「段ごとの時間の内訳を測って改善を模索して」「マージしながら計画を全部実装して」「このセッションで出した改善で良い」。

目的の spec（docs/specs/2026-12-01-faster-runs）の R5・R6 を受け持つ子。transcript で数えると、実装役は既存の repo の M 以上でタスクごとに起動し直し、spec 1 本で 4〜7 回起動していた。起動のたびに spec とコードを読み直す。前の子（regression-record）で、handoff が実装役の返るたびに回帰テストを回すようになり、途中のタスクの handoff の分だけ時間が増えている。できあがったら、実装役の起動が spec 1 本につき 1 回になり、その前と後を state.json から 1 本のコマンドで数えて比べられる。

## 要件
- R1: 既存の repo の大きさ M 以上の spec で、commands/autopilot.md の手順は、main に実装役を spec 1 本につき 1 本起動させ、tasks.md のタスクを全部受け持たせる。評価役の high の直しで渡し直すときも、直すタスクの番号を渡して 1 本で直させる。`NIGHT dispatch` と handoff と段の上げ方は、複数のタスクを 1 本に渡す今の形のまま使う。
- R2: spec のディレクトリを 1 つ以上渡すと、新しいコマンドは spec ごとに 1 行、実装役の起動の回数、承認から done まで（done でなければ今まで）の分数（done の報告と同じく確かめ待ちの時間を除く）、最初の評価役の high の数、評価役の巡の数を出す。承認し直した spec は、前の巡も足して数える。state.json が無い・読めない spec と、承認していない spec は、その行に理由を出し、ほかの spec の行は出す。commands/autopilot.md の C の 6 の報告の手順に、このコマンドの出力を報告に書くことを書く。

## 非目標
- 新しく作る repo と大きさ S の実装の分け方を変えること（今も 1 本）
- `NIGHT dispatch`・handoff・段の上げ方のコードを変えること
- runs.jsonl と朝の報告に欄を足すこと
- 実装役の agent 定義を変えること
- 版数を上げること
- 段ごと（実装・評価・CI）の時間の内訳を出すこと（親 spec の計測で済んでいる。この子は起動の回数と分数だけを出す）

## 影響範囲
- 変える: plugins/spec-autopilot/README.md（全体）
  - メモ: 利用者が使う CLI の表（29-38 行）に stats.py の行を足す
- 変える: plugins/spec-autopilot/commands/autopilot.md（全体）
  - メモ: A の 3 の大きさの表の M の「実装」の列（59 行）、C の 2 の実装役の分け方（99 行）、C の 6 の報告（113 行）
- 新規: plugins/spec-autopilot/scripts/stats.py
  - メモ: state.json を読むだけで書かない。標準ライブラリだけを使う
- 新規: plugins/spec-autopilot/tests/test_stats.py
- 呼び出し元: なし
- 手本: plugins/spec-autopilot/scripts/runlog.py:19
  - メモ: active_min が承認から終わりまでの分を、history の巡を足し paused_sec を引いて数える。分数はこれを使う
- 同じ入力: dispatches、review_launches
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_stats.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py plugins/spec-autopilot/tests/test_import_layers.py -q -n auto

## 変えない挙動
- dispatch・handoff の判定: plugins/spec-autopilot/tests/test_overnight.py
- 承認から done までの分の数え方: plugins/spec-autopilot/tests/test_runlog.py

## 前提
- 目的に届く: 実装役の起動が減っても、評価役と CI の待ちは減らない。効果（承認から done までの分数）は、この子のマージの後に回した spec で R2 のコマンドで数える
- 運用: main が done の報告に R2 のコマンドの出力を書き、人がそれを読んで前と後を比べる
  - 人の発言: 「段ごとの時間の内訳を測って改善を模索して」
- 普通のやり方: なし（agent の起動の分け方は、この plugin の手順書が決める。比べる外の例が無い）
- 過去: 目的の spec の計測で、既存の repo の M 以上の spec 1 本につき実装役を 4〜7 回起動していた（transcript を数えた）
- 前提: 既存の repo の M 以上は、実装役をタスクごとに 1 本、順に起動する
  - path: plugins/spec-autopilot/commands/autopilot.md:99
- 前提: dispatch は複数のタスクを 1 本の実装役に渡せる（`--task` を並べる）
  - path: plugins/spec-autopilot/scripts/overnight.py:297-315（dispatch が a.task を dispatches の tasks に積む）、plugins/spec-autopilot/scripts/overnight.py:861（--task は append）
- 前提: 承認し直すと、前の巡の dispatches・handoffs・reviews・approved_at・done_at は history に移る。blocked からの承認し直しで dispatch を持ち越すと、同じ dispatch が history と最上位の両方に残る。history には reviews・dispatches を持たない行（lineup の block・wait・blocked の行）もある。queued の spec は approved_at が None
  - path: plugins/spec-autopilot/scripts/building.py:38-50、plugins/spec-autopilot/tests/test_carry.py:85-86、plugins/spec-autopilot/scripts/lineup.py:44-47
- 前提: state.json は dispatches（at・tasks）、handoffs、reviews（high・at）、review_launches、approved_at、done_at を持つ
  - コマンド: `python3 -c "import json; print(list(json.load(open('docs/specs/2026-12-02-faster-runs-regression-record/state.json'))))"` → dispatches・handoffs・reviews・review_launches・approved_at・done_at を含む

## 作り方
この spec の ADR のとおり、commands/autopilot.md の 3 か所の文を、既存の repo の M 以上も実装役を 1 本にする文に変える。表の M の「実装」の列は「全要件を受け持つ実装役 1 本」にし、C の 2 の「既存の repo の M 以上はタスクごとに 1 本を順に」を「タスクを全部 1 本に渡す（`NIGHT dispatch <dir> --task T1 --task T2 …`）」にする。評価役の high の直しは、直すタスクの番号だけを dispatch して 1 本で直させる（今の手順のまま）。

数えるコマンドは新しい scripts/stats.py に置く（overnight.py は 880 行を超えるので足さない）。`python3 stats.py <dir>...` で spec ごとに 1 行、`<slug>\t実装役 <n> 回\t<分> 分\t最初の high <n>\t巡 <n>` を出す。入力は state.json の dispatches・reviews と、承認・done の時刻。history と最上位の行は .get で読み、欄が無ければ空とみなす。起動の回数は history の巡と最上位の dispatches を合わせ、base と at が同じ行は 1 回に数える（出力の語は「実装役 <n> 回（dispatch の数）」）。分数は runlog.active_min で、最上位の終わりは done_at、無ければ blocked.at、どちらも無ければ今にする。最初の high は、history（並びの順）と最上位のうち reviews が空でない最初の巡の最初の行の high の数で、reviews が 1 行も無ければ「なし」と出す。巡は history と最上位の reviews の数の和。approved_at が無い spec は「承認していない」の行にする。README の CLI の表に stats.py の行を足す。C の 6 に、done の報告でこの出力を書くと足す。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | commands/autopilot.md の表の M の行と C の 2 の文を、タスクを全部 1 本に渡す文に変える | 全部 |
| R2 | 新しい scripts/stats.py が state.json から spec ごとに 1 行を出し、C の 6 に書く | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | commands/autopilot.md の差分を読む | 既存の repo の M 以上も実装役を 1 本にし、タスクを全部渡す文になっていて、タスクごとに起動する文が残っていない |
| R2 | 手元で実物 | dispatch・handoff・review を記録した一時の state.json、dispatch を持ち越して承認し直した state.json、done でない spec・state.json の無い spec に、コマンドを回すテスト | spec ごとに起動の回数・分数・最初の high・巡が出て、読めない spec は理由の行になり、ほかの行は出る |

- 目的の確かめ: R2

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: feature
- 親 spec: 2026-12-01-faster-runs
- 親の要件: R5、R6
- 想定する脅威: 事故（数え方の誤りで、効果を読み違える）。stats.py は state.json を読むだけで書かない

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
