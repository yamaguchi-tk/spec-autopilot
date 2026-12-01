# 検証役は、spec の未確認の前提と同じ点の「確かめられない」に、その前提の行の原文を添える

- ADR: docs/adr/2026-12-01-cna-7-checker-quote-format.md

## 目的
目的の spec「人に承認と判断を求めるのを、要る場面だけにする」（docs/specs/2026-12-01-cut-needless-approvals）の子。親の目的は、中身を変えていない spec の承認し直し（観測で 5 件以上、同じ spec を 6 回）と、文脈の無い問いを減らすことで、利用者は分析の観点に「無駄な承認」を挙げ、「そのあたりも一括で修正して　フロー自体の設計に関わる話だと思う」と返した。spec が未確認と書いた前提を検証役が「確かめられない」と返して人に落ちる道を無くすため、検証役がどの未確認の前提を引いたかを、approve が機械で読める行の形で書かせる。approve の数え方と朝の報告は docs/specs/2026-12-01-cna-4-unverified-and-fetch が受け持つ

## 要件
- R1: 検証役（advice-checker と、段の advice-checker-fable）は、確かめられないとした主張が、承認する spec の「## 前提」の `  - 未確認:` を持つ前提と同じ点を指すとき、その主張の行に `（spec の未確認: <前提の行の原文>）` を添えて、その前提の行の原文を引く。同じ点を指さない主張には添えない。前提の行の原文は、spec の前提の行から先頭の `- 前提: ` を除いた文である。

## 非目標
- 親 spec のほかの要件（R1・R2・R3・R4・R5・R7・R8・R9。R6 のうち approve の数え方と朝の報告は cna-4）。ほかの子が受け持つ
- 親 spec の非目標の全部（docs/specs/2026-12-01-cut-needless-approvals/spec.md の「## 非目標」）

## 影響範囲
- 変える: plugins/spec-autopilot/agents/advice-checker.md:31-37（全体）
- 変える: plugins/spec-autopilot/agents/advice-checker-fable.md:24-30（全体）
- 変える: plugins/spec-autopilot/README.md:87（全体）
  - メモ: 相談役 2 本の記録で確かめる承認の説明の「`判定: 反証なし（確かめられない 0 / <n>）`」を、cna-4 の除外に合わせて直す（作り方 3）
- 呼び出し元: なし
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_ladder.py plugins/spec-autopilot/tests/test_advisors.py plugins/spec-autopilot/tests/test_advisor_approval.py -q -n auto

## 変えない挙動
- 検証役の 2 つの定義は、model と effort のほかは同じ本文に保つ: plugins/spec-autopilot/tests/test_ladder.py::test_every_advisor_rung_has_an_agent_with_the_declared_model_effort_and_the_same_body_as_its_default
- 判定の行は今のとおり `判定: 反証なし（確かめられない <n> / <主張の数>）` で、確かめられない 1 以上は断られる: plugins/spec-autopilot/tests/test_advisor_approval.py::test_approve_by_advisor_refuses_when_a_condition_is_missing

## 前提
- 目的に届く: 親 spec（2026-12-01-cut-needless-approvals）の R6 のうち、検証役がどの未確認の前提を引いたかを行の形で示す側を満たす。数から外して朝の報告に並べる側（cna-4）と合わさって、未確認の前提で人に落ちる承認し直しを無くす
- 運用: 利用者が /autopilot で目的の spec を 1 回承認し、子と着手は main と script が人に聞かずに進め、人は朝の報告で block と相談役の否を読む
  - 人の発言: 「無駄な承認」
  - path: plugins/spec-autopilot/commands/autopilot.md:64
- 普通のやり方: 検証役の出力は、行の頭の語（`判定:`・`主張ごとの結果:` の行の形）を approve が読む約束で書く。足す引用も行の中の決まった形にし、自由な文で書かせない（出典: plugins/spec-autopilot/agents/advice-checker.md:35-36、plugins/spec-autopilot/scripts/advisor_approval.py:82-84）
- 過去: 検証役の段（advice-checker-fable）は advice-checker と同じ本文で足し、本文が同じかをテストで見てきた（plugins/spec-autopilot/tests/test_ladder.py:223-242 を読んで確かめた）
- 前提: 検証役は、主張ごとに `<主張の要約>: 成り立つ | 成り立たない | 確かめられない — <読んだ file:line など>` の行を書き、判定の行に確かめられないの数を書く。どの前提を引いたかを示す欄は無い
  - path: plugins/spec-autopilot/agents/advice-checker.md:35-36
  - path: plugins/spec-autopilot/agents/advice-checker-fable.md:28-29
- 前提: 検証役の prompt に、行の先頭が `spec のディレクトリ:` の行で、承認する spec のディレクトリが渡る。検証役はその spec の「## 前提」を読んで原文を引く
  - 未確認: 先に着手する兄弟 cna-3 が session_start.py の ADVISE と commands/autopilot.md に入れる。承認の順（cna-3 の後にこの子）で着手するので、この子の着手の時点では入っている
- 前提: README の承認の説明は、相談役 2 本の記録で確かめる 3 つの承認（block の後の承認し直し・子の承認・軽量フローの M）を、advice-checker の `判定: 反証なし（確かめられない 0 / <n>）` で通ると書く。先に着手する兄弟 cna-4 の後は、子の承認と block の後の承認し直しでこの文が古くなる
  - path: plugins/spec-autopilot/README.md:87
- 前提: 段の表は advice-checker と advice-checker-fable の 2 つを名指しし、2 つの定義の本文は同じである
  - path: plugins/spec-autopilot/scripts/ladder.py:45-46
  - コマンド: `python3 -m pytest plugins/spec-autopilot/tests/test_ladder.py -q -k same_body` → 2 passed

## 作り方
1. advice-checker.md と advice-checker-fable.md の出力の節の `主張ごとの結果:` の説明に、確かめられないの行で、prompt の `spec のディレクトリ:` の行が指す spec の未確認の前提と同じ点なら `— <読んだ file:line など>` の後に `（spec の未確認: <前提の行の原文>）` を添える、と足す。添える原文は、spec の前提の行から先頭の `- 前提: ` を除いた文で、括弧 `（spec の未確認: …）` の中に書く。cna-4 の一致はこの定義で比べる。判定の行の数と「確かめられない」の行の数が合わないときは外さない（断る側）。2 つの定義は同じ文で直し、本文を同じに保つ
2. 判定の行の確かめられないの数は今のとおり数え、確かめられないの行の数と合わせる（数から外すかは approve が決める。cna-4）
3. plugins/spec-autopilot/README.md:87 の「`判定: 反証なし（確かめられない 0 / <n>）`」を、子の承認と block の後の承認し直しでは、確かめられないの行のうち spec の未確認の前提を引いて approve が数えなかった主張を除いた数が 0 で通り、数えなかった主張は朝の報告に並ぶ、と直す。軽量フローの M は今のとおり（未確認の前提があれば入口で人に戻る）と書き分ける

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 2 つの検証役の定義の出力の節に、未確認の前提と同じ点の確かめられないの行へ前提の行の原文を添える形を同じ文で足し、README の承認の説明を合わせる | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | `  - 未確認:` を持つ前提が 1 つある一時の spec と、その点に当たる案を、prompt の先頭に `spec のディレクトリ: <一時の spec>` の行を置いて advice-checker を 1 回起動し、返答を読む | 未確認の前提と同じ点の確かめられないの行にだけ `（spec の未確認: …）` が付き、括弧の中が spec の前提の行から先頭の `- 前提: ` を除いた文と一致する。判定の行は今の形のままで、確かめられないの数が確かめられないの行の数と合う |

- 目的の確かめ: R1

## 制約
- 予算: 20 分
- 大きさ: M
- playbook: bug-fix
- 親 spec: 2026-12-01-cut-needless-approvals
- 親の要件: R6
- 依る spec: 2026-12-01-cna-3-advisor-no-and-goal-stop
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
