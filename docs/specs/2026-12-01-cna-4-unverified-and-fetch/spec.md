# 未確認の前提と同じ点の「確かめられない」を approve が数えず、朝の報告に並べる

- ADR: docs/adr/2026-12-01-cna-4-unverified-and-fetch.md

## 目的
目的の spec「人に承認と判断を求めるのを、要る場面だけにする」（docs/specs/2026-12-01-cut-needless-approvals）の子。親の目的は、中身を変えていない spec の承認し直し（観測で 5 件以上、同じ spec を 6 回）と、文脈の無い問いを減らすことで、利用者は分析の観点に「無駄な承認」を挙げ、「そのあたりも一括で修正して　フロー自体の設計に関わる話だと思う」と返した。spec が未確認と書いた前提を検証役が「確かめられない」と返して人に落ちる道を、approve の数え方で無くす。検証役の出力の形は docs/specs/2026-12-01-cna-7-checker-quote-format が、着手の数え方（親の R7）は docs/specs/2026-12-01-cna-8-fetch-before-start が受け持つ

## 要件
- R1: 相談役 2 本で通す承認（子の承認・block の後の承認し直し・軽量フローの M の承認）で、検証役が「確かめられない」とした主張が、承認する spec の「## 前提」の `  - 未確認:` を持つ前提と同じ点を指すと機械で確かめられれば、approve はその主張を確かめられないの数に入れない。そうして数えなかった主張は、done の後の人への報告（朝の報告）に、spec と前提の行と一緒に並ぶ。同じ点を指すと確かめられないか、`  - 未確認:` を持たない前提なら、今のとおり確かめられないに数える。

## 非目標
- 親 spec のほかの要件（R1・R2・R3・R4・R5・R7・R8・R9。R6 のうち検証役の出力の形は cna-7）。ほかの子が受け持つ
- 親 spec の非目標の全部（docs/specs/2026-12-01-cut-needless-approvals/spec.md の「## 非目標」）
- 軽量フローの M の入口の検査（`  - 未確認:` があれば人に戻す）を緩めること。入口の検査は残す（前の決定〔light.py:8・light_rules.py:109-110〕を覆さない。緩めるなら、件数を測ってから別の子にする。下の「要件と作り方」の緩めた案）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/advisor_approval.py:1-12（全体）
  - メモ: 冒頭の決めの「`確かめられない 0` だけを通す」を、R1 で数えない主張を除いた数に直す
- 変える: plugins/spec-autopilot/scripts/advisor_approval.py:87-115（reply_errors）
- 変える: plugins/spec-autopilot/scripts/morning.py:46-55（_head_lines）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1070-1102（cmd_approve）
- 変える: plugins/spec-autopilot/scripts/goal.py:96-123（child_errors）
- 変える: plugins/spec-autopilot/scripts/light.py:40-47（m_errors）
- 変える: plugins/spec-autopilot/tests/test_advisor_approval.py:364-367（test_reply_errors_is_a_function_of_the_session_and_since_only）
  - メモ: reply_errors の引数と返り値の形を固定するテスト。作り方 1 の形に書き直す
- 呼び出し元: なし
- 同じ入力: CLAUDE_CONFIG_DIR、SPEC_AUTOPILOT_HOME
- 手本: plugins/spec-autopilot/scripts/premises.py:13-26（HOW_ROWS・PREMISE_KINDS・HOW_PATH。前提の節の `  - path:`・`  - 未確認:` の行と、path の書き方の読み方）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_goal_child.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_autopilot_r3_equivalence.py plugins/spec-autopilot/tests/test_import_layers.py -q -n auto

## 変えない挙動
- 未確認の前提を引かない確かめられない 1 は、今のとおり断る: plugins/spec-autopilot/tests/test_advisor_approval.py::test_approve_by_advisor_refuses_when_a_condition_is_missing
- 子の承認で、相談役の条件が欠けていれば今のとおり断る: plugins/spec-autopilot/tests/test_goal_child.py::test_child_is_refused_when_an_advisor_condition_is_missing
- 軽量フローの M の承認で、相談役の記録が通らなければ今のとおり断る: plugins/spec-autopilot/tests/test_light.py::test_m_approve_refuses_without_a_passing_advisor_record
- 朝の報告に人の判断を待つものが並ぶ: plugins/spec-autopilot/tests/test_overnight.py::test_done_prints_the_morning_report_with_what_waits_for_a_human

## 前提
- 目的に届く: 親 spec（2026-12-01-cut-needless-approvals）の R6 のうち approve の数え方と朝の報告を、子の承認と block の後の承認し直しで満たす。軽量フローの M は、未確認の前提があると入口の検査で人に戻るので、この子では届かない（入口の検査は残すと決めた。R6 の文は変えず、M で効かないことを限界として朝の報告と PR 本文に書く）。検証役が引用の行を書く形（cna-7）と合わさって、未確認の前提で人に落ちる承認し直しを無くす。着手の数え方（R7）は cna-8 が受け持つ
- 運用: 利用者が /autopilot で目的の spec を 1 回承認し、子と着手は main と script が人に聞かずに進め、人は朝の報告で block と相談役の否を読む
  - 人の発言: 「無駄な承認」
  - path: plugins/spec-autopilot/commands/autopilot.md:64
- 普通のやり方: spec の前提の行と確かめ方の行は、premises.py の文法（HOW_ROWS・PREMISE_KINDS と、path の書き方の HOW_PATH）で読む。approve が前提の行を読むときも同じ文法を使い、別の読み方を作らない（出典: plugins/spec-autopilot/scripts/premises.py:13-26）
- 過去: 相談役 2 本の承認は、判定の行が `確かめられない 0` のときだけ通す形で入り、判定の行をちょうど 1 本読む形に締めてきた（commit 89768f1・f376dbd を `git log -S"確かめられない 0" -- plugins/spec-autopilot/scripts/advisor_approval.py` で確かめた。今の形は plugins/spec-autopilot/scripts/advisor_approval.py:113）
- 前提: 検証役は、主張ごとに `<主張の要約>: 成り立つ | 成り立たない | 確かめられない — <読んだ file:line など>` の行を書き、判定の行に確かめられないの数を書く。確かめられないの行に `（spec の未確認: …）` を添える形は、まだ無く、後に着手する兄弟 cna-7 が入れる
  - path: plugins/spec-autopilot/agents/advice-checker.md:35-36
- 前提: reply_errors は session と since だけを受け取り、承認する spec の前提を読まない。呼び出し元は cmd_approve・child_errors・m_errors の 3 か所で、引数の形はテストが固定している
  - path: plugins/spec-autopilot/scripts/advisor_approval.py:87
  - path: plugins/spec-autopilot/scripts/autopilot.py:1091
  - path: plugins/spec-autopilot/scripts/goal.py:123
  - path: plugins/spec-autopilot/scripts/light.py:44
  - path: plugins/spec-autopilot/tests/test_advisor_approval.py:364-367
- 前提: 軽量フローの M は、「## 前提」に `  - 未確認:` があれば入口の検査が人に戻し、block の後の承認し直しにも同じ関数を当てる。未確認の前提のある M の spec は reply_errors まで来ても通らない
  - path: plugins/spec-autopilot/scripts/light_rules.py:109
  - path: plugins/spec-autopilot/scripts/light_rules.py:140-145
  - path: plugins/spec-autopilot/scripts/light.py:8-10
- 前提: `確かめられない 0` を通る条件として書く文は、advisor_approval.py の冒頭・light.py の冒頭・commands/autopilot.md の 146・155・167 行・plugins/spec-autopilot/README.md の 20・87 行にある。このうち light.py:7・commands/autopilot.md:146・README.md:20 は軽量フローの M の文で、この子の後も正しい
  - コマンド: `git grep -n "確かめられない 0" -- plugins/spec-autopilot ":!plugins/spec-autopilot/tests"` → advisor_approval.py:8・108・110・113・114、light.py:7、commands/autopilot.md:146・167、README.md:20・87（155 行は「確かめられない 1 以上」で通らないと書く）
- 前提: premises.py は stages だけを import する下の層で、advisor_approval.py から import しても import の輪にならない
  - path: plugins/spec-autopilot/scripts/premises.py:1-6
  - path: plugins/spec-autopilot/scripts/advisor_approval.py:21-22
- 前提: 朝の報告の頭の行は _head_lines が組み、人の判断を待つものを 1 行に並べる
  - path: plugins/spec-autopilot/scripts/morning.py:46-53

## 作り方
1. advisor_approval.py に、返答 1 本の判定を 1 つの関数 `reply_verdict(role, reply, d)` にまとめる。role は ADVISOR か CHECKER、reply は返答の本文、d は承認する spec のディレクトリの Path で、`(errors, excused)` を返す（errors は否か形の違いの理由の一覧で、空なら可。excused は作り方 2 で数えなかった主張の一覧）。相談役の返答は今の `承認:` の行の検査、検証役の返答は今の `判定:` の行の検査に作り方 2 の除外を当てる。reply_errors の引数は `reply_errors(session, since, d)`（session: セッションの id、since: 起点の時刻、d: 承認する spec のディレクトリの Path。この名前とこの位置）で、返り値は `(errors, excused)` とする。reply_errors は、相談役と検証役の最後の返答に reply_verdict を当てる。後に着手する兄弟 cna-3 は、窓の中の否の数え方にもこの reply_verdict を使う
2. reply_verdict は、検証役の返答の `確かめられない` の行ごとに、次を全部満たすときだけ数から外す。添える原文は、spec の前提の行から先頭の `- 前提: ` を除いた文で、括弧 `（spec の未確認: …）` の中に書く。cna-4 の一致はこの定義で比べる。判定の行の数と「確かめられない」の行の数が合わないときは外さない（断る側）
   - (a) 括弧の中の原文が、spec の「## 前提」の `- 前提: ` の行から先頭の `- 前提: ` を除いた文と、前後の空白を除いて一致する
   - (b) その前提の下（次の `- ` の行まで）に `  - 未確認:` の行がある
   - (c) 主張の `—` の後ろから、premises.HOW_PATH で path の書き方（`<path>` か `<path>:<行>`）を切り出し、そのどれかが、その前提の `  - path:` の行のパスと（os.path.normpath で）一致するか、パスかそのファイル名が、前提の文か `  - 未確認:` の行に語として出る。語として出るとは、前後の字が英数字・`_`・`-`・`.`・`/` でない形で部分文字列として出ることをいう。`  - path:` を持たない前提は、前提の文か `  - 未確認:` の行の語でだけ確かめる。`—` の後ろに path の書き方が無い主張は外さない
   - 1 つの前提で外すのは 1 件まで（同じ前提を引く 2 件目からは数える）。判定の行の確かめられないの数から外した件数を引いて 0 になるときだけ可にする。前提の節は premises.py の PREMISE_KINDS で行の種類を読み、別の読み方を作らない
3. 外した主張は、呼び出し元へ excused として `[{"claim": <主張の行>, "premise": <前提の行>}]` の形で返す。goal.py の child_errors も `(errors, excused)` を返す。autopilot.py の cmd_approve は、通ったとき excused を state.json の `excused_unverified` に書く（子の承認は enqueue が、block の後の承認し直しは begin の後の save_state が、同じ s を保存する）。通らないときは書かない。light.py の m_errors は reply_errors に d を渡し、excused は使わない（軽量フローの M は未確認の前提があると入口で人に戻るので、excused は無い）
4. morning.py の _head_lines は、state.json の `excused_unverified` があれば、`未確認の前提で数えなかった確かめられない: <主張の行>（前提: <前提の行>）` を 1 件 1 行で並べる
5. advisor_approval.py の冒頭の決めを、R1 で数えない主張を除いた確かめられないの数で通す形に直す。light.py:7・commands/autopilot.md:146・README.md:20 は軽量フローの M の文で、M は未確認の前提があると入口で人に戻るので、この子の後も正しく、変えない。commands/autopilot.md:155・167 と README.md:87（子の承認と block の後の承認し直しの文）はこの子では変えない。commands/autopilot.md:155・167 は後に着手する兄弟 cna-3 が、README.md:87 は後に着手する兄弟 cna-7 が、この子の除外に合わせて直す（この子で変えると変えるファイルが 7 本になり、子の大きさ M を超える）
6. テストは検証役の記録を fixture で置くので、cna-7 より先にマージしても回る

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | approve が、検証役が引いた前提の行の原文・`  - 未確認:` の有無・主張の根拠と前提の確かめ方か文の重なりを機械で見て数から外し、state.json に残して朝の報告に並べる | 一部（軽量フローの M は、未確認の前提があると入口の検査で人に戻るので、この子では外さない） |
- 緩めた案: R1（軽量フローの M の入口と承認し直しの検査から「未確認の前提があれば人に戻す」を外し、M でも未確認の前提を引く確かめられないを数えない。得るもの: 軽量フローの M でも、未確認の前提だけで人に落ちない。失うもの: 人が spec を見ない軽量フローで、人が確かめていない前提のまま自走が始まる。M を人に戻すと決めた前の決定〔light.py:8〕を覆す）

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の CLAUDE_CONFIG_DIR に、検証役の記録（確かめられない 1 件が spec の未確認の前提を引き根拠の path が重なる／`  - path:` を持たない未確認の前提を引き根拠のファイル名が `  - 未確認:` の行に語として出る／引かない／spec に無い前提を引く／未確認の前提を引くが根拠が重ならない／同じ前提を 2 件が引く／判定の行の数と確かめられないの行の数が合わない）を置き、`approve --queue --by-advisor` を回す。未確認の前提を持つ軽量フローの M の spec に `light.py approve` も回す | 前の 2 つだけ通り、state.json の `excused_unverified` にその主張が残り、朝の報告にその主張と前提の行が出る。ほかの 5 つは今のとおり断られる。軽量フローの M は今のとおり入口で断られる |

- 目的の確かめ: R1

## 制約
- 予算: 50 分
- 大きさ: M
- playbook: bug-fix
- 親 spec: 2026-12-01-cut-needless-approvals
- 親の要件: R6
- 想定する脅威: 検証役が確かめていない主張に spec の未確認の前提を引いて、人の承認を飛ばす（approve は前提の行の一致・`  - 未確認:` の有無・主張の根拠と前提の確かめ方か文の重なりを機械で見て、1 つの前提で外すのは 1 件まで。数が合わなければ外さない。外した主張は朝の報告に必ず並べる）
- マージ後の予算: 30 分

## 自走の範囲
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
