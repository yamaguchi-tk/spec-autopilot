# 運用の前提に出どころを書かせ、未確認の運用を承認の前に出す

- ADR: docs/adr/2026-11-29-ops-source.md

## 目的
人の発言（順に）:「ちょいちょい期待値と違う実装方法が選択されている 要件が不完全にしか満たせない実装方法になっている」「SlackOps 自動化でも発生している」。壁打ちで、F5（運用の前提の出どころ）も入れるかを問い、人は入れると答えた。完了条件は「`- 運用:` の前提に出どころ（人の発言・path・未確認）が書かれていないとき、lint が止める。未確認のものは、承認のときに先頭に出る」。

観測した事実: AWS 権限付与の SlackOps では、誰がどの手順で使うか（運用）の前提が、人の発言でも repo の事実でもなく main の推測のまま承認され、承認の後に人が作り方を差し戻した。今の `- 運用:` は値の 1 行だけで、出どころを書く場所が無い。

できあがったら、spec の `- 運用:` の前提は、どれも出どころ（人の発言・path・コマンド・URL・未確認）を持ち、未確認のもの（main の推測）は承認の前に人に見える。

## 要件
- R1: 「## 前提」の `- 運用:` の行（`なし（<理由>）` を除く）の下に、出どころの行（`  - 人の発言: 「<原文>」`・`  - path:`・`  - コマンド:`・`  - URL:`・`  - 未確認:`）が 1 本も無いとき、`CLI lint` は ERROR にする。
- R2: `- 運用:` の出どころに `未確認` の行があるとき、`CLI lint` と `CLI approve` は、その運用の前提と未確認の理由を NOTE で出す。

## 非目標
- `- 目的に届く:`・`- 普通のやり方:`・`- 過去:` の行に出どころを求めること（`- 前提:` は今の確かめ方の行のまま）
- 人の発言の原文を照合役に渡すこと（この spec に依る次の spec で扱う）
- 出どころに書いた人の発言が本当の発言と合うかを確かめること（次の spec の照合役に任せる）
- 版数を上げること（repo の CLAUDE.md の決まりどおり、マージの後に版数だけの PR で上げる）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/premises.py:5-40（check）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:76-90（PREMISE_ROWS、HOW_ROWS、PREMISE_KINDS）
- 変える: plugins/spec-autopilot/templates/spec.md（全体）
  - メモ: 前提の節の雛形の `- 運用:` の下に出どころの行を足す
- 変える: plugins/spec-autopilot/commands/autopilot.md（全体）
  - メモ: B の 1（運用の出どころを書く）と B の 4（未確認の運用を先頭に示す）
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:513
  - メモ: lint が premises.check を呼ぶ。未確認の運用の NOTE を warnings に足す
- 呼び出し元: plugins/spec-autopilot/tests/test_autopilot.py:3195-3200
  - メモ: `- 運用: 追記` の下の path を「`- 前提:` の下に無い」と ERROR にするテスト。`- 運用:` の下の path は出どころとして受けるので、挟む行を `- 運用:` 以外（`- 過去:` など）に替える
- 呼び出し元: plugins/spec-autopilot/tests/test_autopilot.py:19-67
  - メモ: GOOD_SPEC の `- 運用:` は `なし（…）` なので変えなくてよい
- 呼び出し元: plugins/spec-autopilot/tests/test_light.py:485
- 呼び出し元: plugins/spec-autopilot/tests/test_init_models.py:10
  - メモ: 2 本とも templates/spec.md を読む。雛形の運用の行が、これらのテストの検査を通る形にする
- 呼び出し元: plugins/spec-autopilot/tests/test_import_layers.py:156-159
  - メモ: autopilot.py の import の層を読む。premises の import の形を変えない
- 同じ入力: なし
- 手本: plugins/spec-autopilot/scripts/premises.py:20-30
  - メモ: 確かめ方の行を直前の `- 前提:` に結びつける形を、`- 運用:` にも借りる
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_init_models.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_goal_command.py plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py -q -n auto

## 変えない挙動
- 前提の確かめ方の行の検査: plugins/spec-autopilot/tests/test_autopilot.py::test_lint_requires_a_way_to_check_each_premise
- 前提の確かめ方の種類の受け入れ: plugins/spec-autopilot/tests/test_autopilot.py::test_lint_accepts_each_declared_way_to_check
- 前提の行の欠けの検査: plugins/spec-autopilot/tests/test_autopilot.py::test_lint_requires_each_premise_row

## 前提
- 目的に届く: 出どころは main が書くので、人の発言と書いた原文が本当の発言と違っても lint は止めない（次の spec の照合役が、人の発言の原文と見比べる）。目的に届いたかは、マージの後の 5 本の run で、承認の後に人が作り方を差し戻した回数で測るまで言えない
- 運用: main が spec を書くとき（`/autopilot` の B の 1、`/spec` の 5 の 2）に運用の出どころを書き、lint が欠けを止める。人は承認のときに、先頭に出た未確認の運用を見て、合っているかを返す。保つのは repo の持ち主で、出どころの行の形を変えるときは autopilot.py の文法・premises.py・雛形を一緒に直す
- 普通のやり方: 要件の出どころ（誰が言ったか・どの資料か）を残す要件の追跡（source traceability）。出典: https://en.wikipedia.org/wiki/Requirements_traceability
- 過去: 2026-11-28-spec-command が lint に目的の確かめの行を足し（PR #135）、今ある spec は承認し直しで行を足した。同じく、今ある spec は運用の出どころを足して示し直す
- 前提: 前提の節の行は autopilot.py の PREMISE_KINDS の許可リストで読み、確かめ方の行は premises.py が直前の `- 前提:` にだけ結びつける
  - path: plugins/spec-autopilot/scripts/autopilot.py:76-90
  - path: plugins/spec-autopilot/scripts/premises.py:17-30
- 前提: lint の NOTE（warnings）は `CLI lint` と `CLI approve` の両方の出力に出る
  - path: plugins/spec-autopilot/scripts/autopilot.py:859-865
  - path: plugins/spec-autopilot/scripts/autopilot.py:933-959

## 作り方
前提の文法（autopilot.py の PREMISE_KINDS と HOW_ROWS）に `  - 人の発言: 「<原文>」` の行を足し、premises.py が確かめ方（出どころ）の行を `- 前提:` だけでなく `- 運用:` にも結びつける。`- 運用:`（`なし（<理由>）` を除く）に出どころが無ければ ERROR、`未確認` があれば NOTE を返し、autopilot.py の lint が warnings に足す。premises.check は今 ERROR の一覧だけを返すので、NOTE を返す形に広げる。雛形と `/autopilot` の B の 1・4 を合わせる（`/spec` の 5 の 2 は B の 1 を指す）。退けた案と理由はこの spec の ADR。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 文法に `人の発言` の行を足し、premises.py が出どころの行を `- 運用:` にも結びつけて数える | 全部 |
| R2 | premises.py が `- 運用:` の下の `未確認` の行を NOTE で返し、autopilot.py の lint が warnings に足す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時 repo で `CLI init` した spec の `- 運用:` に、出どころが無いもの・`人の発言`・`path`・`未確認` があるもの・`なし（<理由>）` を書き、`CLI lint` を回す | 出どころが無いものだけ rc=1 で ERROR、ほかは通る |
| R2 | 手元で実物 | R1 の `未確認` のある spec で `CLI lint` と、人の発言の記録を置いた一時 repo で `CLI approve` を回し、出力を読む | どちらの出力にも、運用の前提と未確認の理由を含む NOTE の行がある |

- 目的の確かめ: R2

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: feature
- 依る spec: 2026-11-28-req-method-table
- 想定する脅威: なし（lint の検査を 1 つ足し、通していた spec を止める向き。人の発言の門は変えない）

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時 repo
- QA の書き込み先: 手元の一時 repo と spec のディレクトリの evidence だけ
- デプロイの起動:
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
