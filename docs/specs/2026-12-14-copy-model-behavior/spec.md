# 依頼が名指しした手本の挙動を、非目標に回さず要件と受入テストに写す

## 要点
- できあがるもの: 依頼が「〜と同じく」と手本を名指ししたとき、spec の雛形と実装役が、手本の既にある挙動（端の ERROR を含む）を要件と受入テストに写すよう案内する
- できないこと: 文の案内だけで、lint・check は写したかを確かめない。効果はマージの後にベンチで測る
- 例: 「`- 別の実装: なし` を受ける（`- 呼び出し元: なし` と同じく）」の依頼で、呼び出し元にある「`なし` とパスを両方書いたら ERROR」も要件に入る

## 目的
autopilot-bench のお題 360（Issue #342「`- 別の実装: なし` を受ける（`- 呼び出し元: なし` と同じく）」）で、0.2.2 と 0.2.4 の 5 本のうち 3 本が、手本の `- 呼び出し元:` が持つ「`なし` とパスを両方書いたら ERROR」を写さず、元の PR のテスト（test_lint_rejects_none_together_with_other_implementation_paths）で落ちた（観測した失敗）。0.2.4 で手順どおり spec を作った 2 本は、どちらもこの挙動に気づいたうえで、「今回の観測に無い」として「## 非目標」に回していた。直し方が細かく書かれたお題 407 は 4/4 通り、Issue に書いてある挙動は 21/21 満たしている。人の発言:「spec を作って」。できあがると、手本を名指しした依頼では、手本の既にある挙動が依頼の内として要件に入る。

## 要件
- R1: `templates/spec.md` の「## 非目標」の案内は、依頼が手本を名指しして「〜と同じく」「〜と同じ形に」と言うとき、手本の既にある挙動（端の規則・ERROR を含む）は依頼の内に入るので、非目標に回さず要件に 1 つずつ写すと書く。
- R2: `agents/autopilot-implementer.md` の受入テストのタスク（手順 2）は、要件が手本と同じ挙動を求めるとき、手本の既存のテストのケースごとに、対象で同じ入力のケースを書くと書く。

## 物差し
- R1: なし（文書の文言。語の有無を assert するテストは書かない規則。字数の上限は既存の test_context_budget.py が CI で守る）
- R2: なし（同じ理由）
- 守る: .github/workflows/*
- 逃げ道の許可: なし

## 非目標
- lint・check が、手本の挙動を写したかを確かめること（文の意味を決定論で読めない）
- `commands/autopilot.md`・`commands/spec.md`・評価役の文を変えること（落ちた run は雛形の非目標の欄で写さないと決めていた）
- ベンチを CI に入れること

## 影響範囲
- 変える: plugins/spec-autopilot/templates/spec.md:27-28（## 非目標）
- 変える: plugins/spec-autopilot/agents/autopilot-implementer.md:12（手順 2）
- 呼び出し元: plugins/spec-autopilot/commands/autopilot.md:16（雛形から spec を作る）
- 手本: plugins/spec-autopilot/templates/spec.md:14（## 要件の案内のコメントの書き方）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_context_budget.py plugins/spec-autopilot/tests/test_min_lint.py plugins/spec-autopilot/tests/test_summary_section.py -q -n auto

## 制約
- 予算: 30 分
- 効果の確かめ: マージと版数の更新の後に、ベンチのお題 360 を 3 本回し、隠したテスト test_lint_rejects_none_together_with_other_implementation_paths が通る本数を前（5 本中 2 本）と比べる（CI の外、人が頼んだときに回す）

## 自走の範囲
- 範囲: マージまで
- QA の環境: なし
- QA の書き込み先: なし
