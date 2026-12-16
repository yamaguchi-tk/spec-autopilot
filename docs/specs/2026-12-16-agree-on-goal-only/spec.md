# 人との合意を目的・期待する動作・QA 方法・許可の範囲に絞り、QA が通るまで複数の PR を続ける

- ADR: docs/adr/2026-12-16-agree-on-goal-only.md

## 要点
- できあがるもの: 人が決めるのは目的・課題・期待する動作・QA 方法・自走の範囲と、後から直しにくいか影響が大きい設計だけになる。その設計は、作り始める前に洗い出して決める。残りは AI が決めて変えられ、期待する動作が全部 QA で確かめられるまで、PR を何本でも続ける。
- できないこと: 費用・日数・PR の本数では自動で止まらない。ログイン切れ、自動許可の判定による拒否、1 操作ごとの確認が要る操作では今までどおり止まる。更新の前に承認した spec は、新しい節を足して承認し直す。
- 例: 「メモリ機能。期待する動作は 3 つ」を承認すると、1 本目の PR をマージした後、人に聞かずに要件とテストを書き換えて 2 本目へ進み、3 つとも QA で確かめたら done になる。

## 目的
人の依頼（2026-12-16）: 「目的、課題、期待する動作、QA方法あたりを伝えて、あとはそれを実現するのはモデルとハーネスの役割」「実装に移行できるほど具体化出来ていなければ、壁打ちで具体に落とす」「数日かけて自走してもいいくらい 人間に聞きすぎる」「設計も必要であれば聞いてよい」「後から修正できない、しにくいもの、影響が大きいものは先に決めたい」。

観測した失敗（利用先の repo の runs.jsonl と会話の記録）:
- 最小版に作り直してから人に戻した 24 件（版の移行の 17 件を除く）のうち 11 件は、この plugin の規則が止めた。承認し直しと lock の手続き 7、評価役の high 2 回 3、done を記録できない 1
- spec の全文の sha を承認に結んでいるので、ADR の番号や 1 文の直しでも承認し直しになった
- QA の行が無い spec が承認まで通り、マージの後に done を記録できなかった spec が 2 本
- 壁打ちで実装の選択まで人に順に聞き、人は推奨を 8 回選んだ。後で fable-advisor に聞くと、その一部は作らない側に変わった
- 1 本マージすると次の PR を始める手順が無く、人が「残りの作業は？」と毎回指示した

## 先に決めること
- D1: 依頼に合意の節の中身と許す範囲が全部書かれていれば、人の返事を待たず fable-advisor の可で始める（影響が大きい: マージまで進む。足りなければ今までどおり人に示す）
- D2: 受入テストの途中の直しと、評価役の重い指摘が 2 回出た後の続行は、人ではなく fable-advisor が認める（影響が大きい: テストを緩める直しを止めるのが fable-advisor だけになる）
- D3: 費用・日数・PR の本数の上限は置かない（影響が大きい: 長い自走の費用は人が見て止める）
- D4: 前の形の spec を読む互換は作らない（直しにくい: 更新の時に進行中の spec は、節を足して承認し直す）

## 要件
用語: 合意の節 = `## 要点`・`## 目的`・`## 課題`・`## 期待する動作`・`## QA 方法`・`## 先に決めること`・`## 自走の範囲`。advisor の可 = spec のディレクトリの advisor.md にある `承認: 可` の行。
- R1: 合意の節のどれかが無い、`## 先に決めること` に `- D<n>: <決めたこと>` の行も `- なし（<理由>）` の行も無い、`## 期待する動作` に `- B<n>:` の行が 1 つも無い、または `- B<n>:` に対応する `- B<n>:` の行が `## QA 方法` に無いとき、lint と approve は、欠けた節か番号を名指す ERROR を出して 1 で終わる。
- R2: 承認の後に合意の節だけが元のままで、ほかの節（要件・影響範囲・ADR の行など）が変わったとき、check と lock は承認し直しを求めない。合意の節が 1 字でも変わったとき、check・lock・merge・qa は承認し直しを求めて 1 で終わる。
- R3: 人が承認した spec の合意の節が変わったとき、`approve --by-advisor` は断って 1 で終わり、`--by human` だけが通る。合意の節が同じなら `--by-advisor` は今と同じ判定をする。
- R4: phase が building で lock の記録があるとき、lock の打ち直しは、advisor.md が前の lock と spec.md の最後の変更の両方より新しく、advisor の可があるときだけ通る。無ければ fable-advisor に見せるよう案内して 1 で終わる。人の承認は求めない。
- R5: 守るファイルが lock の後に変わっても、この spec の commit が変えたのではなく既定のブランチの取り込みだけで変わったもの（増えた・消えたを含む）なら、check は止めない。この spec の commit（取り込みの衝突の解決を含む）か commit していない変更が変えたものは、今と同じ ERROR で止める。
- R6: 同じ PR で high が 1 以上の評価の記録が 2 回以上になっても、review は blocked にせず、fable-advisor に相談するよう案内して 0 で終わる。このとき advisor の可が、最後の high の記録より新しい advisor.md に無ければ、check は ERROR で止める。
- R7: 範囲が「マージまで」か「マージ・デプロイ・QA まで」のとき、merge は phase を merged にし、check も merge も done を記録しない。「PR まで」は今と同じく check が done を記録する。
- R8: phase が merged の spec に lock を打つと、advisor の可が無くても次の PR の lock を記録し、phase を building に戻し、評価・green・待ちの記録を空にし、承認の記録（時刻・承認者・合意の節の sha）とマージの記録は残す。lock の ERROR のときは merged のまま何も変えない。
- R9: qa は、期待する動作の全部について、qa.md（今回のマージより新しいもの）の `- B<n>: 満たす` の行を求める。物差しに `- QA B<n>: \`<コマンド>\`` がある動作は、そのコマンドが通ることも求める（コマンドが通っただけでは満たしたことにしない）。全部満たせば done を記録し、1 つでも欠けたら、残りの番号を全部名指して「次の PR に進む」と案内し、1 で終わって merged のままにする。番号の無い `- QA:` のコマンドも今と同じに回す。
- R10: qa は範囲が「マージまで」の spec にも打てて、デプロイの待ちを見ない。「マージ・デプロイ・QA まで」のデプロイの待ちと失敗の扱いは変えない。
- R11: Stop hook と SessionStart は、merged の spec に「`autopilot.py qa` を打つか、次の PR の要件と受入テストを書いて `autopilot.py lock` を打つ」と案内する。
- R12: 壁打ちの手順（commands/spec.md）は、(a) 合意の節が埋まらないときだけ人に聞く、(b) 作り始める前に、後から直せない・直しにくいもの（データの形と保存先、公開する名前や API、外のサービスの選択、消す・移す操作など）と、影響が大きいもの（使い勝手・運用・費用・安全・ほかの利用者）を洗い出し、推奨を添えて聞いて、答えを `## 先に決めること` に書く、(c) 動かせば答えが出る問いは、人に聞かず試作や計測で確かめる、(d) ほかの設計は自分で決めて結果だけ示す、の 4 つを書く。
- R13: 手順（commands/autopilot.md）は、(a) 依頼に合意の節の中身（先に決めることの答えを含む）と許す範囲がそろっていれば fable-advisor の可で承認して人の返事を待たない、(b) 要る人の操作（ログイン・手での投稿など）を承認の前にまとめて示す、(c) マージの後は既定のブランチから新しいブランチを切り、残った期待する動作の要件と受入テストを書いて lock する、(d) 人に戻すのは、合意の節を変えないと進めない・範囲の外の操作が要る・fable-advisor が `承認: 不可` を返したときだけ（途中で見つかった、先に決めるべき設計は、合意の節の変更に当たる）、(e) AI が決めた設計とその理由を PR 本文に書く、の 5 つを書く。fable-advisor の見ることを、承認（先に決めることの洗い出しの漏れを含む）・lock の打ち直し・high 2 回の相談の 3 つに合わせ、autopilot-reviewer にマージの後の QA（実装の経緯を渡されずに、期待する動作の全部を、受入テストに無い入力でも実際に動かして確かめ、qa.md を書く）を足す。

## 物差し
- R1: `python3 -m pytest plugins/spec-autopilot/tests/test_goal_loop.py -q -k r1_`
- R2: `python3 -m pytest plugins/spec-autopilot/tests/test_goal_loop.py -q -k r2_`
- R3: `python3 -m pytest plugins/spec-autopilot/tests/test_goal_loop.py -q -k r3_`
- R4: `python3 -m pytest plugins/spec-autopilot/tests/test_goal_loop.py -q -k r4_`
- R5: `python3 -m pytest plugins/spec-autopilot/tests/test_goal_loop.py -q -k r5_`
- R6: `python3 -m pytest plugins/spec-autopilot/tests/test_goal_loop.py -q -k r6_`
- R7: `python3 -m pytest plugins/spec-autopilot/tests/test_goal_loop.py -q -k r7_`
- R8: `python3 -m pytest plugins/spec-autopilot/tests/test_goal_loop.py -q -k r8_`
- R9: `python3 -m pytest plugins/spec-autopilot/tests/test_goal_loop.py -q -k r9_`
- R10: `python3 -m pytest plugins/spec-autopilot/tests/test_goal_loop.py -q -k r10_`
- R11: `python3 -m pytest plugins/spec-autopilot/tests/test_goal_loop.py -q -k r11_`
- R12: なし（文書の文言。評価役が読んで確かめる）
- R13: なし（文書の文言。評価役が読んで確かめる）
- 守る: plugins/spec-autopilot/tests/test_goal_loop.py、.github/workflows/*
- 逃げ道の許可: plugins/spec-autopilot/tests/test_review_fixes.py（`# noqa` の増加を見つける検査そのもののテストで、入力の文字列として書く。lint の抑止には使わない）

## 非目標
- 親子の spec・進み具合の一覧・見回り役を戻すこと（spec は 1 本のまま、要件と物差しを PR ごとに書き換える。前の PR の分は git の履歴に残る）
- 費用・日数・PR の本数の上限（超えて困った記録がまだ無い）
- 前の形の spec を読む互換の層
- 利用者の CLAUDE.md の許可の規則の変更（repo の外。マージの後に人に文案を示す）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py（lint_errors、advisor_error、cmd_approve、cmd_lock、check_errors、cmd_check、cmd_review、cmd_merge、cmd_qa）
- 変える: plugins/spec-autopilot/scripts/ruler.py（guard_errors、lock、spec_sha。取り込みの判定は own_files を使い回す）
- 変える: plugins/spec-autopilot/hooks/stop.py（reason）、hooks/session_start.py（describe、ADVISE の「目的を変える決定」に、後から直しにくいか影響が大きい設計を足す）
- 変える: plugins/spec-autopilot/templates/spec.md、commands/autopilot.md、commands/spec.md、agents/fable-advisor.md、agents/autopilot-reviewer.md、README.md
- 変える: plugins/spec-autopilot/tests/context-budget.json（雛形の上限だけ 1500 → 2000。必須の節が 4 つ増える）
- 変える: plugins/spec-autopilot/tests/test_min_fixtures.py（spec_text に新しい節）と、旧い判定を固定しているテスト（test_min_lock.py の承認し直し、test_min_review.py の blocked、test_min_check.py と test_min_merge.py の done、test_min_qa.py の範囲の拒否、test_merged_phase.py、test_summary_section.py）
- 手本: plugins/spec-autopilot/tests/test_min_qa.py、plugins/spec-autopilot/tests/test_check_regressions.py（取り込みの形）
- 新規: plugins/spec-autopilot/tests/test_goal_loop.py
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/ -q -n auto --ignore=plugins/spec-autopilot/tests/test_runs_report_mutants.py

## 制約
- 予算: 120 分
- 想定する脅威: 事故と手抜き（受入テストを黙って緩める、QA を確かめずに done にする）。advisor.md・qa.md・state.json を agent が意図して偽る攻撃は考えない

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時の git repo と偽の gh
- QA の書き込み先: なし
