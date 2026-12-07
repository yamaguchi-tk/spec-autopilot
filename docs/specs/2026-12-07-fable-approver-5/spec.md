# 段の文書を、spec の最初の承認を相談役 2 段で決める形にする

- ADR: docs/adr/2026-12-07-fable-approver-5.md

## 目的
人の発言:「Fableを承認役にして自律的に進められるようにしたい」「当初の計画からの変更もFableの意見が合理的で問題なければ進めてよい」「HITLの時間の待ちがもったいない」「広げて進める」。

親の spec（docs/specs/2026-12-06-fable-approver）の R4 の残り（/autopilot の段の文書）を受け持つ。子 4（PR 367）で SessionStart の規則と /spec の壁打ちの道は、spec の最初の承認を相談役 2 段で決める形になった。ところが /autopilot の合意の段（b-agree.md の B の 4・5）は spec を人に示して承認を待ち、壁打ちの段（prepare-a.md）は草案を人に示して OK を求め、目的の spec も人に示して承認を受ける。人に戻るときの段（return.md）は、最初の承認と、満たすかを `全部` から `一部` に下げる承認し直しを人に回すと書いたまま（子 3 で approve はこれを相談役 2 段で受けるようになった）。できあがったら、/autopilot でも spec の最初の承認（目的の spec を含む）と要件を緩める承認し直しを相談役 2 段で決め、spec を人に示すのは approve が人の返事を求めたときだけになる。

## 要件
- R1: references/stages/b-agree.md の B の 4・5 は、lint と照合役の後に相談役 2 段（fable-advisor → advice-checker）を回して `CLI approve <dir> --by "<要約>" --by-advisor` を打ち、approve が人の返事を求めたとき（相談役の否、検証役の反証ありか確かめられない 1 以上、approve の ERROR）だけ、今の 4 の中身を人に示して承認を受けると書く（人の返事を受けたら `--by-advisor` を付けずに approve を打つ）。「## 要件と作り方」に `一部（…）` の要件がある spec も同じ 2 段で決め、人に示すときは今どおり先頭に置く。QA の方向性の `- unverified の承認:`・`- 代役の理由:` の行は、相談役 2 段に渡す spec の中で相談役が読み、人に示すときは今どおり先頭に置く（人に戻す条件は approve の門と相談役の否・検証役の反証ありだけにする）。軽量フローの相談役 2 段が通さず B の 4 に来た spec は、2 段を回し直さずに人に示す。approve の NOTE を人に示して返事を待たずに進む文は残す。まとめて承認する（`--queue`）手順は人の承認のまま変えない。
- R2: b-agree.md の B の 3 の相談役の文（今は「5 つの場面のうち承認の前に当たる 2 つ」と書く）は、承認の前に回す相談（IaC の初回の apply を含む spec・人が相談役を名指ししたとき）を、B の 4 の承認の 2 段の相談と 1 回にまとめると書く（同じ spec で 2 段の相談を 2 回回さない）。場面の数を書くなら、SessionStart の規則と同じ 6 つにする。
- R3: references/stages/prepare-a.md の、要件と完了条件が明示された依頼の項（31 行）は、推奨で埋めた草案を B の 1〜4 で書いて承認まで回し、人に問うのは問いが残ったとき（SessionStart の規則の (a)・(b) と門が人を求めたとき）だけと書く。「推奨のままでよければ、この spec の承認として OK と返してください」の文は、門が人を求めて spec を示すときに添える形にする。
- R4: prepare-a.md の目的の spec の項（42・44 行）は、目的の spec の承認も B の 4 の 2 段で決め（`CLI approve <dir> --by "<要約>" --goal --by-advisor`）、門が人を求めたときだけ人に示して `--goal` で承認を受けると書く。示すときの 1 文（子は相談役 2 本で承認すること、人が子を全部見たいならまとめて承認を選べること）は残す。44 行の目的の spec の手順は、承認を `--goal --by-advisor` か人の返事の `--goal` のどちらでも受けると読める形にする。
- R5: references/stages/return.md の、相談役で通らないときの並び（18 行）から「満たすかを `全部` から `一部（…）` に下げる直し」を外し、承認し直しの手順で通らないものの並び（26 行）から「初回の承認（discovery）」（B の 4 で回す）と満たすかの条件（末尾の「満たすかの列の記録が無い」を含む）を外す（queued の spec の承認と、範囲の節・軽量フローの大きさの条件は今のまま人に回す）。
- R6: 3 本の段の文書の字数は、同じ文書の言い回しを詰めても収まらないときだけ tests/context-budget.json の上限を上げ、上げた文書・字数・理由を PR 本文に書く（ほかの文書の上限は変えない）。

## 非目標
- まとめて承認する（`--queue`）手順・軽量フロー（light.md）・done の後の承認し直し（c-after-done.md）を相談役に任せること
- SessionStart の規則・advisor-rule.md・commands/spec.md・README を直すこと（子 4 で済んだ）
- approve・lineup・light など scripts の判定を変えること（goal.py の docstring の文言を除く）
- Stop hook の問いの形と問いの種類の値、(c) の例外の手続き（references/c-exception.md）を変えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/references/stages/b-agree.md（全体）
  - メモ: R1・R2。16 行の B の 3 の相談役の文と、17・18 行の B の 4・5 だけ
- 変える: plugins/spec-autopilot/references/stages/prepare-a.md（全体）
  - メモ: R3・R4。31・42・44 行だけ
- 変える: plugins/spec-autopilot/references/stages/return.md（全体）
  - メモ: R5。18・26 行だけ
- 変える: plugins/spec-autopilot/scripts/goal.py（全体）
  - メモ: R4。2 行のモジュールの docstring の文言だけで、判定は変えない
- 変える: plugins/spec-autopilot/tests/context-budget.json（全体）
  - メモ: R6。3 本のうち詰めて収まらないものの上限だけ
- 変える: plugins/spec-autopilot/tests/test_goal_command.py（全体）
  - メモ: R4。19 行の MARKER と、39-50 行の目的の承認の呼び出しの assert（`--by-advisor` を付けないと確かめている）を、44 行の新しい呼び出しに合わせる
- 呼び出し元: なし
- 手本: plugins/spec-autopilot/commands/spec.md:63-65（子 4 で直した壁打ちの道の 6。2 段と approve --by-advisor の書き方）
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_context_budget.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py plugins/spec-autopilot/tests/test_goal_command.py plugins/spec-autopilot/tests/test_goal_child.py plugins/spec-autopilot/tests/test_handbook.py plugins/spec-autopilot/tests/test_spec_command.py plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_goal_carried_lows.py -q -n auto

## 変えない挙動
- 目的の spec の手順の CLI の呼び出しが実物の argparse で通る（目的の承認の `--by-advisor` の assert は R4 で直す）: plugins/spec-autopilot/tests/test_goal_command.py::test_goal_procedure_invocations_parse_with_the_real_argparse
- 段の文書の名指し: plugins/spec-autopilot/tests/test_handbook.py
- 問いの種類の写しが Stop hook と同じ順: plugins/spec-autopilot/tests/test_goal_carried_lows.py::test_question_kinds_written_in_the_docs_match_stop_question_kinds_in_order
- 文書の字数の上限: plugins/spec-autopilot/tests/test_context_budget.py

## 前提
- 目的に届く: これで、/autopilot の段の文書が main に spec の最初の承認を人に示させなくなる。相談役 2 段の否・反証あり・approve の ERROR（QA の書き込み先・未確認の前提・iac・許可の外のデプロイの起動）のときは、今どおり人に示す
- 運用: 人は依頼を出し、相談役 2 段が通さなかった承認と、人しか知らない事実と、1 操作ごとの許可にだけ答える。相談役が承認したことは、朝の報告と PR 本文の承認者の行で後から読む
  - 人の発言: 「当初の計画からの変更もFableの意見が合理的で問題なければ進めてよい」
- 普通のやり方: 子 4 で直した壁打ちの道（commands/spec.md の 6）の書き方に沿う。出典は plugins/spec-autopilot/commands/spec.md:63-65
- 過去: 親の spec（人が 2026-12-06 に承認）の R4 と、その ADR（docs/adr/2026-12-06-fable-approver.md）の Decision。子 1〜4（PR 362・365・366・367）。Issue の番号の名指しは無い
- 前提: approve --by-advisor は discovery の spec の最初の承認（`--goal` を含む）を受ける。queued の spec の承認は human_errors が、`- 親 spec:` の無い discovery の spec の `--queue --by-advisor` は goal.child_errors が断り、どちらも人の返事を求める
  - path: plugins/spec-autopilot/scripts/autopilot.py:1084-1086、plugins/spec-autopilot/scripts/autopilot.py:1063-1066、plugins/spec-autopilot/scripts/autopilot.py:1100-1105、plugins/spec-autopilot/scripts/goal.py:225-226
- 前提: b-agree.md の B の 4・5 は spec を人に示して承認を待ち、16 行は「5 つの場面」と書く（SessionStart の規則と advisor-rule.md は子 4 で 6 つの場面になった）
  - path: plugins/spec-autopilot/references/stages/b-agree.md:16-18、plugins/spec-autopilot/references/advisor-rule.md:13
- 前提: approve の最初の承認の門は QA の書き込み先・未確認の前提・iac・許可の外のデプロイの起動を見て、`- unverified の承認:`・`- 代役の理由:` の行は見ない。b-agree.md の 10・17 行はこの 2 行を承認のときに人に示すと書く
  - path: plugins/spec-autopilot/scripts/light_rules.py:98-153、plugins/spec-autopilot/references/stages/b-agree.md:10
  - メモ: 親の R4 は人に問う範囲を門が人を求めたときなどに「限る」ので、この 2 行は門に足さず相談役が読む（門に足すのは親の R2 を広げる決定で、この子の外）
- 前提: 軽量フローの M は相談役 2 段が通さないと B の 4 で人に示す
  - path: plugins/spec-autopilot/references/stages/light.md:8
- 前提: return.md は初回の承認と満たすかを下げる承認し直しを人に回すと書く
  - path: plugins/spec-autopilot/references/stages/return.md:18、plugins/spec-autopilot/references/stages/return.md:26
- 前提: 3 本の段の文書の字数は上限に近い
  - コマンド: `python3 -c "print(len(open('plugins/spec-autopilot/references/stages/b-agree.md',encoding='utf-8').read()))"` → 8828（上限 8828）。prepare-a.md 10103（上限 10108）、return.md 4384（上限 4425）

## 作り方
b-agree.md の B の 4 を、相談役 2 段と `approve --by-advisor` に替え、今の 4 の示す中身は門が人を求めたときに示すものにする。B の 3 の承認の前の相談は B の 4 の相談にまとめる（2 段の相談の手順の重複を消すので字数が減る）。prepare-a.md の 31 行の草案の項と 42 行の目的の spec の項を B の 4 に寄せ、44 行の見出しの「人が 1 回承認し」を「1 回承認し」にし、手順の承認の呼び出しを `--goal --by-advisor` にする。それを名指す test_goal_command.py の MARKER と呼び出しの assert、goal.py の docstring（2 行）も同じに直す。return.md の 18・26 行から最初の承認と満たすかの条件を外す。字数は同じ文書の言い回しを詰めて収める。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | B の 4・5 を相談役 2 段と approve --by-advisor に替え、人に示すのを門が人を求めたときにする | 全部 |
| R2 | B の 3 の承認の前の相談を B の 4 の相談にまとめる | 全部 |
| R3 | prepare-a.md の草案の項を B の 1〜4 に寄せる | 全部 |
| R4 | 目的の spec の項を approve --goal --by-advisor にし、見出し・テスト・docstring を直す | 全部 |
| R5 | return.md の 18・26 行から最初の承認と満たすかの条件を外す | 全部 |
| R6 | 同じ文書の言い回しを詰め、収まらない文書だけ上限を上げて PR 本文に理由を書く | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | b-agree.md の差分を読み、一時の repo の discovery の spec に相談役 2 段の記録を置いて B の 4 の書く `CLI approve` を打つ | 4 が 2 段と approve --by-advisor で、人に示すのは門が人を求めたときと、軽量フローの 2 段が通さなかったときだけ。approve が spec を承認する |
| R2 | 手元で実物 | b-agree.md の 16 行の差分を読む | 承認の前の相談が B の 4 の相談と 1 回にまとまり、「5 つの場面」が無い |
| R3 | 手元で実物 | prepare-a.md の 31 行の差分を読む | 草案を人に示して OK を求めるのが、門が人を求めたときだけになっている |
| R4 | 手元で実物 | prepare-a.md の 42・44 行の差分を読み、test_goal_command を回す | 目的の spec の承認が --goal --by-advisor で、手順の CLI の呼び出しが argparse で通る |
| R5 | 手元で実物 | return.md の差分を autopilot.py の advisor_gate_errors と突き合わせる | 通らないものの並びが approve の門と合う |
| R6 | 手元で実物 | test_context_budget.py を回す | 通る |

- 目的の確かめ: R1

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: feature
- 親 spec: 2026-12-06-fable-approver
- 親の要件: R4
- 想定する脅威: 事故（段の文書が、人しか知らない事実や 1 操作ごとの許可を含む spec の承認まで、人に示さずに相談役に任せるよう読める）

## モデル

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
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
