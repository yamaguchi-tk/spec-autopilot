# PR のスレッドで対応済みと返した直しが後の commit で全部消えていたら、check を通さない（0.2.0 に入れ直す）

- ADR: docs/adr/2026-12-12-stale-reply-check-v2.md

## 目的
自走の中で、レビューの指摘に「<sha> で対応した」と PR のスレッドに返した後、後のタスクの commit がその直しを消し、返信が嘘のままマージに向かった。この検査は 0.1.x で PR #463（docs/specs/2026-12-12-stale-reply-check）として入れたが、0.2.0 への作り直し（PR #464）で旧版の script と一緒に消えた。人の発言は「根本的な解決をしたい 対処療法では困る」「完了条件にも入れる」「入れ直す」。0.2.0 では merge が今の HEAD の check の green を求めるので、check に入れれば、マージも完了も止まる。

## 要件
- R1: PR の inline のレビューのスレッドのうち、人の書き手（`user.type` が `Bot` でない）の最後のコメントが名指しした commit がスレッドのファイルに足した行が、今の HEAD で全部減っている（HEAD にファイルが無いときを含む）スレッドが 1 本でもあるとき、`autopilot.py check <dir>` は rc 1 で ERROR を出し、スレッドごとにファイルの path・最後のコメントの URL・名指しした commit の短い sha を並べ、元の指摘を読み直して、直し直すか、今どこで成り立つか（ファイルと行、または新しい sha）をそのスレッドに返すよう言う。green を記録しないので、`autopilot.py merge` も今の「check が通った記録が無い」で断る。
- R2: スレッドに人の書き手のコメントが無いとき、人の最後のコメントが手元の git にある commit を名指ししないとき、名指しした commit がスレッドのファイルを変えていないか、そのファイルに足した行が 0 件のとき、足した行のうち 1 行でも HEAD に残るとき、check は R1 の理由では断らない（人が新しい返信を足すと、その返信が最後のコメントになり、判定し直す）。PR が無いか、inline のコメントが 0 件のときも、check は今と同じに判定する。
- R3: PR の inline のコメントを gh で読めない（終了コードが 0 でない・1 行 1 JSON の object として読めない）か、判定に要る commit を git で読めないとき、check は通さずに rc 1 で ERROR を出し、読み直すコマンドを示す。
- R4: 既存の check・CI の待ち・merge の受入テストは、変えずに通る。

## 物差し
- R1: `python3 -m pytest plugins/spec-autopilot/tests/test_stale_replies.py -q -k r1`
- R2: `python3 -m pytest plugins/spec-autopilot/tests/test_stale_replies.py -q -k r2`
- R3: `python3 -m pytest plugins/spec-autopilot/tests/test_stale_replies.py -q -k r3`
- R4: `python3 -m pytest plugins/spec-autopilot/tests/test_min_check.py plugins/spec-autopilot/tests/test_min_ci_wait.py plugins/spec-autopilot/tests/test_min_merge.py -q`（前から通る）
- 守る: plugins/spec-autopilot/tests/test_stale_replies.py、plugins/spec-autopilot/tests/test_min_*.py、.github/workflows/*.yml
- 逃げ道の許可: plugins/spec-autopilot/tests/test_stale_replies.py（fixture の import の F401）

## 非目標
- 返信の文の意味を読むこと、消えた行が別の場所へ移ったかを追うこと
- 直しの一部だけが消えた返信を止めること（誤検知が増えるため。ADR）
- 実装役に PR のスレッドを渡す手順を足すこと
- 範囲が「PR まで」の spec の止め方を変えること（check は今どおり回るので、同じ判定が効く）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:157（ci_errors）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:179（check_errors）
- 変える: plugins/spec-autopilot/scripts/core.py:32（git）
  - メモ: 判定の関数（git だけを読む）を core.py に足す。scripts/ は autopilot.py・core.py・ruler.py の 3 本のままにする（test_min_layout）
- 新規: plugins/spec-autopilot/tests/test_stale_replies.py
- 手本: 0.1.x の判定 `git show e446f6b4:plugins/spec-autopilot/scripts/stale_replies.py` とそのテスト `git show e446f6b4:plugins/spec-autopilot/tests/test_stale_replies.py`
- 同じ入力: tests/test_min_fixtures.py の偽の gh は `pr view`・`api` に空の出力と 0 を返す（PR の番号が読めない＝PR が無いと同じ扱いで、既存のテストは今と同じに通る）
- 回帰テスト: `python3 -m pytest plugins/spec-autopilot/tests/ -q -n auto`

## 作り方
- PR の番号は `gh pr view --json number --jq .number` で読み、空なら PR が無いとして判定しない。コメントは `gh api repos/{owner}/{repo}/pulls/<n>/comments --paginate --jq '.[]'`（1 行 1 JSON）
- 判定は 0.1.x の stale_replies.py と同じ（名指しは本文の 7〜40 桁の 16 進の語で、手元にありスレッドのファイルを変えた最初の commit。足した行は第 1 親との `-U0` の差分の `+` の行で、前後の空白を除いて空でないもの。HEAD での数が名指しの commit での数より全部減っていれば止める。改行・NUL を含む path は捨てる。root commit は空の tree と比べる）
- 判定する HEAD は check の今の HEAD（ci_errors が PR の head と同じことを確かめている）

## 制約
- 予算: 60 分
- 公開 repo なので、社内の repo 名・社内で測った件数を書かない

## 自走の範囲
- 範囲: マージまで
- QA の環境: なし
- QA の書き込み先: なし
