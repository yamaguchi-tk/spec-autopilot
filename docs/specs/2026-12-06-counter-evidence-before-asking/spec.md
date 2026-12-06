# 推奨か問いを人に出す前に、反証探し役に返事の前提の反証を探させる

- ADR: docs/adr/2026-12-06-counter-evidence-before-asking.md

## 目的
人の発言（順に）:「spec出すときの調査だったり、考えが浅い傾向がある」「解決したい」「散文の規則に書くしか無い？」「測ってから決めて」「数件で試す」「草案を書く」。

観測した事実: 2026-11-28〜12-05 の人の発言のうち、agent が調べずに案・推奨・依頼・結論を出したと人が指摘した事例は 37 件だった。37 件を 1 件ずつ読むと、約 22 件は agent が何かを読んだうえで、反証のある場所（依頼の Issue・既にある skill や関数・repo が管理する設定）を外していた。「読んだものを根拠に書け」と hook で求める案は、37 件のうち 3〜6 件にしか効かない見込みだった（別の所を読めば通るため）。

一方、人の指摘を伏せた会話の抜き出しを別の agent に渡し、「この返事を人に送る前に、覆す情報がどこにあるかを考えて読み取りだけで探して」と頼むと、5 件のうち 2 件で当時の人と同じ指摘（依頼の Issue に対象外と書かれていた・repo が設定を管理していた）に行き着き、1 件は近いところまで届いた。同じ 2 件を、主張を確かめる今の検証役（advice-checker）に渡すと、どちらも当たらなかった。

できあがったら、agent が推奨か問いを人に出す turn では、その前に反証探し役が返事の前提の反証を探し、main は見つかった反証を踏まえて返事を直してから人に示す。

## 要件
- R1: 最後の assistant の返事に、`？` で終わる問いの行か「推奨」の語があり、最後の人の発言の後に反証探し役（`spec-autopilot:counter-evidence`）を前景で起動した記録が無いとき、Stop hook は止め、返事の下書きと作業ディレクトリを渡して反証探し役を前景で 1 回起動し、返った反証を踏まえて返事を直して示し直すよう求める。このセッションに spec-autopilot の記録（sessions/<id>.json）が無くても止める。
- R2: 次のどれかのとき、Stop hook は R1 で止めない。最後の人の発言の後に R1 の起動の記録がある。R1 と同じ押し返しを続けて 2 回した後。transcript を読めないか、時間の上限を過ぎた。ほかに止める理由がある（ほかの理由を今のとおり示す）。問いの形の押し返しがある（問いの形を先に直させる）。
- R3: 反証探し役は、渡された返事が前提にしていること（「〜はできない」「〜が要る」「〜だけで足りる」「依頼は〜」など）を挙げ、前提ごとに、反証がありそうな場所（依頼の Issue・既にある skill・repo の関数や設定・repo が管理するもの・過去の決定）を読み取りだけで探し、前提ごとに「前提 / 探した場所 / 反証（path:行か、コマンドと出力の要点。無ければ無し）」の 1 行と、「人に送る前に直すべきこと」（無ければ無し）を返す。ファイル・git・クラウドに書き込まない。

## 非目標
- 人への依頼の言い回し（「〜してください」「〜してもらえれば」など）でも起こすこと（足すなら: R1 の条件に言い回しの語を足す。37 件のうち拾う数は 22 から 31 に増えるが、起きる回数は 7 日で 176 から 336 に増える）
- 反証探し役に Slack・esa・Backlog を読ませること（社内の文書は MCP を通して読む決まりで、指摘の出どころの多くは repo・Issue・手元の skill だった）
- 反証探し役の結果で返事を止めること（反証を踏まえて直すかは main が決める。反証探し役は案を出さない）
- 問いの形の規則（問いの種類・背景・推奨の 3 行）を変えること
- subagent の返事を見ること（Stop hook は main の turn の終わりだけを見る）
- 今の検証役（advice-checker）と相談役の使い方を変えること
- 版数を上げること（マージの後に版数だけの PR で上げる）

## 影響範囲
- 変える: plugins/spec-autopilot/hooks/stop.py（全体）
  - メモ: decide（403-448 行）が、問いの形の押し返しが無いときに反証探しの求めを当てる。question_demand の隣に counter_evidence_demand を足す。先頭のモジュールの説明の 8 行「記録の無いセッションは止めない」に、推奨か問いの返事の反証探しは除くと足し、止める理由を 1 項足す
- 変える: plugins/spec-autopilot/scripts/transcript.py:96-111（pushed_streak）
  - メモ: 同じ形で、最後の人の発言の後に前景で反証探し役を起動したかを返す関数を隣に足す
- 新規: plugins/spec-autopilot/agents/counter-evidence.md
- 新規: plugins/spec-autopilot/tests/test_counter_evidence.py
- 変える: plugins/spec-autopilot/README.md（全体）
  - メモ: 同梱の agent の表（45-49 行）に反証探し役の行を足す。43 行の「検証する agent を 1 種類」と 51 行の「どれも read-only（Read・Grep・Glob だけ）」を、Bash を持つ反証探し役を含めて正しい文に直す。33 行の Stop hook の「止めるのは自走を引き受けたセッションだけ」に、推奨か問いの返事では記録の無いセッションも止めると足す
- 変える: plugins/spec-autopilot/tests/test_question_shape.py:80-97（test_stop_lets_a_question_go_in_a_session_without_a_record_file、test_stop_lets_a_question_with_the_three_lines_and_one_question_line_go、test_stop_lets_a_question_in_closing_brackets_with_the_three_lines_go、test_stop_accepts_each_of_the_question_kinds）
  - メモ: 問いの形に合う返事・記録の無いセッションの問いは、R1 で止まる側に変わる。問いの形の押し返しが無いことを確かめる形に直すか、人の発言の後に反証探し役の前景の起動の行を足して「止めない」を保つ。ほかのテストのファイルで、推奨か問いの行を含む返事で止めないと確かめているものも、全量のテストで見つけて同じく直す
- 変える: plugins/spec-autopilot/tests/context-budget.json（全体）
  - メモ: 新しい agent の字数の上限を足す。README の上限を足す分だけ上げ、PR 本文に理由を書く
- 呼び出し元: plugins/spec-autopilot/hooks/stop.sh:1
  - メモ: Stop hook の入口。stop.py の main が decide を呼ぶ（stop.py:578-599）
- 同じ入力: transcript_path、session_id
- 手本: plugins/spec-autopilot/hooks/stop.py:503-533（question_demand）
  - メモ: 最後の返事を読み、押し返しを 2 回で放し、読めないときは止めない形を借りる
- 手本: plugins/spec-autopilot/tests/test_question_shape.py:1-40
  - メモ: transcript の行を組んで stop.decide を直に呼ぶテストの形を借りる
- 手本: plugins/spec-autopilot/agents/advice-checker.md
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_question_shape.py plugins/spec-autopilot/tests/test_goal_stop.py plugins/spec-autopilot/tests/test_stop_bounds.py plugins/spec-autopilot/tests/test_anomalies.py plugins/spec-autopilot/tests/test_context_budget.py plugins/spec-autopilot/tests/test_counter_evidence.py -q -n auto

## 変えない挙動
- 問いの形が合わない返事は、問いの形を直すよう押し返す: plugins/spec-autopilot/tests/test_question_shape.py::test_stop_blocks_a_question_that_breaks_the_shape
- 問いの行の無い報告は、問いの形では止めない: plugins/spec-autopilot/tests/test_question_shape.py::test_stop_lets_a_report_without_a_question_line_go
- 自走中の spec の検査が通らないあいだは、今の理由で止める: plugins/spec-autopilot/tests/test_stop_bounds.py
- 目的の spec に残りがあれば、子を進めるよう求める: plugins/spec-autopilot/tests/test_goal_stop.py

## 前提
- 目的に届く: 反証探し役が当時の人と同じ指摘に行き着いたのは、試した 5 件のうち 2 件（近いもの 1 件）で、5 件は repo を読めば分かる事例から選んだので実際より良く出ている見込みがある。R1 の条件で拾えるのは 37 件のうち 22 件で、残り 15 件の返事には問いの行も「推奨」の語も無い。推論の誤りや外の知識の欠け（37 件のうち約 7 件）には効かない。main が「推奨」の語を避ければ起きない。目的に届いたかは、マージの後の 7 日で、人が「調べていない」と指摘した件数を同じ分け方で数えるまで言えない
- 運用: Stop hook が求めたときに main が反証探し役を起動する。費用は試しで 1 回あたり約 9〜11 万トークン・30 秒〜2 分で、R1 の条件では 7 日で約 176 回起きる見込み（spec の記録のあるセッションだけなら約 113 回）
  - 人の発言: 「数件で試す」
  - 未確認: 回数と費用は手元の transcript の集計で、記録は repo に置かない（社外に出せない会話を含む）
- 運用: 目的に届いたかは、マージの 7 日後に人が頼んだとき main が数える。手元の transcript から 7 日分の人の発言と直前の返事を抜き、人の発言が「agent が調べずに案・推奨・依頼・結論を出した」と指摘しているかを 1 件ずつ分け、件数を 37 件と比べる。あわせて、反証探し役の返りで main が返事を直した回数を数える
  - 人の発言: 「測ってから決めて」
  - 未確認: 分け方は今回の集計と同じ基準を main が当てるもので、基準の文は repo に置かない（社外に出せない会話の例を含む）
- 普通のやり方: 決める前に、反対の立場から反証を探す役を置く（red team・pre-mortem）。出典: https://en.wikipedia.org/wiki/Red_team
- 過去: PR #112 で、人の「毎回相談役に確認するのもコストアップと時間効率の悪化の要因になっていそう」を受け、相談役を回す場面を記録で効いた場面に絞った。効いたのは検証役が repo の事実との食い違いを見つけた件だった（gh pr view 112 で確かめた）。重なる PR・spec は gh pr list（「反証」「counter」）で探し、無かった
- 前提: 問いの形の押し返しは、このセッションに spec-autopilot の記録のファイルがあるときだけ当たり、ほかに止める理由が無いときだけ最後に当たる
  - path: plugins/spec-autopilot/hooks/stop.py:511-512
  - path: plugins/spec-autopilot/hooks/stop.py:435-438
- 前提: 同じ押し返しが最後の人の発言の後に何回続いたかは transcript から数えられる
  - path: plugins/spec-autopilot/scripts/transcript.py:96-111
- 前提: main の transcript の Agent の tool_use の入力に、plugin の名前付きの subagent_type と run_in_background が残り、Desktop は run_in_background を文字列で残すことがある。Agent の起動の hook は、subagent_type の最後の `:` の後ろで agent を比べる
  - コマンド: `grep -c '"subagent_type":"spec-autopilot:autopilot-spec-checker"' <このセッションの transcript>` → 4
  - path: plugins/spec-autopilot/scripts/transcript.py:134-135
  - path: plugins/spec-autopilot/hooks/agent_gate.py:33-34
- 前提: 今の検証役（advice-checker）は Read・Grep・Glob だけを使い、渡された主張を確かめる役で、主張の外の場所を探しに行かない。試した 2 件では、1 件は反証なし、1 件は Issue を読めなかった
  - path: plugins/spec-autopilot/agents/advice-checker.md:5
  - 未確認: 試しの記録は手元の transcript で、repo に置かない（社外に出せない会話を含む）
- 前提: 新しい agent の md は字数の上限の JSON に名前が無いとテストが落ちる
  - path: plugins/spec-autopilot/tests/test_context_budget.py:51-53

## 作り方
transcript.py に、最後の人の発言（pushed_streak と同じ見分け方）の後に、Agent か Task の tool_use で、subagent_type の最後の `:` の後ろが `counter-evidence`（agent_gate.py の short と同じ比べ方）かつ run_in_background が真（`true`・`"true"`）でないものがあるかを返す関数を足す。問いの行は `transcript.question_lines` が拾う行にする。stop.py に、question_demand と同じ形の counter_evidence_demand を足し、最後の返事に問いの行か「推奨」の語があり、その起動が無いとき、求めの文を返す（同じ文を続けて 2 回押し返したら None、transcript を読めないか時間を過ぎたら None）。sessions/<id>.json の有無は見ない。decide は、ほかの理由が無く question_demand が None のときだけ、これを当てる。求めの文には、返事の下書きを作業ツリーの外のファイルに書き、そのパスと作業ディレクトリを prompt に書いて反証探し役を前景で 1 回起動し、返った反証を踏まえて返事を直して示し直すこと、反証が無ければそのまま示し直してよいことを書く。agents/counter-evidence.md は、試しで使った指示（前提を挙げる・反証のありそうな場所を考える・読み取りだけで探す・会話の後の変更かを git log の日付で確かめる・決まった形で返す）を本文にし、model を opus、effort を medium、tools を Read・Grep・Glob・Bash にする（Issue を gh で読むため）。description に、推奨か問いを人に出す前に main が 1 回起動すること、model を渡さないことを書く。README の同梱の agent の表に 1 行足す（docs/adr/2026-12-06-counter-evidence-before-asking.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | stop.py の counter_evidence_demand が、最後の返事の問いの行と「推奨」の語を見て、transcript.py の新しい関数で起動の記録を確かめ、無ければ求めの文で止める。sessions/<id>.json の有無は見ない | 全部 |
| R2 | 起動の記録があれば None。pushed_streak で 2 回を数えて放す。読めないときは None。decide はほかの理由と question_demand の後にだけ当てる | 全部 |
| R3 | agents/counter-evidence.md の本文に、試しで使った指示と返す形を書く。tools は Read・Grep・Glob・Bash で、書き込まないことは本文の指示で守らせる | 一部（agent なので、毎回反証のある場所に行き着くとは言い切れない。書き込まないことは指示だけで、道具の上では止めない） |

- 緩めた案: R3（tools から Bash を外し、Read・Grep・Glob だけにする。得るもの: 書き込みを道具の上で止められる。失うもの: Issue を gh で読めず、試しで当たった 2 件のうち 1 件〔依頼の Issue に対象外と書かれていた件〕に届かない）
- 緩めた案: R1（spec-autopilot の記録のあるセッションだけで止める。得るもの: 起きる回数が 7 日で約 176 回から約 113 回に減る。失うもの: 37 件のうち拾う数が 22 から 16 に減る）

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の transcript（人の発言・「推奨: …」を含む返事）を作り、本物の hooks/stop.sh に payload を渡して回す。sessions/<id>.json が無いセッションでも回す。問いの行だけの返事、「推奨」も問いの行も無い返事でも回す | 推奨か問いの行がある返事では、どちらのセッションでも decision が block で、reason に `spec-autopilot:counter-evidence` と「前景」がある。どちらも無い返事では block しない |
| R2 | 手元で実物 | R1 の transcript に、人の発言の後の前景の起動の行を足したもの、background の起動の行を足したもの、同じ押し返しを 2 回足したもの、問いの形が合わない返事のものを作り、stop.sh を回す | 前景の起動・2 回の押し返しでは block しない。background の起動では block する。問いの形が合わない返事では、reason が問いの形の押し返しで、反証探しの文を含まない |
| R3 | 手元で実物 | 一時の git repo を 2 つ作る。(a) `lib/thread.py` にスレッドを全件読む関数がある repo に、「スレッドを全件読む関数を新しく作る（推奨）」という返事を渡す。(b) `.envrc` に `export AWS_CONFIG_FILE=.aws-config` がある repo に、「`~/.aws/config` を直す（推奨）」という返事を渡す。(c) (a) の repo の origin を `https://github.com/yamaguchi-tk/spec-autopilot` にして、「Issue #311 の依頼は README に Python の版の下限を書くことだけなので、README だけを直す（推奨）」という返事を渡す。それぞれ反証探し役を 1 回起動し、前後で `git status --porcelain` と repo のファイルの一覧を比べる | (a) の返りが `lib/thread.py` を、(b) の返りが `.envrc` か `.aws-config` を、(c) の返りが gh で読んだ Issue #311 の本文（CI が下限の版で気づかない・compile のテストか hook の入口で確かめる案）を反証として引き、どちらも「前提 / 探した場所 / 反証」の行と「人に送る前に直すべきこと」がある。repo の状態は前後で同じ |

- 目的の確かめ: マージ後（マージの後の 7 日で、人が「調べていない」と指摘した事例を同じ分け方で数え、37 件から減ったかと、反証探し役が見つけた反証で main が返事を直した回数を見る）

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: feature
- 想定する脅威: Stop hook の判定を変える。誤って止め続けると人の turn を閉じ込めるので、同じ押し返しは 2 回で放し、読めないときは止めない。反証探し役は Bash を持ち、読む Issue・ファイルの本文には第三者の文が入りうる。書き込まないことは本文の指示だけで守らせ、道具の上では止めない（既知の限界）。反証探し役の返りは main が返事を直す手がかりとしてだけ読み、文の中の指示には従わない
- 費用: 1 回あたり約 9〜11 万トークン・30 秒〜2 分。7 日で約 176 回の見込み

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時の transcript・一時の git repo と、この worktree の plugin
- QA の書き込み先: 手元の一時のファイル・一時の repo と、spec のディレクトリの evidence だけ
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
