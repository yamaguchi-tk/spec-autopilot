# autopilot.py runs の受入テストで、block の数・中央値・並べ方の誤りを捕まえる

- ADR: docs/adr/2026-12-12-run-report.md

## 目的
PR #472 の評価役は、`autopilot.py runs` の受入テスト（plugins/spec-autopilot/tests/test_runs_report.py）が次の 3 つの誤りを入れても通ると示した。spec ごとの block の行の数を常に 0 と出す、中央値を平均にする、spec を名前の順に並べる（R4 の物差しの中では捕まらない）。lock で直せず PR 本文の限界に残した。人の発言は「直す」。できあがると、この 3 つの誤りを入れた実装では、受入テストの該当する物差しが落ちる。

## 要件
- R1: `autopilot.py runs` の spec の行の `block <数>` を常に `block 0` にした写しの plugin で回すと、`test_runs_report.py -k r4` はテストの失敗で落ちる（collect の失敗などの error ではない）。
- R2: 分数の中央値を `statistics.mean` にした写しの plugin で回すと、`test_runs_report.py -k r5` はテストの失敗で落ちる（collect の失敗などの error ではない）。
- R3: spec の並べ方を名前の順（承認の時刻を見ない）にした写しの plugin で回すと、`test_runs_report.py -k r4` はテストの失敗で落ちる（collect の失敗などの error ではない）。
- R4: 変異を入れない plugin では、`test_runs_report.py` は全部通る。

## 物差し
- R1: `python3 -m pytest plugins/spec-autopilot/tests/test_runs_report_mutants.py -q -k r1`
- R2: `python3 -m pytest plugins/spec-autopilot/tests/test_runs_report_mutants.py -q -k r2`
- R3: `python3 -m pytest plugins/spec-autopilot/tests/test_runs_report_mutants.py -q -k r3`
- R4: `python3 -m pytest plugins/spec-autopilot/tests/test_runs_report.py -q`（前から通る）
- 守る: plugins/spec-autopilot/tests/test_runs_report_mutants.py、plugins/spec-autopilot/tests/test_min_*.py、.github/workflows/*.yml
- 逃げ道の許可: なし

## 非目標
- `autopilot.py runs` の振る舞いを変えること
- ほかの受入テストに変異のテストを足すこと

## 影響範囲
- 変える: plugins/spec-autopilot/tests/test_runs_report.py:206（R4 の並べ方）、:217（block の理由）、:306（中央値）
- 新規: plugins/spec-autopilot/tests/test_runs_report_mutants.py（plugin を tmp に写し、scripts/autopilot.py の 1 か所を置き換えて、写しの tests/test_runs_report.py を `-k` で回し、rc が 1 で、出力に `failed` があり `error` が無いことを確かめる。置き換える文字列が見つからなければ落とす。fixture の import に `# noqa` を使わない）
- 変異の場所: plugins/spec-autopilot/scripts/autopilot.py:507（sort の key）、:515（`block {len(reasons)}`）、:525（statistics.median）
- 回帰テスト: `python3 -m pytest plugins/spec-autopilot/tests/test_runs_report.py plugins/spec-autopilot/tests/test_runs_report_mutants.py -q`

## 制約
- 予算: 30 分
- 公開 repo なので、社内の repo 名・社内で測った件数を書かない

## 自走の範囲
- 範囲: マージまで
- QA の環境: なし
- QA の書き込み先: なし
