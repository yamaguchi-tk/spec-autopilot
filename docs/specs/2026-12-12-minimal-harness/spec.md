# spec-autopilot を必要なものだけの最小版（0.2.0）に作り直す

- ADR: docs/adr/2026-12-12-minimal-harness.md

## 目的
spec-autopilot は LLM の工程と手順を足し続け、遅く・止まりやすくなった。runs.jsonl の 352 本で、マージ後の手戻りは 5 本（1.4%）と品質は足りている一方、自走の時間の中央値は 50→59 分、block の率は 16→27% に増え、block の理由 351 件の約 69% が承認・lint・記録の手続きだった。人の発言は「外しちゃって良い。社内ツールにしか使ってない」「徐々に外していくと GDD と同じような沼にはまる。理想的なフローなりハーネスにするには？の観点で、必要な内容だけ組み込みたい」。できあがると、spec 1 枚の承認 → 受入テストの lock → 実装役 1 体 → 機械の check → 評価役 1 回 → マージ、だけで回り、出口は決定論の check が決める。

## 要件
- R1: spec.md に `## 目的`・`## 要件`・`## 物差し`・`## 自走の範囲` のどれかの節が無いか、`## 要件` の R<n> に対応する `- R<n>:` の行が `## 物差し` に無いとき、`autopilot.py lint` は節か番号を ERROR に出して rc 1 で終わる。spec の大きさ（要件の数・変更の行数）では ERROR も NOTE も出さない。
- R2: `autopilot.py approve <dir>` は、`--by human`（UserPromptSubmit の記録の、spec.md の最後の変更より後の人の発言がある）か `--by-advisor`（spec のディレクトリの advisor.md に fable-advisor の `承認: 可` の行がある）のときだけ state.json に承認を記録して rc 0 で終わり、それ以外は理由を ERROR に出して rc 1 で終わる。advice-checker の記録は読まない。
- R3: 承認の後の `autopilot.py lock <dir>` は、物差しの spec（docs/specs/2026-12-11-deterministic-ruler）の R2〜R4 と同じ条件で、受入テストが HEAD で落ちることを確かめて守るファイルとコマンドを記録するか、ERROR で rc 1 を返す。
- R4: `autopilot.py check <dir>` は、受入テストのコマンドを HEAD で回し、守るファイルの lock からの変化、逃げ道の文字列の増加（物差しの spec の R9 と同じ文字列）、PR の CI（`gh pr checks` が全部 pass）、評価役の記録（R6）を見て、どれかが満たされなければ要件の番号かパスと、機械の出力（終了コード・最後の 20 行・CI の check の名前）を ERROR に出して rc 1 で終わり、全部満たせば HEAD の sha と一緒に green を記録して rc 0 で終わる。
- R5: 承認済みで done でない spec がある worktree で Stop hook が動いたとき、hook は state.json の green の記録だけを読み、今の HEAD の green が無ければ「`autopilot.py check <dir>` を打つ」と block を返し、受入テストも LLM も起動しない。
- R6: `autopilot.py review <dir> --high <件数>` は評価役の 1 回の結果を記録する。high が 0 なら評価の済みを記録し、high が 1 以上の記録が 2 回目になったとき、state.json を blocked にして「人に戻す」と出す。check は、最後の commit より後に high 0 の評価の記録が無ければ ERROR を出す。
- R7: 範囲が「マージまで」か「マージ・デプロイ・QA まで」の spec で check が rc 0 を返した後、`autopilot.py merge <dir>` は `gh pr merge` を打ち、マージの記録を runs.jsonl に版数つきで書く。範囲が「PR まで」か、check の green が今の HEAD に無いとき、merge は ERROR で rc 1 を返し、マージしない。
- R8: 0.2.0 の plugin を読むとき、agents/ は autopilot-implementer.md・autopilot-reviewer.md・fable-advisor.md の 3 つだけで、hooks/hooks.json は Stop と UserPromptSubmit と SessionStart だけを持ち、scripts/ には照合役・advice-checker・梯子・変異テスト・反証探し役・軽量フロー・大きさの判定・playbook・park・夜の見回りの script が無い。
- R9: commands・agents・references の各 md は 4,000 字以内、その合計は 16,000 字以内、SessionStart の hook が入れる文は 800 字以内で、context-budget.json のテストが超えたら落ちる。
- R10: `## 物差し` の節が無い spec（0.1.x で承認した spec）を lint・approve・check に渡したとき、autopilot.py は「0.1.55 の tag で終えるか、新しい形で書き直す」と ERROR に出して rc 1 で終わる。
- R11: plugin.json の version は 0.2.0 で、marketplace.json の description は plugin.json と同じで、plugins/spec-autopilot/README.md の変更点に、0.2.0 で外したもの・0.1.55 に戻す方法・旧形式の spec の扱いがあり、origin に tag `v0.1.55` が 0.1.55 の版上げの commit（194b8bd7）を指して在る。
- R12: autopilot.py が runs.jsonl に done・block の行を書くとき、行に `version`（plugin.json の版数）と承認からの分数を持たせる。
- R13: 範囲が「マージ・デプロイ・QA まで」の spec でマージを記録した後に `autopilot.py qa <dir>` を打ったとき、autopilot.py は、`- デプロイの確かめ:` に書いた workflow のマージの commit での実行を `gh run list` で読み、どれかが失敗したら workflow の名前と URL を ERROR に出して rc 1、まだ終わっていなければ「待つ」と出して rc 3 で終わる。全部成功したら `## 物差し` の `- QA:` のコマンドを回し、0 以外で終わったコマンドごとにコマンド・終了コード・出力の最後の 20 行を ERROR に出して rc 1、全部 0 なら done を記録して rc 0 で終わる。`- デプロイの起動:` が「なし（マージした commit で QA）」なら workflow を待たずに QA のコマンドを回す。
- R14: check が `gh pr checks` を読んだとき、CI がまだ走っている（pending）なら ERROR ではなく「CI を待つ」と出して rc 3 で終わり、その HEAD の待ちを state.json に記録する。Stop hook は、今の HEAD の待ち（CI か R13 のデプロイ）の記録があれば block しない。

## 物差し
- R1: `python3 -m pytest plugins/spec-autopilot/tests/test_min_lint.py -q`（前から通る）
- R2: `python3 -m pytest plugins/spec-autopilot/tests/test_min_approve.py -q`（前から通る）
- R3: `python3 -m pytest plugins/spec-autopilot/tests/test_min_lock.py -q`（前から通る）
- R4: `python3 -m pytest plugins/spec-autopilot/tests/test_min_check.py -q`（前から通る）
- R5: `python3 -m pytest plugins/spec-autopilot/tests/test_min_stop.py -q`（前から通る）
- R6: `python3 -m pytest plugins/spec-autopilot/tests/test_min_review.py -q`（前から通る）
- R7: `python3 -m pytest plugins/spec-autopilot/tests/test_min_merge.py -q`（前から通る）
- R8: `python3 -m pytest plugins/spec-autopilot/tests/test_min_layout.py -q`（前から通る）
- R9: `python3 -m pytest plugins/spec-autopilot/tests/test_context_budget.py -q`（前から通る）
- R10: `python3 -m pytest plugins/spec-autopilot/tests/test_min_lint.py -q -k old_format`（前から通る）
- R11: `python3 -m pytest plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py -q`（前から通る）
- R12: `python3 -m pytest plugins/spec-autopilot/tests/test_min_runlog.py -q`（前から通る）
- R13: `python3 -m pytest plugins/spec-autopilot/tests/test_min_qa.py -q`
- R14: `python3 -m pytest plugins/spec-autopilot/tests/test_min_ci_wait.py -q`
- 守る: plugins/spec-autopilot/tests/test_min_*.py、plugins/spec-autopilot/tests/test_context_budget.py、plugins/spec-autopilot/tests/context-budget.json、.github/workflows/*.yml
- 逃げ道の許可: plugins/spec-autopilot/scripts/ruler.py（逃げ道の文字列の一覧そのものを持つ。207 行の lambda の E731）、plugins/spec-autopilot/agents/*.md（逃げ道の語を説明する文）、plugins/spec-autopilot/commands/*.md（逃げ道の語を説明する文）、plugins/spec-autopilot/templates/spec.md（逃げ道の語を説明する文）、plugins/spec-autopilot/hooks/*.py（sys.path の後の import の E402 と、hook を黙らせない広い except の BLE001）、plugins/spec-autopilot/scripts/core.py（hook を黙らせない広い except の BLE001）、plugins/spec-autopilot/tests/*.py（fixture の import の F401・E402 と、逃げ道の検査の入力）

## 非目標
- 照合役・advice-checker・評価役の梯子・変異テスト・反証探し役（Stop hook の counter-evidence）・軽量フロー・大きさの判定・playbook・park・夜の見回り・手順の md の大半を残すこと
- 0.1.x の形式の spec を新版で読む互換の層
- 別の plugin として並べて出すこと
- デプロイの起動とロールバックの自動化（デプロイはマージで自動の workflow を待つだけにする。人の発言「QAは欲しい」で、デプロイ後の QA は残す）

## 影響範囲
- 新規: plugins/spec-autopilot/tests/test_min_lint.py
- 新規: plugins/spec-autopilot/tests/test_min_approve.py
- 新規: plugins/spec-autopilot/tests/test_min_lock.py
- 新規: plugins/spec-autopilot/tests/test_min_check.py
- 新規: plugins/spec-autopilot/tests/test_min_stop.py
- 新規: plugins/spec-autopilot/tests/test_min_review.py
- 新規: plugins/spec-autopilot/tests/test_min_merge.py
- 新規: plugins/spec-autopilot/tests/test_min_qa.py
- 新規: plugins/spec-autopilot/tests/test_min_ci_wait.py
- 新規: plugins/spec-autopilot/tests/test_min_layout.py
- 新規: plugins/spec-autopilot/tests/test_min_runlog.py
- 変える: plugins/spec-autopilot/scripts/autopilot.py（全体）
  - メモ: 1 本目の PR で新しい形に書き直す。stages・state・carry・regression への依存は、lock・check に要る分だけを新しい小さい module に移す
- 変える: plugins/spec-autopilot/hooks/stop.py（全体）
- 変える: plugins/spec-autopilot/hooks/session_start.py（全体）
- 変える: plugins/spec-autopilot/hooks/hooks.json（全体）
- 変える: plugins/spec-autopilot/agents/autopilot-implementer.md（全体）
- 変える: plugins/spec-autopilot/agents/autopilot-reviewer.md（全体）
- 変える: plugins/spec-autopilot/agents/fable-advisor.md（全体）
- 変える: plugins/spec-autopilot/commands/autopilot.md（全体）
- 変える: plugins/spec-autopilot/commands/spec.md（全体）
  - メモ: 2 本目の PR で 4,000 字以内に書き直す（今 5,245 字）
- 変える: plugins/spec-autopilot/commands/setup.md（全体）
  - メモ: 2 本目の PR で、新版に要る設定だけに書き直す
- 変える: plugins/spec-autopilot/templates/spec.md（全体）
- 変える: plugins/spec-autopilot/tests/context-budget.json（全体）
- 変える: plugins/spec-autopilot/tests/test_context_budget.py（全体）
- 変える: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py（全体）
- 変える: plugins/spec-autopilot/.claude-plugin/plugin.json（全体）
- 変える: .claude-plugin/marketplace.json（全体）
- 変える: plugins/spec-autopilot/README.md（全体）
- 変える: plugins/spec-autopilot/scripts/overnight.py（全体）
  - メモ: 3 本目の PR で消す。同じく消すもの: 照合役・advice-checker・counter-evidence・梯子の段の agent、light.py・light_rules.py・ladder.py・watch.py・morning.py・playbooks.py・lineup.py ほか R8 に当たる script、agent_gate.py、references/ の大半と playbooks/、それらのテスト
- 呼び出し元: plugins/spec-autopilot/hooks/stop.py:67
- 別の実装: なし
- 手本: plugins/spec-autopilot/scripts/regression.py:53-72（execute）
- 同じ入力: state.json、runs.jsonl、SPEC_AUTOPILOT_HOME
- 回帰テスト: `python3 -m pytest plugins/spec-autopilot/tests/test_min_lint.py plugins/spec-autopilot/tests/test_min_approve.py plugins/spec-autopilot/tests/test_min_lock.py plugins/spec-autopilot/tests/test_min_check.py plugins/spec-autopilot/tests/test_min_stop.py plugins/spec-autopilot/tests/test_min_review.py plugins/spec-autopilot/tests/test_min_merge.py plugins/spec-autopilot/tests/test_min_layout.py plugins/spec-autopilot/tests/test_min_runlog.py plugins/spec-autopilot/tests/test_min_qa.py plugins/spec-autopilot/tests/test_min_ci_wait.py plugins/spec-autopilot/tests/test_context_budget.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py -q -n auto`

## 変えない挙動
- spec.md が承認の後に変わったら check が止めること: plugins/spec-autopilot/tests/test_min_check.py（新しいテストで持ち越す）
- 版数の形・前の版を超えること・marketplace.json との一致: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py

## 前提
- 目的に届く: 工程は承認・lock・実装・check・評価 1 回・マージに減る。速くなったか・止まりにくくなったかは要件では確かめられず、新版の最初の 5 本の runs.jsonl で確かめる（QA の方向性）
- 運用: 3 本の PR のマージの後、人が `claude plugin update spec-autopilot@spec-autopilot` で入れ、/autopilot で回す。戻すときは tag v0.1.55 から入れ直す
  - 人の発言: 「外しちゃって良い。社内ツールにしか使ってない」
- 普通のやり方: 非決定論の工程を直列に積まず、出口を決定論の Quality Gate にする（Zenn の記事）。価格.com DODAI はワークフロー型 32/65 に対し自律型 2 体で 65/65。meta-lang は守るファイルを glob と SHA-256 で lock する（出典: https://github.com/karamage/meta-lang ）
- 過去: runs.jsonl の 352 本の集計（親のセッションで集計）。評価役は物差しの spec でも本物の欠陥 2 件を見つけたので 1 体残す。ADR docs/adr/2026-12-11-deterministic-ruler.md は梯子・反証探し役・照合役を外さないと決めており、この spec の ADR で人の決定により覆す
- 前提: 物差しの spec は PR #460（コード）と #461（文書）で main にマージ済みで、lock と check の仕組みはその ruler.py を元にする
  - コマンド: `gh pr list --state all --search 物差し` → #460・#461 が MERGED
- 前提: Stop hook は今、check を呼んで判定する
  - path: plugins/spec-autopilot/hooks/stop.py:67（judge）

## 作り方
同じ plugin を 0.2.0 として作り直し、0.1.55 は git tag で凍結する。互換の層は作らない。PR は 3 本の stacked PR に分ける。1 本目: 新しい機械（lint・approve・lock・check・review・merge・Stop hook・runs.jsonl の版数）を autopilot.py に書き直し、受入テストと一緒に入れる。2 本目: agent 3 体（実装役 sonnet-high・評価役・fable-advisor）と command・spec の雛形を、字数の上限に収めて書き直す。3 本目: 使わなくなった script・agent・hook・references・テストを消し、README の変更点を書き、版を 0.2.0 に上げる。tag `v0.1.55` は 1 本目の PR を出す前に 194b8bd7 に打って push する。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 1 本目 | 全部 |
| R2 | 1 本目 | 全部 |
| R3 | 1 本目 | 全部 |
| R4 | 1 本目 | 全部 |
| R5 | 1 本目 | 全部 |
| R6 | 1 本目 | 全部 |
| R7 | 1 本目 | 全部 |
| R8 | 3 本目 | 全部 |
| R9 | 2 本目 | 全部 |
| R10 | 1 本目 | 全部 |
| R11 | 3 本目 | 全部 |
| R12 | 1 本目 | 全部 |
| R13 | 1 本目 | 全部 |
| R14 | 1 本目 | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 物差しの R1 のコマンドを回す | rc 0 |
| R2 | 手元で実物 | 物差しの R2 のコマンドを回す | rc 0 |
| R3 | 手元で実物 | 物差しの R3 のコマンドを回す | rc 0 |
| R4 | 手元で実物 | 物差しの R4 のコマンドを回す | rc 0 |
| R5 | 手元で実物 | 物差しの R5 のコマンドを回す | rc 0 |
| R6 | 手元で実物 | 物差しの R6 のコマンドを回す | rc 0 |
| R7 | 手元で実物 | 物差しの R7 のコマンドを回す | rc 0 |
| R8 | 手元で実物 | 物差しの R8 のコマンドを回す | rc 0 |
| R9 | 手元で実物 | 物差しの R9 のコマンドを回す | rc 0 |
| R10 | 手元で実物 | 物差しの R10 のコマンドを回す | rc 0 |
| R11 | 手元で実物 | 物差しの R11 のコマンドを回す | rc 0 |
| R12 | 手元で実物 | 物差しの R12 のコマンドを回す | rc 0 |
| R13 | 手元で実物 | 物差しの R13 のコマンドを回す（gh は偽物で返す） | rc 0 |
| R14 | 手元で実物 | 物差しの R14 のコマンドを回す | rc 0 |

- 目的の確かめ: マージ後（新版の最初の 5 本の runs.jsonl で、承認から done の分の中央値が 30 分以下、block が 5 本中 1 本以下、マージ後の手戻りの PR が 1 本以下。あわせて評価役と main のトークン数を 0.1 系と並べる。届かなければ手順を足す前に原因を測って人に戻す）

## 制約
- 予算: 240 分
- 大きさ: L
- playbook: feature
- 想定する脅威: 実装役が受入テストか守るファイルを書き換えて通すこと（lock と check が止める）

## モデル
- 実装: sonnet-high

## 自走の範囲
- 範囲: マージまで
- QA の環境:
- QA の書き込み先:
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき
- 承認した自走の範囲の外の操作が要るとき
