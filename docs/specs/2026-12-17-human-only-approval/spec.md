# 予約で届いた文を、人の承認・返事と取り違えない

- ADR: docs/adr/2026-12-17-human-only-approval.md

## 要点
- できあがるもの: `approve --by human` と `resume` が、会話の記録で人の発言と確かめられた返事の後だけ通る
- できないこと: headless（`claude -p`）の入力とスラッシュコマンドだけの返事は、人の発言と確かめられないので受けない。`autopilot.py runs` の「人の発言」の数からは、予約の文を除かない
- 例: 返事を待つ間に CronCreate の予約の文が届いても、`resume` は「人の発言が無い」と断り、人が「続けて」と送ると通る

## 目的
「止まらずに進む力が欲しい」「issueを分けても良いが、最終的に目的が達成できるようにして」（人の発言）。AI が自分で待って再開しても、人の返事が無いまま承認や再開が通らないようにする。画面から書いた人の返事は、今までどおり断らずに通す。

人の依頼と許可の出どころ（草案を書いた AI が写したもの）:
- 2026-12-17、予約の文が承認の検査を通る問題を Issue #498 に分けたと伝えた後の返事が、上の 2 つ目の発言。spec の中身を人が 1 項目ずつ決めたわけではない
- マージの許可は、この依頼文には無い。2026-11-28 に人が、この repo で AI が作った PR について「マージも自動でして良い」と言った

## 課題
予約（CronCreate）で会話に届いた文には、hook への入力に印が無い。2026-12-17 に本物の会話で試すと、予約の文が届いた時刻が人の発言の時刻として記録された（Issue #498）。この記録だけを見る `approve --by human` と `resume` は、人が返事をしていなくても通る。

## 期待する動作
- B1: 返事を待つ間に予約の文だけが届いたとき、`approve --by human` と `resume` は断り、state.json を変えない
- B2: 人が画面から書いた返事（AI の作業中に送ったものを含む）の後は、今までどおり `approve --by human` と `resume` が通る。返事の後に予約の文が届いても通る。スラッシュコマンドだけの返事は、今までと違って断る

## QA 方法
- B1: 一時の repo と一時の SPEC_AUTOPILOT_HOME で本物の hook と命令を動かす。会話の記録には、本物の会話に届いた予約の文の行（下の「実例」）を使い、断られることと state.json が変わらないことを見る
- B2: 同じ形で、人の発言の行・作業中に送った行のそれぞれで通ることと、その後に予約の文の行を足しても通ることを見る。手元の過去の人の承認の時刻に新しい見分け方を当て、直前の人の発言を見つけられることも見る（29 件のうち、前と同じ発言が 23 件、自動の文から人の発言に変わるのが 5 件、記録が無いのが 1 件になるはず。件数だけを書き、会話の中身は写さない）

## 先に決めること
- D1: 見分け方は、会話の記録の行に人の発言の印があるものだけを受ける（除く形を足していく方式にしない）。headless の入力は、起動したのが人か agent かを記録から見分けられないので受けない。headless で進めるときは `--by-advisor` で承認し、block した spec も `resume` でなく `--by-advisor` の承認し直しで続ける。記録を読めないか印が無ければ断る。Claude Code が印の付け方を変えると人の承認も断られるので、断る文に、読んだ記録の場所を出す
- D2: スラッシュコマンドだけの返事は受けない（記録に人の印が付かない）。断る文に「普通の文で返事をもらう」と書く
- D3: 人の承認・再開には、画面からの発言に印が付く Claude Code 2.1.204 以降が要る。古い版のための別の道は作らない。README に書く

## 自走の範囲
- 範囲: マージまで
- QA の環境: 一時の repo と一時の SPEC_AUTOPILOT_HOME
- QA の書き込み先: 一時ディレクトリだけ
- 人の作業: なし（予約の文が届いた行は、本物の会話で記録済み。QA は一時の repo で hook と命令を動かすだけで、hook の判定と `lint` は手元でログインなしに動いた）
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:

## 要件
- R1: 会話の記録に、spec.md の最後の変更（approve）か block（resume）の時刻より後の人の発言の行が無いとき（同じ時刻も「無い」とする）、hook が書いた時刻が新しくても、`approve --by human` と `resume` は ERROR で終わり、state.json を変えない。
- R2: 会話の記録に、その時刻より後の次の行があるとき、hook が書いた時刻によらず（hook の記録は会話の記録の場所を知るためだけに使う。行の `timestamp` は UTC の文字列として読む）、`approve --by human` と `resume` は通る: `origin.kind` が human の発言、作業中に送られた発言（`queued_command` の `origin.kind` が human。時刻は送った時刻）。どちらも、コマンドやアプリが付けた `<タグ>…</タグ>` を除いても文が残るものに限る。スラッシュコマンドに添えた文（`<command-args>` の中身）は、人の書いた文に数える。
- R3: `origin` が無い行（予約の文、アプリが自動で作る文、headless の入力、会話の要約）、`origin.kind` が human 以外の行、`isMeta` の行、会話の要約（`isCompactSummary`）、道具の結果、子の agent の行は、人の発言に数えない。`origin.kind` が human でも、文を添えないスラッシュコマンド（skill・plugin のものには human の印が付く）と、人が `!` で打ったコマンドの行は数えない。
- R4: 会話の記録の場所が無い・読めないとき、`approve --by human` と `resume` は、読もうとした場所を示す ERROR で終わる。壊れた行は飛ばして、残りの行で判定する。会話が作業フォルダを移って記録のファイルが移されたときは、移った先の同じ会話の記録（記録のフォルダの隣のフォルダにある、ファイル名が同じもの）も読み、どれかに人の発言の行があれば通す。ほかの会話の記録は読まない。
- R5: `/autopilot` の手順書と README の説明が、新しい見分け方と食い違わない。

## 物差し
- R1: `python3 -m pytest plugins/spec-autopilot/tests/test_human_only.py -q -k r1`
- R2: `python3 -m pytest plugins/spec-autopilot/tests/test_human_only.py -q -k r2`
- R3: `python3 -m pytest plugins/spec-autopilot/tests/test_human_only.py -q -k r3`
- R4: `python3 -m pytest plugins/spec-autopilot/tests/test_human_only.py -q -k r4`
- R5: なし（文書の語だけを見るテストは書かない決まり。評価役が読む）
- 守る: plugins/spec-autopilot/tests/test_human_only.py、.github/workflows/test.yml
- 逃げ道の許可: なし

## 非目標
- `runs` の「人の発言」の数から予約の文を除くこと
- 選択肢の質問（AskUserQuestion）への回答だけで、承認・再開を通すこと
- headless の入力を人の発言と認める設定を作ること
- 版数を上げること（マージの後に別の PR で行う）

## 影響範囲
- 変える: `plugins/spec-autopilot/scripts/autopilot.py` の `human_error`（呼び出し元は `cmd_approve` と `cmd_resume`）、`plugins/spec-autopilot/commands/autopilot.md` の予約の説明、`plugins/spec-autopilot/README.md` の `approve --by human` の説明、hook の docstring
- 同じ記録を読む・書く: `plugins/spec-autopilot/hooks/user_prompt.py`（`transcript_path` をもう書いている。判定は変えない）、`plugins/spec-autopilot/hooks/stop.py`（場所だけを使う）
- 記録を作る既存のテスト: `tests/test_min_fixtures.py`、`tests/test_resume.py`、`tests/test_hooks_entry.py`（人の発言の見本に、会話の記録の行を足す。確かめる内容は弱めない）
- 実例（値は伏せた、本物の行の形）: 予約は `{"type":"user","isMeta":true,"promptSource":"system","turnOrigin":"scheduled","wakeupSource":"schedule_wakeup","message":{"role":"user","content":"..."},"timestamp":"..."}`。人は `{"type":"user","origin":{"kind":"human"},"promptSource":"sdk","message":{...},"timestamp":"..."}`。作業中に送ったものは `{"type":"attachment","attachment":{"type":"queued_command","origin":{"kind":"human"},"prompt":[...],"timestamp":"..."},"timestamp":"..."}`。headless の入力とアプリが自動で作る文は、どちらも `origin` が無く `promptSource` が `sdk`（`turnOrigin` は `sdk`・`host_synthetic`・`auto_continuation`）
- 回帰テスト: `python3 -m pytest plugins/spec-autopilot/tests/test_resume.py plugins/spec-autopilot/tests/test_resume_forms.py plugins/spec-autopilot/tests/test_min_approve.py plugins/spec-autopilot/tests/test_hooks_entry.py plugins/spec-autopilot/tests/test_runs_human.py plugins/spec-autopilot/tests/test_context_budget.py -q`

## 制約
- 想定する脅威は事故と手抜きだけ。会話の記録を意図して書き換える攻撃は考えない
- 標準ライブラリだけ、Python 3.9 以上
- 予算: 120 分
