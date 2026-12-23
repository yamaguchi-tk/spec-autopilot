# spec-autopilot を、投入文と評価役だけの最小の版に置き換える

- ADR: docs/adr/2026-12-23-minimal-autopilot.md

<!-- 先頭の 7 節（要点〜自走の範囲）が合意の節。変えたら承認し直す。この後の節は AI が PR ごとに書き換えてよい -->

## 要点
- できあがるもの: `/autopilot` の本文 1 つと評価役 1 つだけの plugin。始めに投入文（狭めた点・目的・終わりの条件・分かっていること・許可）を合意し、マージの前に、経緯を知らない評価役が本物を動かして確かめる。承認・lock・check などの命令、状態の記録、hook は無くなる
- できないこと: 手順を守らせる機械の検査は無くなり、守るかは本文と評価役にかかる。`/spec` と `/spec-autopilot:setup` は使えなくなる。前の版の spec は新しい版では続けられない
- 例: `/autopilot <依頼>` と打つと、1 ページの投入文が出る。返事をすると、実装・評価・マージ（許可した所まで）が、途中で命令を打たずに進む

## 目的
人の発言: 「承認後にCLIを実行する運用を止めたい」「根本的な解決方法は？」「作って比べる」「新しいお題で比べる」「291 も回す」。比較の結果と「0.2.16 を最小の版に置き換える」という推奨を示し、人は「置き換える」と答えた（2026-12-23）。

## 課題
- 仕組みが増えた割に結果が良くならない。この repo の Issue 5 題を各 3 本回した比較で、点を比べられる 4 題は最小の版が 0.2.16 と同じか上、費用は約 $113 対 約 $154、マージまで進んだのは 14/15 対 13/15 だった
- 承認の後に命令を順に打つ運用が、止まる原因になる。CI の無い repo では check を通れず（0.2.16 でも同じ）、初めの比較で PR まで進んだ 15 本は全部ここで止まった
- 最小の版にも欠点が 1 つ見えている。狭めた点を書いたのに返事を待たずに進んだ run が 1 本あった

## 期待する動作
- B1: 新しい版を入れると、使えるのは `/autopilot` と評価役だけで、hook は 1 つも動かず、会話の終わりを止めない
- B2: `/autopilot <依頼>` は投入文を出し、待たずに進む条件に当たらなければ返事を待つ。返事の後は、実装・評価まで命令を打たずに進む
- B3: 投入文の「狭めた点」に、人が同意していない行が残ったまま進んだとき、評価役がそれを high に数え、マージのコマンドを返さない。同意した行は数えない
- B4: 0.2.16 で進めている spec は、手元の plugin を更新するまで今までどおり続けられる。更新した後も、tag `v0.2.16` から前の版を取り出せる
- B5: この repo の開発ルールと README は、新しい版だけで読める（消した命令・状態の記録・役を使う手順が残らない）
- B6: main への PR は、テスト 1 つの検査で守られ、それが通るまでマージできない

## QA 方法
- B1: 一時の git repo で、マージした版を `--plugin-dir` で読ませた headless の Claude を 1 回動かし、読み込まれた command・agent・hook の一覧と、普通に終わることを見る
- B2: 同じ環境で、狭めた点の出る小さい依頼を渡し、投入文で止まるかを見る。同じ会話を返事で続け、commit と評価役の起動まで進むかを見る（許可は「commit まで」）
- B3: 比較で実際に返事を待たずに進んだ run の、原文・投入文・差分を評価役に渡し、同意なしなら high に数えて、マージのコマンドを返さないかを見る。同意の返事を足した場合は、同じ行を high に数えないかを見る
- B4: tag `v0.2.16` を一時ディレクトリに取り出し、一時の spec に lint を打って通るかを見る
- B5: README 2 つと CLAUDE.md を読み、消したものの名前を検索して、残る箇所が履歴の説明だけかを見る
- B6: main の保護の設定を読み、必須の検査が実在する 1 つの検査の名前と同じで、マージした PR でそれが通っていたかを見る

## 先に決めること
- D1: `/spec`・`/spec-autopilot:setup`・実装役・fable-advisor・CLI・hook・spec の雛形を消し、互換の層は作らない
- D2: 進行中の 0.2.16 の spec は書き換えない。手元の plugin は、それらが終わってから人が更新する。戻れるように、マージの前に今の main に tag `v0.2.16` を打つ
- D3: CI のテストは 1 つの job（`test`）にまとめる。main の必須の検査は今の 5 つ（`spec-autopilot (1)`〜`(4)`・`python-lower-bound`）から `test` 1 つに入れ替える。入れ替えないと、消した名前の検査を待ち続けて PR をマージできない
- D4: 返事を待たずに進む欠点は、本文に念押しを足さず、評価役が見る（B3）
- D5: この repo の直しは、版数だけ・リスクの少ない直し・それ以外の 3 段を残す。「それ以外」は新しい `/autopilot` で回し、評価役の high が 0 で CI が通ったものをマージする
- D6: 個人の CLAUDE.md の「確認なしのマージ」の例外は、この spec では変えない。例外は「承認した spec」を条件にしているので、新しい版では当たらず、マージの前に確認が入る（安全な側）。終わった後に文案を示し、人が決める

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時ディレクトリと一時の git repo
- QA の書き込み先: 一時ディレクトリだけ
- 人の作業: main の必須の検査の入れ替え（D3）と tag `v0.2.16` の push（D2）の許可。どちらも許可があれば AI が打つ。今の設定は読めることを確かめ、書き込みは試していない
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:

## 要件
- R1: plugin を配るとき、plugin のディレクトリは、manifest・README・`commands/autopilot.md`・`agents/autopilot-reviewer.md`・テスト・.gitignore だけを含む
- R2: 投入文の「狭めた点」に人が同意していない行があるとき、評価役は、それを high に数え、マージのコマンドを返さない
- R3: PR を作るとき、CI は、`test` という名前の 1 つの job で plugin のテストを全部回す
- R4: README 2 つ・CLAUDE.md・manifest と marketplace の説明を読むとき、それらは、消した命令・役・状態の記録を使う手順を含まない
- R5: 文書の字数を数えるとき、テストは、残った文書の上限を今までと同じ形で守らせる

## 物差し
- R1: `python3 -m pytest plugins/spec-autopilot/tests/test_minimal_layout.py -q -k plugin_files`
- R2: なし（評価役の文。記録した実例を渡して動かして確かめる）
- R3: `python3 -m pytest plugins/spec-autopilot/tests/test_minimal_layout.py -q -k ci_job`
- R4: なし（文書の文言。評価役が読んで確かめる）
- R5: `python3 -m pytest plugins/spec-autopilot/tests/test_minimal_layout.py -q -k budget_names`
- 守る: plugins/spec-autopilot/tests/test_minimal_layout.py
- 逃げ道の許可: なし

## 非目標
- 前の版の spec を新しい形に移す道具
- session-handoff の変更。前の版の spec を読む所は、それらが終わるまで要る
- 比較に使った台本（docs/experiments/）と、これまでの ADR・spec の書き換え
- 開いている Issue を閉じること（消した仕組みについてのものは、終わった後に一覧で示す）

## 影響範囲
- plugins/spec-autopilot/（scripts・hooks・templates・commands/spec.md・commands/setup.md・agents/autopilot-implementer.md・agents/fable-advisor.md と、それらのテストを消す）
- plugins/spec-autopilot/commands/autopilot.md:1、plugins/spec-autopilot/agents/autopilot-reviewer.md:1（試作の本文に替える。評価役には R2 を足す）
- plugins/spec-autopilot/tests/test_context_budget.py:1、plugins/spec-autopilot/tests/context-budget.json:1（hook の字数の分を外す）
- .github/workflows/test.yml:16、CLAUDE.md:1、README.md:3、plugins/spec-autopilot/README.md:1
- plugins/spec-autopilot/.claude-plugin/plugin.json:4 と .claude-plugin/marketplace.json（description）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_context_budget.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py -q

## 制約
- 予算: 120 分
- 想定する脅威: 事故と手抜き（評価を飛ばす、狭めた点を伝えずに進む）。agent が意図して規則を破ることは考えない
