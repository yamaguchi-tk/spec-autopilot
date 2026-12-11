# 依頼文の許可を、人の発言の写しと確かめて最初の承認の返事の代わりに数える

- ADR: docs/adr/2026-12-11-clear-prompt-entry.md

## 目的
人は「壁打ちでautopilotに打ち込むプロンプトを作る / プロンプトに条件がそろっていれば自走できる / プロンプトが最初に投入されれば壁打ちは不要」と言い、「その方向でspecを作って / 親も人間も同様」と頼んだ。今は、要件と完了条件がそろった依頼なら壁打ちを省き、相談役 2 段だけで最初の承認ができる。それでも、QA の書き込み先・デプロイやロールバックのコマンド・iac の playbook のどれかを書いた spec は、依頼文に許可が書いてあっても、lint の後の人の返事を待つので、夜はそこで止まる。親セッションが人の言葉を写して渡した依頼も、このセッションの人の発言に数えないので同じく止まる。

依頼文に書いた許可を、人の発言の原文と照合できたときだけ、その返事の代わりに数える。人が直接打った依頼も、親が人の言葉をそのまま渡した依頼も、条件がそろっていれば夜に止まらない。人は写しを照合する案（「1: 写しを照合する」）を選んだ。

## 要件
- R1: 壁打ち中の spec の最初の承認（`autopilot.py approve --by-advisor`）で、`## 依頼の許可` の行（`- QA の書き込み先: 「<原文>」`・`- デプロイの起動: 「<原文>」`・`- ロールバック: 「<原文>」`・`- iac: 「<原文>」`。親セッションの人の原文なら、行の末尾に `（session: <親の session id>）` を足す）の原文が、人の発言（このセッションの人の発言と、行が名指しした親セッションの人の発言）の中にそのまま含まれるとき、approve はその行と同じ種類の人の返事を求める ERROR を出さず、相談役 2 段の記録の確かめに進む。
- R2: R1 の原文が人の発言に見つからないとき（agent が書いた文、親の agent が書き足した文、名指ししていないセッションにだけある原文、人の発言を読めないとき）、approve は今と同じ ERROR で人の返事を求め、見つからなかった行と、親セッションの人の原文なら行の末尾に `（session: <親の session id〔親の CLAUDE_CODE_SESSION_ID〕>）` を足せることを ERROR の文に書く。
- R3: approve が R1 で人の返事の代わりに数えたとき、approve の出力は、数えた行の種類と、原文が見つかった transcript のファイル名を NOTE に出す。
- R4: `heard.py <dir>` は、`## 依頼の許可` の行が名指しした親セッションの人の発言を repo の外のファイルに書いてパスを出す（照合役と相談役 2 段が、承認の前に原文の前後を読める。said.py と同じ書き先の置き場）。

## 非目標
- 未確認の前提（`## 前提` の `  - 未確認:` の行）を依頼の許可で通すこと。依頼文は事実を確かめないので、今のまま人の返事を求める（運用の前提は、今も `  - 人の発言:` で出どころを引ける）
- block の後の承認し直し・軽量フロー・目的の spec の子の承認の門（今のまま）
- 利用者の CLAUDE.md が 1 操作ごとの確認を求める操作（`terraform apply` など）を、実行のときに人に聞くこと（今のまま。この spec が変えるのは最初の承認の門だけ）
- 承認の行為そのもの（相談役 2 段）を省くこと。人の「投入した指示が明確であれば承認行為自体も不要になる」は、依頼文がそろっていれば人の承認を要らなくすることと読み、相談役 2 段の承認は人を止めないので残す
- spec を複数に刻む運用の見直し（PR #441・#447 で、L も 1 本の spec にし、分けるのは PR だけにした）
- 引いた原文が、その spec の行と同じ意味かを機械で確かめること（相談役 2 段が spec と原文を読んで確かめる）
- transcript のファイルを agent が書き換えることを防ぐこと（同じ権限のファイルなので plugin の中では閉じられない。今の人の発言の門と同じ限界）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/light_rules.py:166-174（first_errors）
  - メモ: 依頼の許可の行を読み、照合の関数（引数で受ける）が通した種類の ERROR を外す。light_rules は stages・deploy のほかを import しない層なので、照合の関数は呼び出し側から渡す
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1075-1110（advisor_gate_errors、cmd_approve）
  - メモ: autopilot.py は 1499 行で、目安は 1500 行。照合と NOTE の文の組み立ては heard.py に置き、autopilot.py は既存の行の中で first_errors に照合の関数を渡し、NOTE を warnings に足す。1500 行を超えるなら、受け渡しも heard.py に出す
- 新規: plugins/spec-autopilot/scripts/heard.py
  - メモ: 原文が人の発言にあるかを確かめる関数。transcript の読み方は autopilot._human_row と transcript.transcript_lines を使う
- 変える: plugins/spec-autopilot/templates/spec.md:1（全体）
  - メモ: `## 依頼の許可` の節の書き方をコメントで足す
- 変える: plugins/spec-autopilot/references/stages/b-agree.md:17（全体）
  - メモ: b-agree.md と templates/spec.md には字数の上限がある（tests/context-budget.json:36・43）。超えるなら文を縮め、上げるなら理由を PR 本文に書く
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1092
- 別の実装: plugins/spec-autopilot/scripts/said.py:24-49
- 同じ入力: 人の発言
- 手本: plugins/spec-autopilot/tests/test_said.py:1
- 手本: plugins/spec-autopilot/tests/test_advisor_approval.py:656
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_said.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_consent.py plugins/spec-autopilot/tests/test_context_budget.py -q -n auto

## 変えない挙動
- デプロイの起動・ロールバックの節の形の ERROR（節に行のほかがある・節が 2 つ以上・コメントの数が合わない）は、依頼の許可があっても外さない: plugins/spec-autopilot/tests/test_advisor_approval.py
- 依頼の許可の節が無い spec の最初の承認は、今と同じ 4 つの形で人の返事を求める: plugins/spec-autopilot/tests/test_advisor_approval.py

## 前提
- 目的に届く: 依頼文に QA の書き込み先・デプロイやロールバックのコマンド・iac の許可を書いた依頼は、人の原文を引けば最初の承認で止まらない。親セッションの依頼は、親が人の原文と自分の session id を依頼文に書いたときだけ通る（子は R2 の ERROR の文と b-agree.md の B の 4 で書き方を知り、親の id が依頼文に無ければ親セッションに 1 回聞いて足す。親が答えなかった依頼は今のまま止まる）。未確認の前提が残る spec は今のまま止まる。引いた原文の意味が spec の行と合うかは、相談役 2 段の目に頼る
- 運用: main（このセッションか、親から依頼を受けたセッション）が、依頼文の許可を spec の `## 依頼の許可` に原文のまま引き、`approve --by-advisor` で相談役 2 段の承認に進む
  - 人の発言: 「その方向でspecを作って / 親も人間も同様」
  - path: plugins/spec-autopilot/references/stages/b-agree.md:17
- 前提: 最初の承認で人の返事を求める形は、QA の書き込み先・未確認の前提・iac の playbook・許可の形の外のデプロイとロールバックの 4 つで、first_errors が決める
  - path: plugins/spec-autopilot/scripts/light_rules.py:166-174
- 前提: 人の発言の門は、transcript の origin が human の行だけを人の発言に数える
  - path: plugins/spec-autopilot/scripts/autopilot.py:161-176
- 前提: 親セッションから渡された最初の依頼文の行は、子の transcript で origin を持たない
  - コマンド: `python3 で、このセッションの transcript の user 行の origin を数えた` → 最初の行は origin なし、人が打った 13 行は kind が human、知らせは kind が task-notification
- 前提: 対話のセッションで人が打った行は、transcript に origin の kind が human で残り、agent の報告・知らせは別の kind で残る。transcript は同じ設定の置き場の projects/<project>/<session>.jsonl にあり、subagent の transcript は <session>/subagents/ の下に分かれる
  - コマンド: `python3 で、このセッションの transcript の user 行と queued_command の origin を数えた` → 人が打った行は kind が human、subagent の報告は kind が peer、background の知らせは kind が task-notification
  - コマンド: `grep -rl で、人の発言の句を含む transcript を projects の下から探した` → 句は人が打った session の <session>.jsonl と、その句を prompt で受けた subagent の <session>/subagents/*.jsonl にあった
  - path: plugins/spec-autopilot/scripts/autopilot.py:217-228（find_transcript が同じ置き場の projects/*/<session>.jsonl を引く）
- 前提: light_rules は stages・deploy のほかを import しない
  - path: plugins/spec-autopilot/tests/test_import_layers.py:268-274
- 普通のやり方: 許可の出どころを、利用者の書いた文ではなく、host が書く記録（transcript の origin）で確かめる（この repo の人の発言の門と同じ）
- 過去: 運用の前提は `  - 人の発言: 「<原文>」` で出どころを引けるが、原文が人の発言にあるかは機械で確かめていない（plugins/spec-autopilot/scripts/premises.py:44）

## 作り方
spec に `## 依頼の許可` の節を足し、許可の種類ごとに人の原文を 1 行で引く。最初の承認の門（first_errors）は、原文が人の発言の記録にそのまま見つかった種類の ERROR を外す。照合は新しい heard.py が行う。原文は、前後の空白を除いて、人の発言の中で始まりと終わりが文の切れ目（本文の頭と終わり、改行、。・！・？・!・? の直後）に当たるときだけ通す（断片は通さない。docs/adr/2026-12-11-clear-prompt-entry-2.md）。人の発言は、このセッションの transcript と、行の `（session: <id>）` が名指しした transcript（同じ設定の置き場〔CLAUDE_CONFIG_DIR か ~/.claude〕の projects/*/<id>.jsonl。find_transcript と同じ引き方）の、origin が human の行の本文とする。本文の集め方は said.collect を使う。読めない transcript の行は、見つからないものとして扱う。host は子の transcript に親の session id を書かない（このセッションの transcript の行の key に、親セッションを指すものが無かった）ので、親は行で名指しさせる。id は agent が書くが、原文は host の記録で確かめる（docs/adr/2026-12-11-clear-prompt-entry.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | first_errors が依頼の許可の行を読み、heard.py の照合が通した種類の ERROR を外す | 全部 |
| R2 | 照合が通らない行は今の ERROR に残し、見つからなかった行を文に足す | 全部 |
| R4 | heard.py の CLI が `## 依頼の許可` の名指しを読み、親の transcript の人の発言を said.collect で集めて書く。b-agree.md の B の 3 で said.py の次に回す | 全部 |
| R3 | approve が外した種類と transcript のファイル名を NOTE に出す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の git repo の spec に QA の書き込み先と依頼の許可を書き、origin が human の行に原文を含む transcript を一時の設定の置き場に置いて、相談役 2 段の記録を作ってから `approve --by-advisor` にかける。base と tip で比べる | base は人の返事を求める ERROR、tip は approved |
| R2 | 手元で実物 | 同じ spec で、原文が origin の無い行にだけある transcript、origin がどの行にも無い transcript、原文が名指ししていない別の session の transcript にだけある spec を `approve --by-advisor` にかける | どれも人の返事を求める ERROR で、見つからなかった行と `（session: <id>）` の足し方を書く |
| R4 | 手元で実物 | 親の session id を名指しした spec で `heard.py <dir>` を回し、出力のファイルを読む | 親セッションの origin が human の行の本文が、親の分として入っている |
| R3 | 手元で実物 | R1 の tip の approve の出力を読む | 外した種類と transcript のファイル名の NOTE がある |

- 目的の確かめ: R1

## 制約
- 予算: 90 分
- 大きさ: M
- 夜に進める: 人は夜に進めることを必須とした。この spec は止まりを減らすだけで、増やさない
- 想定する脅威: 事故だけ（agent が許可の文を自分で書いて人の返事を飛ばす）。人の発言を文脈から外して引くこと、transcript を書き換えることは防がない（非目標）
- playbook: feature

## モデル

## 自走の範囲
<!-- 必須（`CLI lint` が求める）。6 行とも消さない。`- 範囲:` は「マージ・デプロイ・QA まで」（既定）・「マージまで」・「PR まで」のどれか。
「マージ・デプロイ・QA まで」では、ほかの 5 行も空にできない（デプロイの起動が「なし（マージした commit で QA）」なら、デプロイの確かめだけは空にする。QA の環境・QA の書き込み先は人しか知らないことが多いので、壁打ちで聞く）。
デプロイの起動は「マージで自動」か「コマンド: <1 行のコマンド>」か「なし（マージした commit で QA）」のどれか（ほかは lint が ERROR。デプロイの workflow が無い repo は「なし（マージした commit で QA）」にし、デプロイの確かめを空にする。マージの記録が QA の起点になる。コマンドなら lint が NOTE を出し、承認の前に人に示す。コマンドの起動を park に積んだマージは、本番を変えていないものとして数える）。デプロイの確かめは、待つ workflow の名前を `、` で並べる。
ロールバックは「revert の PR をマージし、デプロイの完了を確かめる」（既定）か「コマンド: <1 行のコマンド>」か「手順: <人が打つ戻し方>」のどれか（ほかの形は lint が ERROR にする。夜の間は revert の PR とコマンドの宣言どおりの戻し方だけを受け、手順は人が打つので agent は戻さない。`- playbook:` に iac を含み範囲がマージ以上なら、手順にする）。マージ後の直しの巡に別の予算を持たせるなら「## 制約」に `- マージ後の予算: <分> 分`（無ければ予算と同じ）。
通知は朝の報告の知らせ方で、デスクトップ・Slack の DM・なしのどれか（無ければなし）。`- AWS の profile:` は AWS SSO で操作する spec なら profile の名前、使わないなら「なし」（承認の lint が、見込みの夜の終わりまで SSO が切れないかを見る）。範囲が「マージ・デプロイ・QA まで」なら、デプロイの起動は空にできず、起動がコマンドでデプロイ後の要件も無いときと、起動が「なし（マージした commit で QA）」のとき以外は、デプロイの確かめ（待つ workflow の名前を `、` で並べる）も空にできない -->
- 範囲: マージまで
- QA の環境: 手元の一時の git repo
- QA の書き込み先:
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
