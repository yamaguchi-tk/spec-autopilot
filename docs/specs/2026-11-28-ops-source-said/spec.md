# 運用の前提に出どころを書かせ、人の発言の原文を照合役に渡して、要件に写っていない条件を承認の前に拾う

- ADR: docs/adr/2026-11-28-ops-source-said.md

## 目的
人の発言（順に）:「ちょいちょい期待値と違う実装方法が選択されている 要件が不完全にしか満たせない実装方法になっている」「SlackOps 自動化でも発生している」。壁打ちで、F5（運用の前提の出どころ）と F6（人の発言の原文を照合役に渡す）も入れるかを問い、人は 4 つとも入れると答えた。F6 の完了条件は「人の発言に、要件に入っていない条件があるとき、照合役が『その発言が要件に入っていない』と指摘する」で、人は「はい」と答えた。

観測した事実: AWS 権限付与の SlackOps では、誰がどの手順で使うか（運用）の前提が、人の発言でも repo の事実でもなく main の推測のまま承認され、承認の後に人が作り方を差し戻した。壁打ちで人が言った条件が要件に写らないまま承認されると、照合役は spec しか読まないので拾えない。

できあがったら、spec の `- 運用:` の前提は、どれも出どころ（人の発言・path・コマンド・URL・未確認）を持ち、未確認のものは承認の前に人に見える。照合役は人の発言の原文を読み、要件・非目標・制約・前提のどれにも写っていない条件を、発言を引いて指摘する。

## 要件
- R1: 「## 前提」の `- 運用:` の行（`なし（<理由>）` を除く）の下に、出どころの行（`  - 人の発言: 「<原文>」`・`  - path:`・`  - コマンド:`・`  - URL:`・`  - 未確認:`）が 1 本も無いとき、`CLI lint` は ERROR にする。
- R2: `- 運用:` の出どころに `未確認` の行があるとき、`CLI lint` と `CLI approve` は、その運用の前提と未確認の理由を NOTE で出す。
- R3: `CLI said <dir>` を実行したとき、このセッションの、spec の init より後の人の発言の原文を、repo の外のファイルに書いてそのパスを出す。人の発言を読めないとき（記録・transcript が無い、人の発言の印が無い）は、読めない理由を出して rc=0 で終わる。
- R4: 照合役に人の発言のファイルが渡され、発言に、要件・非目標・制約・前提のどれにも写っていない条件があるとき、照合役はその発言を引いて ng を返す。
- R5: main が照合役を起動するとき（`/autopilot` の B の 3、`/spec` の 5 の 4）、main は先に `CLI said <dir>` を実行し、出たファイルのパスを spec のディレクトリと一緒に照合役に渡す。

## 非目標
- `- 前提:`・`- 目的に届く:`・`- 普通のやり方:`・`- 過去:` の行に出どころを求めること（`- 前提:` は今の確かめ方の行のまま）
- 照合役の指摘で approve を止めること（ng は今のとおり main が直すか、示すときに一緒に書く）
- 人の発言を repo に commit すること（公開の repo なので、発言のファイルは repo の外に置く）
- 合意し直しの照合（`commands/autopilot.md` の「合意し直しの照合」）に人の発言を渡すこと
- 版数を上げること（repo の CLAUDE.md の決まりどおり、マージの後に版数だけの PR で上げる）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/premises.py:5-40（check）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:76-90（PREMISE_ROWS、HOW_ROWS、PREMISE_KINDS）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1325-1331（main）
  - メモ: `said` の subcommand を足す。cmd_ の無い subcommand は同名の module の cmd を呼ぶので、本体は新しい said.py に置く
- 新規: plugins/spec-autopilot/scripts/said.py
- 新規: plugins/spec-autopilot/tests/test_said.py
- 変える: plugins/spec-autopilot/agents/autopilot-spec-checker.md（全体）
- 変える: plugins/spec-autopilot/agents/autopilot-spec-checker-opus.md（全体）
  - メモ: 2 つは同じ本文で model と effort だけが違う。項目 13（人の発言の照合）を両方に足す
- 変える: plugins/spec-autopilot/templates/spec.md（全体）
  - メモ: 前提の節の雛形の `- 運用:` の下に出どころの行を足す
- 変える: plugins/spec-autopilot/commands/autopilot.md（全体）
  - メモ: B の 1（運用の出どころ）、B の 3（said と照合役に渡すもの）、B の 4（未確認の運用を先頭に）
- 変える: plugins/spec-autopilot/commands/spec.md（全体）
  - メモ: 5 の 4（said と照合役に渡すもの）
- 変える: plugins/spec-autopilot/tests/test_autopilot.py:19-60（GOOD_SPEC）
  - メモ: GOOD_SPEC の `- 運用:` に出どころの行が無いと、これを使うテストの lint が落ちる。出どころの行を足す
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:513
- 呼び出し元: plugins/spec-autopilot/tests/test_autopilot.py:3090-3094
  - メモ: 確かめ方の行が `- 前提:` の下に無いと ERROR にするテスト。今の 2 つの場合（前提の行より前・`なし` の下）は変えずに残し、`- 運用:` の下は出どころとして受ける
- 呼び出し元: plugins/spec-autopilot/tests/test_light.py:485
- 呼び出し元: plugins/spec-autopilot/tests/test_init_models.py:10
  - メモ: 2 本とも templates/spec.md を読む。雛形の運用の行が、これらのテストの検査を通る形にする
- 呼び出し元: plugins/spec-autopilot/tests/test_ladder.py:218-222
  - メモ: 照合役の 2 つの agent の名前を読む。名前は変えない
- 同じ入力: なし
- 手本: plugins/spec-autopilot/scripts/autopilot.py:212-234（human_said_at）
  - メモ: transcript の人の発言の行（origin が human）を読む形を借りる
- 手本: plugins/spec-autopilot/scripts/autopilot.py:154（prompt_record）
  - メモ: このセッションの transcript のパスをここから取る
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_said.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_init_models.py plugins/spec-autopilot/tests/test_ladder.py plugins/spec-autopilot/tests/test_ladder_setup.py plugins/spec-autopilot/tests/test_anomalies.py -q -n auto

## 変えない挙動
- 前提の確かめ方の行の検査: plugins/spec-autopilot/tests/test_autopilot.py::test_lint_requires_a_way_to_check_each_premise
- 前提の確かめ方の種類の受け入れ: plugins/spec-autopilot/tests/test_autopilot.py::test_lint_accepts_each_declared_way_to_check
- 人の発言の印で承認を通す門: plugins/spec-autopilot/tests/test_anomalies.py::test_cli_does_not_count_hook_feedback_compaction_or_notifications_as_the_human

## 前提
- 目的に届く: 出どころは main が書くので、人の発言と書いた原文が本当の発言と違っても lint は止めない（照合役が R4 で発言の原文と spec を見比べるときに気づきうる）。照合役が拾うかは agent の読みに頼る。目的に届いたかは、マージの後の 5 本の run で、承認の後に人が作り方を差し戻した回数で測るまで言えない
- 運用: main が spec を書くとき（`/autopilot` の B の 1、`/spec` の 5 の 2）に運用の出どころを書き、照合役を起動する前に `CLI said <dir>` を実行して、出たパスを照合役に渡す。人は承認のときに、先頭に出た未確認の運用を見る。保つのは repo の持ち主で、照合役の 2 つの agent の本文を一緒に直す
- 普通のやり方: 要件の出どころ（誰が言ったか・どの資料か）を要件ごとに残す要件の追跡（source traceability）。出典: https://en.wikipedia.org/wiki/Requirements_traceability
- 過去: 照合役の項目 8（目的と要件の照合）は、spec の「## 目的」に引いたユーザーの言葉だけに当てる。目的に引かれなかった発言は、今は照合役に届かない（agents/autopilot-spec-checker.md の項目 8 で確かめた）
- 前提: このセッションの transcript のパスは、UserPromptSubmit hook が人の発言のたびに記録する
  - path: plugins/spec-autopilot/hooks/user_prompt.py:24-36
  - path: plugins/spec-autopilot/scripts/autopilot.py:154
- 前提: transcript の人の発言の行は、origin が human の行として見分けられる。origin の無い transcript（headless の `claude -p` など）では見分けられない
  - path: plugins/spec-autopilot/scripts/autopilot.py:181-234
- 前提: autopilot.py の main は、cmd_ の関数が無い subcommand を同名の module の cmd に渡す
  - path: plugins/spec-autopilot/scripts/autopilot.py:1331

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | autopilot.py の前提の文法に `人の発言` の行を足し、premises.py が出どころの行を `- 運用:` にも結びつけて数える | 全部 |
| R2 | premises.py が、`- 運用:` の下の `未確認` の行を NOTE の一覧で返し、autopilot.py の lint が warnings に足す | 全部 |
| R3 | 新しい said.py が、prompt_record の transcript から、state.json の init の時刻より後の origin が human の行の本文を、SPEC_AUTOPILOT_HOME の下のファイルに書く | 一部（origin の無い transcript〔headless の `claude -p` など〕では人の発言を見分けられず、ファイルを書かない） |
| R4 | 照合役の 2 つの agent に項目 13 を足し、渡された発言のファイルを読んで、写っていない条件を発言を引いて ng にする | 一部（照合役は agent なので、写っていない条件を毎回拾うとは言い切れない） |
| R5 | commands/autopilot.md の B の 3 と commands/spec.md の 5 の 4 に、said を実行して出たパスを照合役に渡すと書く | 全部 |

- 緩めた案: R3（「人の発言」を「origin が human の行がある transcript の人の発言」に緩め、headless の run では該当なしにする。得るもの: 今の承認の門と同じ見分け方で済み、追加の記録が要らない。失うもの: headless の run では照合役が発言を読めない）
- 緩めた案: R4（「拾う」を「渡された発言を 1 件ずつ要件・非目標・制約・前提に当て、当たる節か『無し』を表に書く」に緩める。得るもの: 拾い漏れが表の上で人に見える。失うもの: 照合役の出力が発言の数だけ長くなる）

## 作り方
前提の文法に `  - 人の発言: 「<原文>」` の行を足し、premises.py が確かめ方（出どころ）の行を `- 前提:` だけでなく `- 運用:` にも結びつける。`- 運用:` に出どころが無ければ ERROR、`未確認` があれば NOTE を返す（autopilot.py の lint が warnings に足す）。新しい said.py の `cmd` が、prompt_record の transcript のパスから、state.json の init の時刻より後の origin が human の行の本文を集め、SPEC_AUTOPILOT_HOME（無ければ `~/.claude/spec-autopilot`）の下の `said/<spec のディレクトリ名>.md` に書いてパスを出す。照合役の 2 つの agent に項目 13（渡された発言のファイルの条件が、要件・非目標・制約・前提のどれかに写っているか）を足す。`/autopilot` の B の 1・3・4 と `/spec` の 5 の 4、雛形を合わせる。退けた案と理由はこの spec の ADR。

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時 repo で `CLI init` した spec の `- 運用:` に、出どころが無いもの・`人の発言`・`path`・`未確認` があるもの・`なし（<理由>）` を書き、`CLI lint` を回す | 出どころが無いものだけ rc=1 で ERROR、ほかは通る |
| R2 | 手元で実物 | R1 の `未確認` のある spec で `CLI lint` と、人の発言の記録を置いた一時 repo で `CLI approve` を回し、出力を読む | どちらの出力にも、運用の前提と未確認の理由を含む NOTE の行がある |
| R3 | 手元で実物 | origin が human の行と、そうでない行（subagent の報告・hook の知らせ・init より前の発言）を混ぜた transcript を一時に作り、人の発言の記録をそこへ向けて `CLI said <dir>` を回し、出たファイルを読む。記録が無いとき・origin の無い transcript でも回す | ファイルに init より後の origin が human の発言だけが原文で入り、パスが repo の外。記録が無いとき・origin が無いときは理由を出して rc=0 |
| R4 | 手元で実物 | 一時 repo に、人の発言のファイル（「チームの誰でも使えるようにしたい」）と、その条件が要件にも非目標・制約・前提にも無い spec を置き、照合役の agent を 1 回起動して出力を読む。条件を要件に足した spec でも 1 回起動する | 前の spec では、項目 13 の ng の行がその発言を引く。足した spec では項目 13 に ng が無い |
| R5 | 手元で実物 | `claude -p --plugin-dir <worktree>/plugins/spec-autopilot` で、spec を書いた一時 repo で「固めて」の turn を 1 回回し、出力の tool の順を読む | 照合役の起動より前に `CLI said` を実行し、照合役の起動の prompt に said が出したパスがある |

- 目的の確かめ: R4

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: feature
- 依る spec: 2026-11-28-req-method-table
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
