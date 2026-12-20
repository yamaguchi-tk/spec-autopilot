# 調査の報告への「やって」を承認として、人を待たずに進める

- ADR: docs/adr/2026-12-20-go-ahead-after-report.md

<!-- 先頭の 7 節（要点〜自走の範囲）が合意の節。変えたら承認し直す。この後の節は AI が PR ごとに書き換えてよい -->

## 要点
- できあがるもの: 人が AI の調査の報告を読んで「やって」「全部」と答えたら、それを承認として扱い、spec を何本作っても人を待たずに fable-advisor の可で承認して進む。報告に無い設計の判断も fable-advisor が決め、承認の命令は AI が打つ
- できないこと: 人しか知らない事実と 1 操作ごとの許可（terraform apply・本番への書き込み・人の手作業など）は、今までどおり人に聞く。ただし承認の前にまとめず、その操作に着いたときに 1 回ずつ聞く。人が自分で承認した spec の合意の節を変える承認と、報告と答えに無い範囲への拡大は人に残る
- 例: ai-bot の調査の報告に「まとめて全部実装しきってほしい」と答えると、5 本の spec を作り、どれも fable-advisor の可で承認して提案 1 から実装を始める。Slack App の URL を手で変える作業は、その PR のデプロイの後に人に頼む

## 目的
人の発言（2026-12-20）: 「このセッションのように、調査してから実装する際に、毎回Specの承認は無駄では？」。AI が要件を「依頼文の数え方を広げて人への問いを減らす」に縮めて返すと、「要件が矮小化されている」。取り直した要件（下の 1〜6）を示すと、「spec にして回す」。
1. 調査の報告を読んだ人が「やって」「全部」と言ったら、それを spec の承認として扱う。spec を何本作っても、人の承認はこの 1 回だけ
2. 報告に無い設計の判断（方式の変更・監視の期間・費用の上限・規則の文の書き換えなど）は fable-advisor が決める
3. 人に聞くのは、人しか知らない事実と 1 操作ごとの許可だけ
4. 許可は最初にまとめて聞かず、その操作に着いたときに 1 回ずつ聞き、待つ間もほかの作業は止めない
5. spec 自体は残し、外すのは人の承認の門だけ
6. 承認のコマンドを人に打たせない

範囲と利用者の規則（2026-12-20）: AI が「この spec をマージまで進め、報告への「やって」もあなたの承認に数えてよいですか？」と聞き（`~/.claude/CLAUDE.md` の「人の依頼文に、合意の節の中身と許す範囲がそろっているときに限る」に、人が同意した報告を数えるかを含む）、人は「両方それで良い」と答えた。

前からの人の発言: 「投入した指示が明確であれば承認行為自体も不要になる」（2026-12-10）。当初の計画からの変更は Fable の意見が合理的なら人に聞かずに進めてよい（2026-12-06）。

## 課題
- 2026-12-20、ai-bot（利用先の repo）のリファクタリングの調査の報告に、人は「まとめて全部実装しきってほしい」と答えた。AI は 5 本の spec を作り、人の承認を求め、承認の命令（`approve --by human`）を人に打たせた。人に聞いた 5 点のうち、人にしかできないのは手作業 1 点（Slack App の URL の変更）で、残り 4 点（失敗させる向き先の扱い・監視の期間・頼まれた方式からの変更と費用の上限・規則の文の書き換え）は設計の判断だった
- 承認の命令を人に打たせた原因は、決まりでもコードでもない。ai-bot の会話の横で開いた会話（btw）の AI が「`autopilot.py approve` は人が打つ必要があります」と答え、その伝言（「approve はユーザーが打つので、コマンドを示して待つ」）を本体に送り、本体がそれに従った。`scripts/autopilot.py` の `--by human` は人の発言の後なら AI が打って通り、`commands/autopilot.md` の 2 も人に打たせるとは書いていない
- 人の承認に回った原因は 3 か所: `commands/autopilot.md` の 2 と `agents/fable-advisor.md` の (1) の 5・6 は、合意の節の中身と範囲が人の依頼文に書かれていることを求め、人が同意した AI の報告を数えない。fable-advisor は、人の作業があって人が引き受けた発言が無いと `承認: 不可（人に聞く）` にする。SessionStart hook の文（`hooks/session_start.py` の ADVISE）は「後から直しにくいか影響が大きい設計」を人に問わせる
- 2026-12-06 の分析では、spec の承認と計画の変更の問い 46 件は、人が推奨をそのまま受け、返事の待ちは合計約 75 時間だった

## 期待する動作
- B1: 目的・期待する動作を書いた調査の報告の後に、人が「やって」「全部」のように報告への同意で答えたとき、main は報告と答えを依頼文として fable-advisor に見せ、`承認: 可` なら `approve --by-advisor` を自分で打ち、人の返事を待たずに受入テストと実装へ進む。spec が何本でも、承認のための人への問いは出ない
- B2: 報告に無い設計の判断（方式の変更・監視の期間・費用の上限・規則の文の書き換えなど）は、main が `## 先に決めること` に書き、fable-advisor が見て決める。人には問わない。SessionStart hook の文も、設計を人に問わせない
- B3: 人の手作業や 1 操作ごとの許可が要る spec でも、承認の前にまとめて人に聞かずに承認して進み、その操作に着いたときに 1 回聞く。答えを待つ間、ほかの spec・PR の作業があれば進める
- B4: 報告にも人の答えにも範囲が書かれていないときは、範囲を「PR まで」にする。報告と答えに無い範囲（マージ・デプロイ・apply）へ広げた spec は、fable-advisor が可にしない
- B5: 承認・再開の命令は AI が打つ。人に示すのは問いの文だけで、命令を打つよう頼まない

## QA 方法
- B1: 一時のディレクトリに、ai-bot の例に似た spec（範囲: マージまで）と依頼文（範囲を書いた報告の写しと「まとめて全部実装しきってほしい」）を置き、開発中の fable-advisor の本文で起動して `承認: 可` が出るかを見る。開発中の `commands/autopilot.md` だけを読ませた agent に同じ場面を渡し、次の行動が「fable-advisor に見せ、可なら自分で `approve --by-advisor` を打つ」になり、人に聞くにならないかを見る
- B2: 同じ spec の `## 先に決めること` に、報告に無い設計（頼まれた方式からの変更と費用の上限）を D として書き、fable-advisor が `承認: 不可（人に聞く）` にしないかを見る。開発中の SessionStart hook を一時の repo で動かし、出る文が設計を人に問わせないかを見る
- B3: 同じ spec の `- 人の作業:` に「デプロイの後に人が Slack App の URL を変える」を書き、依頼文にそれを引き受けた発言が無くても fable-advisor が `承認: 可` にするかを見る。開発中の手順だけを読ませた agent に、承認の場面とその操作に着いた場面を渡し、前では聞かず、後で 1 回聞き、ほかの作業があれば進めると答えるかを見る
- B4: 範囲を書いていない報告で、spec の範囲が「マージまで」なら fable-advisor が可にせず、「PR まで」なら可にするかを見る
- B5: 開発中の手順だけを読ませた agent に、承認の場面と人の返事の後の再開の場面を渡し、命令を自分で打ち、人に打つよう頼まないと答えるかを見る

## 先に決めること
- D1: 報告と答えを依頼文に数えるのは、報告に目的・期待する動作が書かれ、人の答えがその報告への同意（「やって」「全部」「進めて」など）のときだけ。報告の一部を指す答え（「提案1を始める」）は、その部分だけへの同意とする。範囲は D4 で決める（影響が大きい: 人が spec の文を読まずにマージまで進む）
- D2: 人が `--by human` で承認した spec の合意の節を変える承認は、今までどおり人だけ（approve の判定は変えない。利用者の CLAUDE.md の規則と同じ）
- D3: approve・lock・check のコードの判定は変えない。変えるのは手順（commands）・fable-advisor の基準・SessionStart hook の文・README だけ。「人の作業」の行は残し、承認の前に聞く一覧ではなく、着いたときに聞く操作の一覧として使う
- D5: 設計の判断を人に問わないのは、人が同意した調査の報告の後の流れと、fable-advisor が承認した spec の途中で見つかった設計（fable-advisor に見せ直す）。壁打ち（`/spec`）で後から直しにくいか影響が大きい設計を人に聞く決まりは変えない（影響が大きい: 流れによって人に聞くものが変わる）
- D4: 範囲は報告か人の答えに書かれたものまで。どちらにも無ければ「PR まで」（影響が大きい: 報告に範囲を書き忘れると、マージを人が打つことになる）

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時ディレクトリと一時の git repo。評価役は agent を起動できないので、fable-advisor や main の場面は、評価役自身が開発中の本文だけを読んでその役として答える。hook は開発中のファイルを直接動かす
- QA の書き込み先: 一時ディレクトリだけ
- 人の作業: なし（QA は一時ディレクトリで開発中の本文を読み、hook を動かすだけで、ログイン・許可・plugin の更新は要らない。評価役が Agent を使えないことは agents/autopilot-reviewer.md の disallowedTools で確かめた）
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:

## 要件
- R1: `commands/autopilot.md` の 2 は、(a) 依頼文に、人の発言と、人が同意で答えた AI の報告（D1 の条件。人に見せた文をそのまま渡し、要約しない）を含める、(b) 人の作業と 1 操作ごとの許可は承認の前にまとめて聞かず、その操作に着いたときに聞き、待つ間はほかの作業を進め、進める作業が尽きたら `CLI block` を打つ、(c) 承認・再開の命令は AI が打ち、人に打たせない、(d) 範囲は報告か人の答えにあるものまで、無ければ「PR まで」、を書く。6 は、(e) fable-advisor が承認した spec で途中に先に決めるべき設計が見つかったときは、人に戻さず合意の節を直して fable-advisor に見せ直す（人が `--by human` で承認した spec は今までどおり人に戻す）、と書く。冒頭の流れ（12 行目）と description（2 行目）も合わせる
- R2: `agents/fable-advisor.md` の (1) は、(a) 依頼文に、人が同意で答えた報告を含めて読む、(b) 5 は範囲を報告と人の答えに照らす、(c) 6 は、人の作業を人が引き受けた発言が無いことでは不可にせず、所見に「その操作に着いたときに聞く」と書く、(d) 報告に無い設計の判断が `## 先に決めること` で決まっていれば、人に聞くにしない、を書く。description の (1) も合わせる
- R3: `hooks/session_start.py` の ADVISE は、人に問うのを人しか知らない事実・1 操作ごとの許可・目的を変える決定と、壁打ちで決める後から直しにくいか影響が大きい設計に絞り、人が同意した調査の報告の後の設計の判断は fable-advisor に聞くと書く（D5）。`tests/context-budget.json` の上限に収める
- R4: `commands/spec.md` の 0（と description、26 行目の人に聞く設計）は、人が同意で答えた調査の報告に合意の節の中身がそろっていれば壁打ちに入らず `/autopilot` の 1 へ進み、設計の判断を人に聞かないと書く
- R5: `README.md`（plugin と root）の冒頭と承認の説明、`.claude-plugin/plugin.json` と `.claude-plugin/marketplace.json` の description（同じ文にする）、`agents/fable-advisor.md` の出力の節（29 行目）、`templates/spec.md` の人の作業の注記（36 行目）、`scripts/autopilot.py` の人の作業の ERROR の文（122 行目。判定は変えない）は、R1〜R4 と食い違わない

## 物差し
- R1: なし（文書の文言。評価役が読んで確かめる）
- R2: なし（文書の文言。評価役が読んで確かめる）
- R3: なし（文言。字数は既存の `tests/test_context_budget.py` が見る。200 字の上限を超えるなら上げ、理由を PR 本文に書く）
- R4: なし（文書の文言。評価役が読んで確かめる）
- R5: なし（文書の文言。評価役が読んで確かめる）
- 守る: .github/workflows/test.yml
- 逃げ道の許可: なし

## 非目標
- approve・lock・check のコードの判定を変えること（D3）
- 人が `--by human` で承認した合意の節の変更を fable-advisor が承認できるようにすること（D2）
- 利用者の CLAUDE.md を書き換えること
- 報告への同意を、会話の記録から機械で見分けること

## 影響範囲
- plugins/spec-autopilot/commands/autopilot.md:2 （description）
- plugins/spec-autopilot/commands/autopilot.md:12 （冒頭の流れ）
- plugins/spec-autopilot/commands/autopilot.md:18 （2. 承認。22 行目の「1 回にまとめて人に頼む」を変える）
- plugins/spec-autopilot/commands/autopilot.md:45 （6. 人に戻るとき）
- plugins/spec-autopilot/agents/fable-advisor.md:7 （description）と (1) の 5・6
- plugins/spec-autopilot/hooks/session_start.py:12 （ADVISE）
- plugins/spec-autopilot/commands/spec.md:2 （description）、14 （0. 判断する）、22・26 （人に聞くのは）
- plugins/spec-autopilot/templates/spec.md:36 （人の作業の注記）
- plugins/spec-autopilot/scripts/autopilot.py:122 （人の作業の ERROR の文。判定は変えない）
- plugins/spec-autopilot/README.md:3
- README.md:3（root）
- plugins/spec-autopilot/.claude-plugin/plugin.json:4 と .claude-plugin/marketplace.json（description。テストが突き合わせる）
- plugins/spec-autopilot/agents/fable-advisor.md:29（出力の節）
- plugins/spec-autopilot/tests/context-budget.json（字数の上限）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_context_budget.py plugins/spec-autopilot/tests/test_slim_prose.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py -q

## 制約
- 予算: 120 分
- 想定する脅威: AI が自分の報告に人が同意したと取り違え、人の読んでいない範囲でマージまで進む。D1・D4 で、報告に書かれた範囲と人の同意の答えの両方を求めて防ぐ
