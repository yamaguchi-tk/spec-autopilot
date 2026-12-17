# マージしてデプロイしないと確かめられない開発を、QA が通るまで自走で回す

- ADR: docs/adr/2026-12-18-deploy-qa-loop.md

## 要点
- できあがるもの: マージ → デプロイ → 本物での QA → 原因を調べて次の PR、を期待する動作が全部通るまで、人に戻らずに回せる `/autopilot`
- できないこと: ログイン切れ・自動許可の拒否・人にしかできない操作（ボタンを押すなど）での停止は無くならない。デプロイの失敗を自動で巻き戻すこともしない
- 例: bot の直しをマージすると、デプロイを待って試験用のチャネルで動かす。答えが期待と違えばログで原因を調べ、直した PR をマージしてもう一度動かす

## 目的
人の発言（2026-12-18）: 「PRマージでデプロイしてQAしないと検証できない」「検証のループを回して　要件を満たす状態にして欲しい」「autopilotで出来るようにしたい」。

## 課題
マージ・デプロイ待ち・QA・次の PR の流れは今もあるが、実際の repo では次の所で切れる。1 と 2 は偽の gh を使うテストで再現した。
1. デプロイの workflow を 2 つ並べると、片方が起動しない PR で失敗扱いになり、人に戻すよう案内される。変えた場所によって起動が変わる業務の repo では、起動しないマージが普通にある。0.1 系で直した挙動が、0.2.0 の作り直しで消えた
2. 範囲が「マージ・デプロイ・QA まで」でも、`- デプロイの起動:` が雛形の初期値の「なし」のままだと、デプロイが失敗していても完了になる。12-17 の業務の spec がこの形で承認された
3. workflow を表示名で書くと、同じ名前が 2 つある repo で読めずに止まる。12-17 に 1 件、合意の直しと承認し直しが要った
4. デプロイしないと確かめられない依頼でも、範囲が「PR まで」になり、QA が人に残る。12-12 以降の業務の spec で 4 本（人がマージを見ると決めていたものを含む）
5. QA の記録は毎回上書きされ、落ちた動作の原因を調べてから直す手順も無い

## 期待する動作
- B1: 並べたデプロイの一部か全部がそのマージで起動しなくても、起動したものが成功し、起動しなかったものの直前の実行が成功なら、人に戻らず QA へ進む。直前の実行が失敗なら進まない
- B2: 「マージ・デプロイ・QA まで」の spec は、デプロイを待たない書き方と、workflow をファイル名で書いていない書き方では承認できず、直し方が出る
- B3: デプロイしないと確かめられない依頼では、spec の草案の範囲が「マージ・デプロイ・QA まで」になり、人が承認のときに見て決める
- B4: QA で落ちた動作は、ログなどで原因を確かめ、落ちた入力・結果・原因を次の PR に残してから直す。同じ動作が続けて落ちたら、同じ直し方を重ねず設計を見直す

## QA 方法
- B1: 一時の git repo と偽の gh で、一部だけ起動・全部起動しない・直前が失敗・直前が実行中・実行が 1 つも無い、の 5 つの形を動かす。加えて、実際に片方が起動しなかったマージを持つ repo の実行の一覧を読むだけで取り、判定に通す
- B2: 一時の repo で、起動が「なし」・表示名・ファイル名の 3 つの spec に lint と承認を打ち、ファイル名だけが通ることを見る。承認済みの spec が lock・check・merge・qa で止まらないことも見る
- B3: マージで自動のデプロイがある repo を模した依頼で草案を書かせ、範囲と 2 つのデプロイの行を見る
- B4: 手順書と評価役の指示を読み、落ちた後の順番と残す場所が食い違わないことを確かめる。実際の業務での周回は、利用者が plugin を更新した後の最初の 1 本の記録で見る（この spec の完了の条件には入れない）

## 先に決めること
- D1: マージで起動しなかったデプロイは、同じ workflow の直前の実行が成功なら、成功と同じに扱う（影響が大きい: 12-16 に決めた「マージした commit を含む実行だけを認める」を、起動しなかったときだけゆるめる。workflow を無効にしていても進むので、本物での QA が最後の歯止めになる）
- D2: 周回の回数・時間・費用に上限は置かない（今の決まりのまま。影響が大きい: 費用）
- D3: 範囲の初期値は「マージまで」のままにし、デプロイしないと確かめられないときだけ広い範囲を草案で勧める。本番への自動のデプロイを許すかは、人が承認で決める（影響が大きい: 安全）

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時の git repo と偽の gh。実際の repo は実行の一覧を読むだけ
- QA の書き込み先: 一時ディレクトリだけ
- 人の作業: なし（偽の gh を使うテストと、実際の repo の実行の一覧の読み取りを試し、どちらもログインと許可の追加なしで動いた）
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:

## 要件
1 本目の PR の分（B1・B2）。B3・B4 の手順の文は 2 本目で書く。
- R1: マージの commit とその後の commit に workflow の実行が無く、マージから 10 分たち、マージの commit のほかの実行が全部終わっているとき、`qa` は、その workflow の、マージより前の既定のブランチの commit での最新の実行（skipped を除く）を見る。成功なら進んで「起動しなかった」と実行の URL を出し、成功以外で終わっていれば rc 1、終わっていなければ rc 3 にする。
- R2: R1 の条件を満たす前と、マージの commit のほかの実行のうち push から続くもの（CI など）が終わって 5 分たつまでは、rc 3 で待つ（CI の後に起動するデプロイが一覧に載るのを待つ）。マージの commit のタグか別のブランチでその workflow が回っていれば、終わるまで rc 3、終わっていれば rc 1 にする。実行が 1 つも無い workflow は、今までどおり理由と次にすることを出して rc 1 にする。
- R3: 範囲が「マージ・デプロイ・QA まで」のとき、`lint` と、新しい合意の `approve` は、`- デプロイの起動:` が無い・空・「なし」で始まる spec と、`- デプロイの確かめ:` が空か、`.yml`・`.yaml` で終わらない名前を含む spec を ERROR にし、直し方を出す。ほかの範囲の spec と、承認済みの合意での `approve`・`lock`・`check`・`merge`・`qa` は止めない。

## 物差し
- R1: `python3 -m pytest plugins/spec-autopilot/tests/test_deploy_not_started.py -q -k r1_`
- R2: `python3 -m pytest plugins/spec-autopilot/tests/test_deploy_not_started.py -q -k r2_`
- R3: `python3 -m pytest plugins/spec-autopilot/tests/test_deploy_lines.py -q`
- 守る: plugins/spec-autopilot/tests/test_deploy_not_started.py、plugins/spec-autopilot/tests/test_deploy_lines.py、.github/workflows/*
- 逃げ道の許可: なし

## 非目標
- デプロイの失敗の自動の巻き戻し
- workflow の `paths` を読んで起動を予測すること
- GitHub Actions 以外のデプロイの待ち
- 承認済みで進行中の spec の書き方の直し

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py（deploy_state・deploy_failure・cmd_lint・cmd_approve）
- 変える: plugins/spec-autopilot/templates/spec.md（デプロイの 2 行の説明）
- 変える（2 本目）: plugins/spec-autopilot/commands/spec.md の 3、commands/autopilot.md の 5（今 3,996 字・上限 4,000 字なので、足す分だけ削る）、agents/autopilot-reviewer.md の QA の節
- 同じ文書を変える別の作業: `docs/specs/2026-12-18-verify-facts-before-approval`（autopilot.md の 2 と autopilot-reviewer.md）。先に入った方を取り込む
- 手本: plugins/spec-autopilot/tests/test_deploy_recovery.py:95-109、0.1 系の `docs/specs/2026-12-10-deploy-not-triggered`
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_deploy_recovery.py plugins/spec-autopilot/tests/test_deploy_recovery_runs.py plugins/spec-autopilot/tests/test_min_qa.py plugins/spec-autopilot/tests/test_min_lint.py plugins/spec-autopilot/tests/test_min_approve.py plugins/spec-autopilot/tests/test_human_work.py plugins/spec-autopilot/tests/test_goal_loop.py plugins/spec-autopilot/tests/test_context_budget.py -q -n auto

## 制約
- 予算: 240 分
- 想定する脅威: 事故と手抜き（デプロイされていない環境を確認済みにする）。agent が記録を意図して書き換える攻撃は考えない
