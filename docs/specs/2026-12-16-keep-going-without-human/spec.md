# 確認役の「不可」で人に戻さず、AI が直して自走を続ける

- ADR: docs/adr/2026-12-16-keep-going-without-human.md

## 要点
- できあがるもの: 確認役（Fable）が「不可」と答えても、AI が直して見せ直し、自走を続ける。重い指摘が 2 回出た後は、確認役の可が無くても、指摘が 0 件になれば進める。Fable を使えない人は、同じ確認を Opus が行う。
- できないこと: 目的や許す範囲を変える決定、許した範囲の外の操作、1 操作ごとの確認が要る操作、ログイン切れでは、今までどおり人に戻る。直しの回数・時間・費用の上限は無い。
- 例: 受入テストの直しが「要件を緩めている」と断られたら、人に聞かず、指摘に沿って直してもう一度見せ、可が出たら実装を続ける。

## 目的
人の発言（2026-12-16）: 「結局人に戻るなら自走できないよね」「Fableの承認を必要とするフロー自体はいいのか？」「autopilotを使う他の人たちはどうなる？」。
AI が決めてよいことで人を待たせず、人が決めることだけを人に聞く。Fable を使えない人も、最後まで自走できるようにする。

## 課題
- 確認役が「不可」と答えると、直せば済む指摘でも人に戻る（commands/autopilot.md の 6）
- 受入テストの固定し直しは、確認役の可だけで通り、ほかに進む道が無い。Fable を使えない人の手順も無い（実際に止まるかは未測）
- 重い指摘が 2 回出ると確認役の可が必須になる。最後の commit に重い指摘 0 件の評価を求める検査と重なっている。0.2.9 を作る作業でも 2 回出て相談し、答えは「人に聞く」で、人の返事を待った（1 例。ほかの件数は未測）
- 利用者の CLAUDE.md がマージを 1 回ずつ確認させていると、承認した spec でもマージの前で止まりうる。そのことが README にも setup にも書かれていない

## 期待する動作
- B1: 同じ PR で重い指摘が 2 回以上出ても、直した最後の commit の評価が重い指摘 0 件なら、確認役の可が無くても check が通る
- B2: 受入テストの固定し直しに確認役が「不可」と答えたら、AI が指摘に沿って直して見せ直す。人には戻らない。可が無いままの固定し直しは、今までどおり通らない
- B3: 最初の承認で確認役が「不可」と答えたとき、AI が決めてよい部分への指摘なら直して見せ直し、目的・許す範囲など人しか決められないことが足りないときだけ人に聞く
- B4: Fable を使えない環境では、同じ確認役を Opus で起動し、その可で承認と固定し直しが通る
- B5: README と setup を読めば、自走が CLAUDE.md の規則で止まりうること、足せる例外の文例、Fable を使えないときの動きがわかる。setup は CLAUDE.md を書き換えない

## QA 方法
- B1: 一時の git repo と偽の gh で、重い指摘を 2 回と 3 回記録した後に 0 件を記録し、advisor.md 無しで check が通ることと、0 件の記録が無い・最後の commit より古いときは止まることを見る
- B2: 同じ一時の repo で、advisor.md が無い・「不可」・古いときに lock の打ち直しが止まり、出る案内が直して見せ直すことを示すのを見る。手順だけを読み、「不可」の後の次の行動が人に聞くことになっていないかを確かめる
- B3: 手順と確認役の定義だけを読み、「QA 方法が確かめられない形」「マージの許可が依頼文に無い」の 2 つの不可で、次の行動が前は直して見せ直す、後は人に聞く、に分かれるかを確かめる
- B4: 確認役を Opus で 1 回起動して advisor.md を書かせ、その可で approve と lock の打ち直しが通ることを一時の repo で見る
- B5: README と setup だけを読み、B5 の 3 点に答えられるかを確かめる。setup のコマンドを一時の repo で回し、CLAUDE.md が変わらないことを見る

## 先に決めること
- D1: 重い指摘が 2 回出た後の、確認役の可を必須にしない（影響が大きい: 評価役が欠陥を見落としたとき、別の目で気づく機会が 1 つ減る）
- D2: 受入テストの固定し直しの確認は必須のまま残す。人の承認を代わりにする道は足さない（影響が大きい: テストを緩める直しを止める主な歯止め）
- D3: Fable を使えないときは、同じ確認役を Opus で起動する（影響が大きい: 確認の質が変わりうる。新しい agent は足さない）
- D4: 直しの回数・時間・費用の上限は置かない（影響が大きい: 長い自走は人が見て止める。同じ原因の指摘が続いたら設計を変えると手順に書くが、コードでは強制しない）
- D5: 利用者の CLAUDE.md は書き換えず、文例を示して本人が足す（影響が大きい: マージの許可を広げるのは本人だけ）

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時の git repo と偽の gh
- QA の書き込み先: なし
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:

## 要件
用語: advisor の可 = spec のディレクトリの advisor.md にある `承認: 可` の行。
- R1: 同じ PR で high が 1 以上の評価の記録が 2 回以上あり、最後の commit に high 0 の記録があるとき、check は advisor の可を求めない。最後の commit に high 0 の記録が無いときは、今と同じ ERROR で止める。
- R2: high が 1 以上の記録が 2 回以上になったとき、review は 0 で終わり、同じ原因が続くなら直し方ではなく設計を変えることと、fable-advisor に相談できることを案内する。可が無いと check が通らないとは書かない。
- R3: phase が building で lock の記録がある spec の lock の打ち直しは、今と同じく、前の lock と spec.md の最後の変更より新しい advisor の可が無ければ断る。断る文は、`承認: 不可` なら所見に沿って受入テストを直して見せ直すよう案内し、人に聞くよう案内しない。
- R4: commands/autopilot.md は、(a) 不可の理由が AI の決めてよい部分なら直して見せ直す、(b) 人に戻るのは、合意の節を変えないと進めない・範囲の外の操作が要る・人しか決められないことが依頼に足りないときだけ、(c) Fable を使えず fable-advisor を起動できないときだけ `model: opus` を渡して起動し直す、(d) 同じ原因の high が続いたら設計を変える、の 4 つを書く。
- R5: agents/fable-advisor.md は、(a) 前の advisor.md があれば読み、前の所見が 1 つずつ解消したかを確かめてから上書きする、(b) 不可のとき、`承認: 不可（直して見せ直す）` か `承認: 不可（人に聞く）` のどちらかを最後の行に書く、の 2 つを書く。どちらの行も advisor の可として読まれない。
- R6: README.md は、Fable を使えないときの動きと、CLAUDE.md の規則でマージの前に止まりうることを前提と制限に書く。commands/setup.md は、後者の例外の文例を示し、足すかは本人が決めて、AI は CLAUDE.md を書き換えないと書く。

## 物差し
- R1: `python3 -m pytest plugins/spec-autopilot/tests/test_keep_going.py -q -k r1_`
- R2: `python3 -m pytest plugins/spec-autopilot/tests/test_keep_going.py -q -k r2_`
- R3: `python3 -m pytest plugins/spec-autopilot/tests/test_keep_going.py -q -k r3_`
- R4: なし（文書の文言。評価役が読んで確かめる）
- R5: `python3 -m pytest plugins/spec-autopilot/tests/test_keep_going.py -q -k r5_`（前から通る）
- R6: なし（文書の文言。評価役が読んで確かめる）
- 守る: plugins/spec-autopilot/tests/test_keep_going.py、.github/workflows/*
- 逃げ道の許可: なし

## 非目標
- 人の承認で lock の打ち直しを通す道
- 確認役のための新しい agent
- 直しの回数・時間・費用の上限
- 利用者の CLAUDE.md や権限の設定を plugin が変えること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:278（check の high 2 回の条件）、:331（review の案内）、:8（冒頭の説明）
- 変える: plugins/spec-autopilot/scripts/ruler.py:137（lock の打ち直しを断る文）
- 変える: plugins/spec-autopilot/commands/autopilot.md、commands/setup.md、agents/fable-advisor.md、README.md
- 変える: plugins/spec-autopilot/tests/test_goal_loop.py の r6_（前の条件を固定しているテスト）
- 変える: plugins/spec-autopilot/scripts/core.py（可は advisor.md の最後の `承認:` の行で読む。評価は今の HEAD の最後の記録で読む）、hooks/session_start.py（同じ読み方を使う）
- 新規: plugins/spec-autopilot/tests/test_last_verdict.py（PR の評価役が見つけた欠陥の再現）
- 新規: plugins/spec-autopilot/tests/test_keep_going.py
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/ -q -n auto --ignore=plugins/spec-autopilot/tests/test_runs_report_mutants.py

## 制約
- 予算: 90 分
- 想定する脅威: 事故と手抜き（受入テストを黙って緩める、可が出るまで同じものを見せ続ける）。advisor.md・state.json を agent が意図して偽る攻撃は考えない
