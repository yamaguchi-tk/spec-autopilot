# spec に「要点」の節を足し、lint で必須にして、承認の先頭に出す

- ADR: docs/adr/2026-12-14-spec-summary-section.md

## 要点
- できあがるもの: spec の先頭に「できあがるもの・できないこと・例」の 3 行が必ず入り、承認を頼むときはその 3 行と自走の範囲を最初に見せる。
- できないこと: 3 行の中身が分かりやすいかは判定しない（空でないかだけ）。承認済みの spec には求めない。
- 例: 「できないこと:」が空の spec は lint が止める。通ったら lint がその 3 行と自走の範囲を表示し、承認を頼む文の先頭にそれを貼る。

## 目的
利用先の repo の spec（2026-12-13）で、人が「結局何ができあがるのか、制約や限界は何かがよくわからない」と言った（観測した失敗）。目的が経緯の説明で終わり、承認を頼む文は手順どおり要件 R1〜R10 から始まっていた。雛形と lint に、できあがるものと限界を書く場所が無い。人の決定: 3 行とも必須（「3」）、lint が抜き出して表示する（「2」）。

## 要件
- R1: spec.md に `## 要点` の節が無いとき、`autopilot.py lint` と `approve` は `## 要点` を名指す ERROR を出して 1 で終わる。
- R2: `## 要点` の節に `- できあがるもの:`・`- できないこと:`・`- 例:` の行が無いか、コロンの後が空白だけのとき、lint と approve は欠けた行の名前を名指す ERROR を出して 1 で終わる。
- R3: lint が通ったとき、OK の行の後に、`## 要点` の 3 行と `## 自走の範囲` の本文（HTML コメントを除く）をそのまま出す。
- R4: `templates/spec.md` は、ADR の行の後・`## 目的` の前に `## 要点` の節と R2 の 3 行を持ち、雛形の 3 行の名前は lint が求める名前と同じである。
- R5: 承認済み（phase が building）で `## 要点` の無い spec にも、`check` は今と同じ判定をする（要点の欠けで止めない）。
- R6: `commands/autopilot.md` の 1 と 2 と README の必須の節の一覧に `要点` を足し、2 は「lint の表示（要点と自走の範囲）を先頭に示す」に変える。

## 物差し
- R1: `python3 -m pytest plugins/spec-autopilot/tests/test_summary_section.py -q -k r1`
- R2: `python3 -m pytest plugins/spec-autopilot/tests/test_summary_section.py -q -k r2`
- R3: `python3 -m pytest plugins/spec-autopilot/tests/test_summary_section.py -q -k r3`
- R4: `python3 -m pytest plugins/spec-autopilot/tests/test_summary_section.py -q -k r4`
- R5: `python3 -m pytest plugins/spec-autopilot/tests/test_summary_section.py -q -k r5`（前から通る）
- R6: なし（文書の文言。評価役が読んで確かめる）
- 守る: plugins/spec-autopilot/tests/test_summary_section.py、.github/workflows/*
- 逃げ道の許可: なし

## 非目標
- 3 行の字数の上限と、文の質の判定
- fable-advisor の承認の観点を変えること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:33（SECTIONS）、:53-66（lint_errors）、:73-78（cmd_lint）
- 変える: plugins/spec-autopilot/templates/spec.md:1-6（上限 1500 字。今 1103 字）
- 変える: plugins/spec-autopilot/commands/autopilot.md:16、:20
- 変える: plugins/spec-autopilot/README.md:14
- 変える: plugins/spec-autopilot/tests/test_min_fixtures.py:34-40（spec_text に要点を足す。足さないと approve を使う既存のテストが落ちる）
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:104-110（cmd_approve）、:125-133（load_building は lint をしない）
- 手本: plugins/spec-autopilot/tests/test_min_lint.py
- 新規: plugins/spec-autopilot/tests/test_summary_section.py
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_min_lint.py plugins/spec-autopilot/tests/test_min_approve.py plugins/spec-autopilot/tests/test_min_check.py plugins/spec-autopilot/tests/test_context_budget.py plugins/spec-autopilot/tests/test_summary_section.py -q -n auto

## 制約
- 予算: 60 分
- 想定する脅威: 事故（節の書き忘れ）。中身を空でないだけの 1 語にする手抜きは止めない（承認で人が読む）

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時の git repo
- QA の書き込み先: なし
