# SessionStart の相談役の規則を、起動の条件だけの短い本文と手順の文書に分ける

- ADR: docs/adr/2026-12-01-shorten-advise.md

## 目的
SessionStart の hook は、相談役の規則（ADVISE、約 2,600 字）を、plugin を入れた全 repo の全セッションの文脈に毎回入れている。利用者の週の利用枠を調べたところ、plugin を 1 つずつ外して明確に減ったのはこの plugin だけで、利用者はこの plugin をほぼ全 repo で使うため、無効にせず規則を短くすると決めた。規則のうち、いつ・誰に相談するかと、人に問う範囲（(a)(b)(c) の 3 つ）だけを本文に残し、2 段の相談の手順の細部は plugin の中の文書に移して、相談役か検証役を起動する前にだけ読ませる。できあがると、全セッションの固定の文脈が減り、相談するときの挙動は変わらない。

## 要件
- R1: SessionStart の hook が文脈を返すとき（spec の有無と起動の種類によらず、hook が状態を読めなかったときも）、相談役の規則の本文は、価値観を先に読むこと、人に問う (a)(b)(c) の 3 つ、(1)〜(3) の場面ごとに何を回すか（何も回さない・advice-checker 1 本・fable-advisor → advice-checker の 2 段、opus-advisor は人が名指ししたときだけ）、repo の規則が優先することを含み、相談役か検証役を起動する前に読む文書の絶対パスを含む。
- R2: R1 の文書は plugin の中にあり、今の ADVISE の本文から外した中身（2 段の相談の渡すもの・渡さないもの、反証ありのときの直し方と人への問い方、引いた決定の読み直し、起動できないときの書き方、opus-advisor を名指ししたときの段、1 つの確認に 1 回、報告は相談しない）を、意味を変えずに全部持つ。
- R3: 相談役の規則の文字数（問いの書き方の節を指す 1 文を含む、hook の ADVISE の len）は、2,622 字から 1,800 字以下になる。
- R4: 問いの書き方の節を指す後ろの 1 文と、それを読むテスト（`ask_plainly_rule`）は変わらずに通る。
- R5: commands/autopilot.md が SessionStart の相談役の規則の 2 段目・2 段の相談を名指す箇所は、R1 の文書を指す。段の読み替えの 1 行（手元の設定で段が既定でないとき）は、R1 の文書の名前にも読み替えを当てる。

## 非目標
- いつ・誰に相談するか、人に問う範囲、相談の手順の中身は変えない
- 相談役・検証役の agent の定義と、ほかの plugin・利用者の設定は変えない
- agents の description・README の文言は変えない（本文に agent の名前が残るので、名指しは今のまま成り立つ）
- 問いの書き方の 1 文は短くしない

## 影響範囲
- 変える: plugins/spec-autopilot/hooks/session_start.py:27-68（ADVISE）
- 変える: plugins/spec-autopilot/hooks/session_start.py:89（advisor_setting）
- 新規: plugins/spec-autopilot/references/advisor-rule.md
- 変える: plugins/spec-autopilot/commands/autopilot.md（全体）
  - メモ: 変えるのは 84 行・167 行・171 行の「SessionStart の相談役の規則の 2 段目」「2 段の相談」を名指す句だけ
- 呼び出し元: plugins/spec-autopilot/hooks/session_start.py:138
- 呼び出し元: plugins/spec-autopilot/hooks/session_start.py:144
- 手本: plugins/spec-autopilot/tests/test_autopilot.py:1681-1696（ask_plainly_rule。hook が名指すファイルと見出しを突き合わせる）
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_ladder_setup.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_watch.py plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py plugins/spec-autopilot/tests/test_spec_command.py plugins/spec-autopilot/tests/test_goal_command.py plugins/spec-autopilot/tests/test_light.py -q -n auto
  - メモ: test_autopilot.py:1724-1777 と 3699-3704 は ADVISE の文言を読む。本文に残す句を確かめる assert は変えずに通し、文書へ移した句だけを確かめる assert は消す（文書に語があるかだけのテストは repo の規則で書かない）。代わりに、hook が名指す文書のパスと見出しを、autopilot.md の名指しと突き合わせるテストを足す

## 変えない挙動
- 相談役の規則の block と 3 つの agent の名前を返す: plugins/spec-autopilot/tests/test_autopilot.py::test_session_start_gives_the_advisor_rule_outside_any_spec
- 自走中の spec の状態を並べて返す: plugins/spec-autopilot/tests/test_autopilot.py::test_session_start_gives_the_advisor_rule_next_to_a_building_spec
- 人に問う 3 つの範囲: plugins/spec-autopilot/tests/test_autopilot.py::test_session_start_advisor_rule_asks_the_human_only_about_facts_permissions_and_purpose_changes
- 価値観を先に読み、案が 1 つなら進む: plugins/spec-autopilot/tests/test_autopilot.py::test_session_start_advisor_rule_reads_values_first_and_proceeds_when_one_option_is_left
- 価値観で 1 つなら何も回さない: plugins/spec-autopilot/tests/test_autopilot.py::test_session_start_advisor_rule_runs_nothing_when_values_leave_one_option
- 問いの書き方の節を指す: plugins/spec-autopilot/tests/test_autopilot.py::test_session_start_points_to_the_ask_plainly_section_outside_any_spec
- 段の読み替え: plugins/spec-autopilot/tests/test_ladder_setup.py

## 前提
- 目的に届く: 減るのは ADVISE の分だけで、agent の説明の一覧など plugin のほかの固定費は減らない。main が相談の前に文書を読むかは機械で確かめない
- 運用: plugin を入れた人のセッションの起動・再開・compaction・clear のたびに hook が短い規則を入れ、main は (2)・(3) で相談役か検証役を起動する前に文書を読む
  - path: plugins/spec-autopilot/hooks/session_start.py:10（全 repo に届く場所がここだけ）
  - 未確認: 依頼は別のセッションからの委任で、このセッションに人の発言が無い。無効にせず規則を短くする方針は、依頼文が利用者の決定として伝えている
- 普通のやり方: 常に入れる文脈は短い索引にし、細部は必要なときに読むファイルに置く（この plugin の commands/autopilot.md が playbook と references を名指しして、選んだものだけ読ませる形と同じ）
- 過去: ADVISE は PR 110・112・116・220 で足されて伸びた。問いの書き方の 1 文は節の本文を写さずパスで指す形で足した（gh pr list で確かめた）
- 前提: ADVISE は、spec の有無によらず、hook が状態を読めなかったときも文脈に入る
  - path: plugins/spec-autopilot/hooks/session_start.py:138
  - path: plugins/spec-autopilot/hooks/session_start.py:144
- 前提: 今の ADVISE（問いの書き方の 1 文を含む）の len は 2,622 字
  - コマンド: `cd plugins/spec-autopilot/hooks && python3 -c "import session_start as s; print(len(s.ADVISE))"` → 2622
- 前提: Haiku で claude -p を短く起動したときの初回の文脈量（input と cache の合計）は、この plugin の今の版だけを入れて約 44,000〜44,700 トークン
  - コマンド: `claude -p --model haiku --output-format json --setting-sources project --plugin-dir <この worktree の plugin> "1と返して"` → 44,654 と 44,024（plugin 無しは 32,694）
- 前提: main は plugin の版ごとの写しの中のファイルを Read で開ける
  - path: plugins/spec-autopilot/hooks/session_start.py:64（問いの書き方の節も同じく絶対パスで指して読ませている）

## 作り方
この spec の ADR のとおり、ADVISE を「索引」と「手順」に分ける。本文に残すのは、価値観を先に読むことと案が 1 つなら進むこと、人に問う (a)(b)(c)、(1)〜(3) の場面と回す agent、opus-advisor は名指しのときだけ、repo の規則が優先、問いの書き方の 1 文。本文に残す句は、今のテストが確かめる文言のまま残す。2 段の相談の手順の細部は `references/advisor-rule.md` に今の文のまま移し、(2)・(3) で相談役か検証役を起動する前に読む文書として、hook の位置から作った絶対パスで本文から指す（問いの書き方の 1 文と同じ作り）。autopilot.md の 2 段目の名指しは、この文書を指すように直す。段の読み替えの 1 行は「上の規則」を「上の規則と指す文書」に直す。テストは、文書へ移した句の assert を消し、hook が名指す文書があって、autopilot.md がそれを名指すことを突き合わせるテストを足す。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | ADVISE を残す句だけに書き直し、文書の絶対パスを定数から足す | 全部 |
| R2 | 外した文を references/advisor-rule.md に今の文のまま移す | 全部 |
| R3 | 細部を外して本文を約 1,600 字にする | 全部 |
| R4 | 問いの書き方の 1 文とそのテストを変えない | 全部 |
| R5 | autopilot.md の 3 か所の名指しと、読み替えの 1 行の語を直す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | spec の無いディレクトリ・自走中の spec のある repo・壊れた入力で hook を起動し、文脈を読む | どれも、残す句と 3 つの agent の名前と文書の絶対パスを含み、そのパスにファイルがある |
| R2 | 手元で実物 | 変える前の ADVISE と、変えた後の ADVISE と文書を、文ごとに突き合わせる | 変える前の文が、本文か文書のどちらかに意味を変えずにあり、落ちた文が 0 |
| R3 | 手元で実物 | 変える前と後の ADVISE の len を同じコマンドで測る。参考に、Haiku の claude -p の初回の文脈量を、変える前と後の plugin で 3 回ずつ測る | len が 1,800 以下。Haiku の値は参考で、前後の平均と振れ幅を PR 本文に書く（1 回の振れ幅が数百トークンあり、差が振れ幅に埋もれうるため合否に使わない） |
| R4 | 手元で実物 | ask_plainly_rule を使うテストを回す | 変えずに通る |
| R5 | 手元で実物 | autopilot.md の差分と、段を既定でなくした設定で hook を起動した文脈を読む | 3 か所が文書を指し、読み替えの 1 行が文書にも当てると読める |

- 目的の確かめ: R3

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: refactor
- 想定する脅威: 事故（短くした本文で main が相談の手順を読まずに相談役を起動する）

## モデル
<!-- 書かなければ既定（実装 sonnet-high・評価 opus-high）。始めから上げる役だけ書く。実装: sonnet-high・opus-medium・opus-xhigh・fable、評価: opus-high・opus-xhigh・fable（評価は既定より下げない） -->

## 自走の範囲
<!-- 必須（`CLI lint` が求める）。6 行とも消さない。`- 範囲:` は「マージ・デプロイ・QA まで」（既定）・「マージまで」・「PR まで」のどれか。
「マージ・デプロイ・QA まで」では、ほかの 5 行も空にできない（デプロイの起動が「なし（マージした commit で QA）」なら、デプロイの確かめだけは空にする。QA の環境・QA の書き込み先は人しか知らないことが多いので、壁打ちで聞く）。
デプロイの起動は「マージで自動」か「コマンド: <1 行のコマンド>」か「なし（マージした commit で QA）」のどれか（ほかは lint が ERROR。デプロイの workflow が無い repo は「なし（マージした commit で QA）」にし、デプロイの確かめを空にする。マージの記録が QA の起点になる。コマンドなら lint が NOTE を出し、承認の前に人に示す。コマンドの起動を park に積んだマージは、本番を変えていないものとして数える）。デプロイの確かめは、待つ workflow の名前を `、` で並べる。
ロールバックは「revert の PR をマージし、デプロイの完了を確かめる」（既定）か「コマンド: <1 行のコマンド>」のどちらか（ほかの形は lint が ERROR にする。夜の間はこの宣言どおりの戻し方だけを受ける）。マージ後の直しの巡に別の予算を持たせるなら「## 制約」に `- マージ後の予算: <分> 分`（無ければ予算と同じ）。
通知は朝の報告の知らせ方で、デスクトップ・Slack の DM・なしのどれか（無ければなし）。`- AWS の profile:` は AWS SSO で操作する spec なら profile の名前、使わないなら「なし」（承認の lint が、見込みの夜の終わりまで SSO が切れないかを見る）。範囲が「マージ・デプロイ・QA まで」なら、デプロイの起動は空にできず、起動がコマンドでデプロイ後の要件も無いときと、起動が「なし（マージした commit で QA）」のとき以外は、デプロイの確かめ（待つ workflow の名前を `、` で並べる）も空にできない -->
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
