# 手本の挙動を写す案内（PR #479）を戻す

## 要点
- できあがるもの: PR #479 が spec の雛形と実装役に足した 2 か所の案内を、足す前の文に戻す
- できないこと: 手本の挙動を写す取りこぼしは直らない（案内を足しても直らなかった）
- 例: 雛形の「## 非目標」の直下の案内のコメントが無くなり、実装役の手順 2 は PR #479 の前の文になる

## 目的
PR #479 は、依頼が「〜と同じく」と手本を名指ししたとき、手本の既にある挙動を非目標に回さず要件と受入テストに写すよう、雛形と実装役に案内を足した。0.2.6 でベンチのお題 360 を 3 本回したところ、3 本とも雛形の案内を読んだうえで、手本の「`なし` とパスを両方書いたら ERROR」を非目標に回し、元の PR のテストで落ちた（前の 5 本中 3 本より良くならなかった）。止めても結果が変わらない仕組みは外す原則に従い、案内を戻す。人の発言:「戻して」。

## 要件
- R1: `templates/spec.md` の「## 非目標」の直下に、PR #479 が足した案内のコメントの行が無い（PR #479 の前の雛形と同じ中身になる）。
- R2: `agents/autopilot-implementer.md` の手順 2 は、PR #479 が末尾に足した 1 文が無い（PR #479 の前の文と同じになる）。

## 物差し
- R1: なし（文書の文言。語の有無を assert するテストは書かない規則）
- R2: なし（同じ理由）
- 守る: .github/workflows/*
- 逃げ道の許可: なし

## 非目標
- docs/specs/2026-12-14-copy-model-behavior を消すこと（経緯として残す）
- 手本の挙動を写す取りこぼしを、ほかの仕組みで直すこと

## 影響範囲
- 変える: plugins/spec-autopilot/templates/spec.md:28
- 変える: plugins/spec-autopilot/agents/autopilot-implementer.md:12
- 呼び出し元: plugins/spec-autopilot/commands/autopilot.md:16
- 手本: 034781d2（PR #479 のマージ。戻す差分）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_context_budget.py plugins/spec-autopilot/tests/test_min_lint.py plugins/spec-autopilot/tests/test_summary_section.py -q -n auto

## 制約
- 予算: 20 分

## 自走の範囲
- 範囲: マージまで
- QA の環境: なし
- QA の書き込み先: なし
