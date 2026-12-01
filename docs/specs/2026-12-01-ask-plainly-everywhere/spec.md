# 人に判断を求める文の書き方を、/autopilot の外のセッションにも当てる

- ADR: docs/adr/2026-12-01-ask-plainly-everywhere.md

## 目的
/autopilot・/spec の外で出した問い（pre-pr-review で止まったときの相談）が、内部の呼び名だらけで、人に「今回は読んでもよくわからなかった」「HITLでの問いを人間が判断しやすいようにしてほしい」と返された。commands/spec.md の「問いの書き方」は /autopilot・/spec の流れの中でしか効かない。人は効く範囲を「plugin の全セッション」に決めた。できあがると、plugin を入れたどのセッションでも、人に判断を求める文が問いの書き方の 1〜5 に沿う。

## 要件
- R1: SessionStart の hook が文脈を返すとき（spec の有無と起動の種類によらず、hook が状態を読めなかったときも）、相談役の規則は、/autopilot・/spec の流れの外で人に判断を求める文も問いの書き方の 1〜5 に従う、という 1 文を含む。/autopilot・/spec の流れの中（done の後を含む）は、今までどおりその流れの決まりに従う。
- R2: R1 の文が名指す問いの書き方の節は、plugin を入れたどの repo のセッションからも開ける場所を指し、指す先にその節と 1〜5 の項がある。
- R3: commands/spec.md の問いの書き方の前置きは、/autopilot・/spec の外で人に判断を求める文にも、相談役の規則がこの節の 1〜5 を当てると書く。

## 非目標
- 問いの書き方の 1〜6 の中身は変えない
- /autopilot の done の後（autopilot.md の C の 6 など）の決まりは変えない（R1 の「流れの外」に入れない）
- 文の形を機械で検査する仕組み（hook で問いを止めるなど）は作らない

## 影響範囲
- 変える: plugins/spec-autopilot/hooks/session_start.py:27-63（ADVISE）
- 変える: plugins/spec-autopilot/commands/spec.md（全体）
  - メモ: 変えるのは 27 行目の「## 問いの書き方」の前置きの 1 文だけ
- 呼び出し元: plugins/spec-autopilot/hooks/session_start.py:133
- 呼び出し元: plugins/spec-autopilot/hooks/session_start.py:139
- 手本: plugins/spec-autopilot/tests/test_autopilot.py:1672-1678（advisor_rule。規則が名指すものが plugin の中にあるかを確かめる）
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_ladder_setup.py plugins/spec-autopilot/tests/test_spec_command.py -q -n auto
  - メモ: test_ladder_setup.py:215-220 は、既定の段のとき文脈に「ladder.py」「読み替え」が無いことを確かめる。足す 1 文にこの 2 語を入れない。test_spec_command.py は commands/spec.md を読む

## 変えない挙動
- 相談役の規則の block を返す: plugins/spec-autopilot/tests/test_autopilot.py::test_session_start_gives_the_advisor_rule_outside_any_spec
- 自走中の spec の状態を並べて返す: plugins/spec-autopilot/tests/test_autopilot.py::test_session_start_gives_the_advisor_rule_next_to_a_building_spec
- 人に問う 3 つの範囲: plugins/spec-autopilot/tests/test_autopilot.py::test_session_start_advisor_rule_asks_the_human_only_about_facts_permissions_and_purpose_changes

## 前提
- 目的に届く: 文脈に入れるだけで、main が従うかは機械で確かめない。従わなかった事例が出たら、人の返事（「わからない」など）で見つける
- 運用: plugin を入れた人のセッションの起動・再開・compaction・clear のたびに hook が文脈に入れ、main が人に問う文を書くときに読む
  - path: plugins/spec-autopilot/hooks/session_start.py:10（全 repo に届く場所がここだけ）
  - 人の発言: 「HITLでの問いを人間が判断しやすいようにしてほしい」
- 普通のやり方: 全セッションに効かせる規則は、SessionStart の additionalContext に入れる（この plugin の相談役の規則と同じ）
- 過去: 問いの書き方の節は、2026-11-28・29 の壁打ちで人が「よくわからない」と返した事例から足した（spec.md:29 の事例の文）
- 前提: 相談役の規則は、spec の有無によらず、hook が状態を読めなかったときも文脈に入る
  - path: plugins/spec-autopilot/hooks/session_start.py:133
  - path: plugins/spec-autopilot/hooks/session_start.py:139
- 前提: 問いの書き方の節は commands/spec.md にあり、1〜6 の番号の項を持つ
  - path: plugins/spec-autopilot/commands/spec.md:25-36
- 前提: main は、plugin の版ごとの写しにある commands/spec.md を、Read で開ける
  - 未確認: Read の権限は利用者の設定ごとに違い、repo の中では確かめられない。このセッションでは、plugin の写しの中のファイルを agent が読めていた

## 作り方
この spec の ADR のとおり、ADVISE の後ろに 1 文を足す。文は問いの書き方の節を、hook のファイルの位置（Path(__file__)）から作った commands/spec.md の絶対パスと、定数にした見出し「## 問いの書き方」で名指しし、1〜5 の要点を括弧で添える。テストは、hook の出力からパスと見出しを取り、そのファイルに見出しの行と 1〜5 の項があることを突き合わせる。文には「ladder.py」「読み替え」の語を入れない（既定の段の文脈に無いことをテストが確かめている）。節の本文は写さない。commands/spec.md の前置きに、相談役の規則がこの節を外にも当てると 1 文足す。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | ADVISE の文字列の後ろに 1 文を足す（ADVISE を使う 2 か所がそのまま運ぶ） | 全部 |
| R2 | パスを hook の位置から作った絶対パスにし、見出しを定数にしてテストで突き合わせる | 全部 |
| R3 | 前置きの最後に 1 文を足す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | spec の無いディレクトリ・自走中の spec のある repo で hook を起動し、文脈を読む。hook が状態を読めない場合はテストで起こす | どれも 1 文を含む |
| R2 | 手元で実物 | hook の出力からパスと見出しを取り、そのファイルを読む | ファイルがあり、見出しの行と 1〜5 の項がある |
| R3 | 手元で実物 | commands/spec.md の差分を読む | 前置きに 1 文が足され、ほかの文は変わらない |

- 目的の確かめ: R1

## 制約
- 予算: 45 分
- 大きさ: M
- playbook: feature
- 想定する脅威: 事故（main が問いの書き方を読まずに人に問う）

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
