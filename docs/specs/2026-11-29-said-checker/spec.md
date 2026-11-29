# 人の発言の原文を照合役に渡し、要件に写っていない条件を承認の前に拾う

- ADR: docs/adr/2026-11-29-said-checker.md

## 目的
人の発言（順に）:「ちょいちょい期待値と違う実装方法が選択されている 要件が不完全にしか満たせない実装方法になっている」「SlackOps 自動化でも発生している」。壁打ちで、F6（人の発言の原文を照合役に渡す）も入れるかを問い、人は入れると答えた。完了条件は「人の発言に、要件に入っていない条件があるとき、照合役が『その発言が要件に入っていない』と指摘する」で、人は「はい」と答えた。

観測した事実: 照合役は spec しか読まず、項目 8（目的と要件の照合）も「## 目的」に引いた言葉にしか当てない。壁打ちで人が言ったのに、目的にも要件にも写らなかった条件（例:「チームの誰でも使えるようにしたい」）は、照合役に届かないまま承認を通る。

できあがったら、照合役は人の発言の原文を読み、要件・非目標・制約・前提のどれにも写っていない条件を、発言を引いて指摘する。

## 要件
- R1: `said.py <dir>` を実行したとき、このセッションの人の発言の原文を repo の外のファイルに書いてそのパスを出す。人の発言を読めないときは、読めない理由を出して rc=0 で終わる。
- R2: 照合役に人の発言のファイルが渡され、発言に、要件・非目標・制約・前提のどれにも写っていない条件があるとき、照合役はその発言を引いて ng を返す。
- R3: main が承認の前に照合役を起動するとき（`/autopilot` の B の 3、`/spec` の 5 の 4）、main は先に `said.py <dir>` を実行し、その出力（ファイルのパスか、読めない理由）を spec のディレクトリと一緒に照合役に渡す。

## 非目標
- 照合役の指摘で approve を止めること（ng は今のとおり main が直すか、示すときに一緒に書く）
- 人の発言を repo に commit すること（公開の repo なので、発言のファイルは repo の外に置く）
- 合意し直しの照合（`commands/autopilot.md` の「合意し直しの照合」）に人の発言を渡すこと
- headless の run（人の発言の印の無い transcript）で人の発言を読むこと
- `autopilot.py` の subcommand にすること（said.py を単独のスクリプトにする）
- 版数を上げること（repo の CLAUDE.md の決まりどおり、マージの後に版数だけの PR で上げる）

## 影響範囲
- 新規: plugins/spec-autopilot/scripts/said.py
- 新規: plugins/spec-autopilot/tests/test_said.py
- 変える: plugins/spec-autopilot/agents/autopilot-spec-checker.md（全体）
- 変える: plugins/spec-autopilot/agents/autopilot-spec-checker-opus.md（全体）
  - メモ: 2 つは同じ本文で model と effort だけが違う。項目 13（人の発言の照合）を両方に足す
- 変える: plugins/spec-autopilot/commands/autopilot.md（全体）
  - メモ: B の 3（said.py を実行し、出力を照合役に渡す）
- 変える: plugins/spec-autopilot/commands/spec.md（全体）
  - メモ: 5 の 4（照合役に渡すもの）
- 呼び出し元: plugins/spec-autopilot/tests/test_ladder.py:214-233
  - メモ: 照合役の 2 つの agent の name・model・本文が同じことを確かめる。名前は変えず、本文は 2 つとも同じに直す
- 呼び出し元: plugins/spec-autopilot/tests/test_spec_command.py:13-14
- 呼び出し元: plugins/spec-autopilot/tests/test_import_layers.py:6-12
  - メモ: scripts/*.py の import を読むので、新しい said.py も対象になる。said.py は autopilot を import し、autopilot は said を import しない
- 同じ入力: SPEC_AUTOPILOT_HOME
- 別の実装: plugins/spec-autopilot/scripts/runlog.py:14
  - メモ: 同じ既定（無ければ `~/.claude/spec-autopilot`）で SPEC_AUTOPILOT_HOME を読む。said.py も同じ既定にする
- 手本: plugins/spec-autopilot/scripts/autopilot.py:212-234（human_said_at）
  - メモ: transcript の人の発言の行（origin が human）を読む形を借りる
- 手本: plugins/spec-autopilot/scripts/autopilot.py:154（prompt_record）
  - メモ: このセッションの transcript のパスをここから取る
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_said.py plugins/spec-autopilot/tests/test_ladder.py plugins/spec-autopilot/tests/test_ladder_setup.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_spec_command.py plugins/spec-autopilot/tests/test_goal_command.py plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py -q -n auto

## 変えない挙動
- 人の発言の印で承認を通す門: plugins/spec-autopilot/tests/test_anomalies.py::test_cli_does_not_count_hook_feedback_compaction_or_notifications_as_the_human

## 前提
- 目的に届く: 照合役が写っていない条件を拾うかは agent の読みに頼る。headless の run では人の発言を読めず、照合役の項目 13 は該当なしになる。目的に届いたかは、マージの後の 5 本の run で、承認の後に人が作り方を差し戻した回数で測るまで言えない
- 運用: main が照合役を起動する前に `said.py <dir>` を実行し、出力を照合役に渡す。発言のファイルは SPEC_AUTOPILOT_HOME の下に残る。保つのは repo の持ち主で、照合役の 2 つの agent の本文を一緒に直す
- 普通のやり方: 要件の出どころ（誰が言ったか）を残し、要件に写っているかを追う要件の追跡（source traceability）。出典: https://en.wikipedia.org/wiki/Requirements_traceability
- 過去: 照合役の項目 8（目的と要件の照合）は、spec の「## 目的」に引いたユーザーの言葉だけに当てる。目的に引かれなかった発言は、今は照合役に届かない（agents/autopilot-spec-checker.md の項目 8 で確かめた）
- 前提: このセッションの transcript のパスは、UserPromptSubmit hook が人の発言のたびに記録する
  - path: plugins/spec-autopilot/hooks/user_prompt.py:24-36
  - path: plugins/spec-autopilot/scripts/autopilot.py:154
- 前提: transcript の人の発言の行は、origin が human の行として見分けられる。origin の無い transcript（headless の `claude -p` など）では見分けられない
  - path: plugins/spec-autopilot/scripts/autopilot.py:181-234
- 前提: 壁打ちの発言は spec の init より前にある（`/spec` は「固めて」の後に init し、`/autopilot` は最初の返事の後に init する）ので、集める範囲を init で切らず、このセッションの人の発言を全部集める
  - path: plugins/spec-autopilot/commands/spec.md:44
  - path: plugins/spec-autopilot/commands/autopilot.md:34
- 前提: 照合役の 2 つの agent は同じ本文で、テストが本文の一致を確かめる
  - path: plugins/spec-autopilot/tests/test_ladder.py:214-233

## 作り方
新しい `scripts/said.py` を単独のスクリプトにする（`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/said.py" <dir>`）。autopilot.py の prompt_record から、このセッションの transcript のパスを取り、origin が human の行の本文を順に集め、SPEC_AUTOPILOT_HOME（無ければ `~/.claude/spec-autopilot`）の下の `said/<spec のディレクトリ名>.<session id>.md` に書いてパスを出す（別のセッションの同じ名前の spec と上書きし合わないよう、session id を名前に入れる）。記録・transcript が無い、origin の無い transcript で人の発言を見分けられないときは、理由を 1 行出して rc=0 で終わる。照合役の 2 つの agent に項目 13（渡された発言のファイルの条件が、要件・非目標・制約・前提のどれかに写っているか。写っていなければその発言を引いて ng。ファイルが渡されないか読めない理由が渡されたら該当なし）を足す。`/autopilot` の B の 3 と `/spec` の 5 の 4 に、said.py を実行して出力を照合役に渡すと書く。退けた案と理由はこの spec の ADR。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | said.py が prompt_record の transcript から origin が human の行の本文を集め、SPEC_AUTOPILOT_HOME の下に書く | 一部（origin の無い transcript〔headless の `claude -p` など〕では人の発言を見分けられず、ファイルを書かない） |
| R2 | 照合役の 2 つの agent に項目 13 を足し、渡された発言のファイルを読んで、写っていない条件を発言を引いて ng にする | 一部（照合役は agent なので、写っていない条件を毎回拾うとは言い切れない） |
| R3 | commands/autopilot.md の B の 3 と commands/spec.md の 5 の 4 に、said.py を実行して出力を照合役に渡すと書く | 全部 |

- 緩めた案: R1（「人の発言」を「人の発言の印〔origin が human〕がある transcript の人の発言」に緩め、headless の run では読めない理由を出す。得るもの: 今の承認の門と同じ見分け方で済み、追加の記録が要らない。失うもの: headless の run では照合役が発言を読めない）
- 緩めた案: R2（「拾う」を「渡された発言を 1 件ずつ要件・非目標・制約・前提に当て、当たる節か『無し』を表に書く」に緩める。得るもの: 拾い漏れが表の上で人に見える。失うもの: 照合役の出力が発言の数だけ長くなる）

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | origin が human の行と、そうでない行（subagent の報告・hook の知らせ・origin の無い行）を混ぜた transcript を一時に作り、人の発言の記録をそこへ向けて `said.py <dir>` を回し、出たファイルを読む。記録が無いとき・origin の無い transcript でも回す | ファイルに origin が human の発言だけが原文で入り、パスが repo の外。記録が無いとき・origin が無いときは理由を出して rc=0 |
| R2 | 手元で実物 | 一時 repo に、人の発言のファイル（「チームの誰でも使えるようにしたい」）と、その条件が要件にも非目標・制約・前提にも無い spec を置き、照合役の agent を 1 回起動して出力を読む。条件を要件に足した spec でも 1 回起動する | 前の spec では、項目 13 の ng の行がその発言を引く。足した spec では項目 13 に ng が無い |
| R3 | 手元で実物 | `claude -p --plugin-dir <worktree>/plugins/spec-autopilot` で、spec を書いた一時 repo で照合役を起動する turn を 1 回回し、出力の tool の順を読む（headless なので said.py は読めない理由を出す） | 照合役の起動より前に said.py を実行し、照合役の起動の prompt に said.py の出力（読めない理由の行）がある |

- 目的の確かめ: R2

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: feature
- 依る spec: 2026-11-29-ops-source
- 想定する脅威: 人の発言の原文が公開の repo に入ること（発言のファイルは SPEC_AUTOPILOT_HOME の下に置き、repo に書かない）

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時 repo と、この worktree の plugin を `--plugin-dir` で読む headless の claude
- QA の書き込み先: 手元の一時 repo、spec のディレクトリの evidence、SPEC_AUTOPILOT_HOME の下の said だけ
- デプロイの起動:
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
