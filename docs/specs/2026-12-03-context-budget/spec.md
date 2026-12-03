# 文書の字数に上限を持たせ、原則を CLAUDE.md に書く

- ADR: docs/adr/2026-12-03-context-budget.md

## 目的
人の発言:「原則を守りながら実装して欲しい／散文のルールは守られない　守らせるならHookで／いっぱいルールは書かない　今のモデルの性能を前提にしていい／できるだけシンプルに　書けば書くほどコンテキストを圧迫する／必要な情報を必要な時に読めば済む構造を維持する」「原則をリポジトリで守れるようにして／CLAUDE.mdでもREADMEでもなんでもいい／原則の妥当性も検証して」。

文書は、直すたびに規則が足されて伸びてきた（root の CLAUDE.md は最初の 1,307 バイトから 8,005 字。手順書は 85KB まで伸びてから分けた）。伸びを止める仕組みは、手順書の振り分け役の上限のテストだけで、ほかの文書は誰も気づかずに伸びる。できあがったら、文書を伸ばす PR はテストが落ち、上限を上げる差分が PR に残るので、伸ばすことが見える決定になる。原則は CLAUDE.md に短く書き、守らせる部分はテストが受け持つ。

## 要件
- R1: root の CLAUDE.md、`plugins/spec-autopilot/` の下で git が追う `.md` の各ファイル、SessionStart の hook が全セッションに入れる文（hooks/session_start.py の ADVISE・HEADER・OTHERS。plugin の置き場のパスは `<plugin>` に置き換えて数え、手元の設定で足す行は数えない）のどれかの字数が、`plugins/spec-autopilot/tests/context-budget.json` に書いた上限を超えたとき、全量のテストは落ち、超えたもの・字数・上限を出す。
- R2: R1 の対象に上限の無いもの（新しく足した `.md` など）があるか、上限のファイルに今は無いものが書かれているとき、全量のテストは落ち、その名前を出す。
- R3: 上限の初めの値は、この PR の時点の字数にする（減らすのは自由。増やすには同じ PR で上限を書き換える）。
- R4: root の CLAUDE.md の先頭に「## 原則」の節を置き、検証した原則を 5 行以内で書く（必ず守らせる規則だけをコードにすること、要るときに読む構造を保つこと、守らせる仕組みはこのテストであること、上限を上げるときは PR 本文に理由を書くことを含む）。

## 非目標
- 今の文書を短くすること（上限は今の字数から始める）
- 文書の中の語（「必ず」など）を検査すること（repo の規則が、語の有無だけを見るテストを禁じている）
- 新しい hook を足すこと
- 版数を上げること

## 影響範囲
- 変える: CLAUDE.md（全体）
- 新規: plugins/spec-autopilot/tests/test_context_budget.py
- 新規: plugins/spec-autopilot/tests/context-budget.json
- 呼び出し元: なし
- 手本: plugins/spec-autopilot/tests/test_handbook_router.py:25（test_router_stays_within_150_lines_and_16000_bytes）
- 手本: plugins/spec-autopilot/tests/test_autopilot.py:1612（session_start）
- 同じ入力: なし
- 手本: plugins/spec-autopilot/tests/test_ci_workflow.py:15
  - メモ: CLAUDE.md を読んで行の形を確かめるテスト。原則の節を足しても通ることを回帰テストで見る
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_context_budget.py plugins/spec-autopilot/tests/test_handbook_router.py plugins/spec-autopilot/tests/test_ci_workflow.py -q

## 変えない挙動
- 振り分け役の行数と大きさの上限: plugins/spec-autopilot/tests/test_handbook_router.py::test_router_stays_within_150_lines_and_16000_bytes
- 版数と marketplace の一致: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py

## 前提
- 目的に届く: 伸びは止まるが、上限を上げる差分を人が読まなければ伸びは続く。短くするのは別の作業
- 運用: この repo を直す agent と人が、テストが落ちたら文書を削るか、上限を上げて PR 本文に理由を書く。CI が全量のテストを回す
  - path: .github/workflows/test.yml:37（全量のテストを回す）
  - 人の発言: 「原則をリポジトリで守れるようにして」
- 普通のやり方: プロンプトや指示の大きさは、上限を決めて CI で測る。Claude Code の文書は CLAUDE.md を 1 ファイル 200 行以内にするよう勧め、長いほど遵守が下がると書く（https://code.claude.com/docs/en/memory）
- 過去: 手順書（commands/autopilot.md）は 85KB まで伸び、handbook-router の spec で振り分け役と段のファイルに分けた。分けた後は振り分け役だけに上限のテストがある。Issue 209 は、直すたびに規則が増えて直す作業が主な費用になった GDD と同じ形に近づいていると記録した（Issue 209）
- 前提: 文書の大きさの上限のテストは、振り分け役の 1 本だけにある
  - path: plugins/spec-autopilot/tests/test_handbook_router.py:25-27
- 前提: SessionStart の hook は、続きのある spec が無い repo でも相談役の規則などの文を毎回出し、その文は plugin の置き場の絶対パスを含む（置き場で字数が変わる）
  - path: plugins/spec-autopilot/hooks/session_start.py:29-51（ADVISE。ADVISE_FILE・ASKING_FILE・ASK_FILE のパスを埋める）
  - コマンド: `python3 -c '<ADVISE・HEADER・OTHERS の plugin のパスを <plugin> に置き換えて字数を足す>'` → 2201
- 前提: CI は全量のテストを回す
  - path: .github/workflows/test.yml:37

## 作り方
テスト 1 本と、上限を書いた JSON 1 つを足す。テストは対象を集めて字数（Python の文字数）を数え、JSON の上限と比べる。SessionStart の文は、既存のテストの手本と同じく hook を spec の無い repo で起動して出力を数える。CLAUDE.md の先頭に原則の節を足し、その後の字数で上限を決める。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | テストが対象ごとに字数を数え、上限を超えたものを名前・字数・上限つきで落とす | 全部 |
| R2 | 対象の集まりと JSON のキーの集まりを比べ、差を名前つきで落とす | 全部 |
| R3 | JSON をこの PR の時点の字数で作る | 全部 |
| R4 | CLAUDE.md の先頭に 5 行以内の原則の節を書く | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | CLAUDE.md に 1 字足してテストを回し、戻して回す | 足すと落ちて CLAUDE.md・字数・上限が出る。戻すと通る |
| R2 | 手元で実物 | `references/` に `.md` を 1 つ足して `git add` してからテストを回し、外して消してから回す | 足すと落ちてそのパスが出る。消すと通る |
| R3 | 手元で実物 | JSON の値と、テストが数えた字数を並べる | 全部一致する |
| R4 | 手元で実物 | CLAUDE.md の先頭の節を読む | 「## 原則」があり 5 行以内 |

- 目的の確かめ: R1

## 制約
- 予算: 45 分
- 大きさ: M
- playbook: feature
- 想定する脅威: 上限を黙って上げて伸ばすこと（上限の差分が PR に残り、PR 本文に理由を書く）

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境:
- QA の書き込み先:
- デプロイの起動:
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: なし
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
