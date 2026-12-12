# runs.jsonl から最初の 5 本の分数・block・予算超えを数えるコマンドを足す

- ADR: docs/adr/2026-12-12-run-report.md

## 目的
CLAUDE.md の進め方の判定（`/autopilot` の最初の 5 本の承認からの分数・block の回数と理由・予算超えが 5 本中 3 本以上か）と、最小版の spec の目的の確かめ（承認から done の分の中央値・block の本数）は、runs.jsonl を人や agent が読んで数える。数え方を文章で決めた PR #468 では、独立レビューが巡ごとに端の場合の指摘を出し続け、3 件を限界として残した（done の後の block で待ち時間まで足す、予算の行の指し先が決まらない、最小版の spec の測り方と違う）。根は、runs.jsonl の行に承認の時刻が無く、同じ spec の承認し直しを行から分けられないことにある。人の発言は「進める」（数える処理をスクリプトにする直しを進めるか、への返事）。承認の前の問いへの人の選択は、自走の範囲「マージまで」、最初の 5 本は「数え直す」、中央値は「合計で読み替える」。できあがると、判定は 1 本のコマンドの出力を読むだけになる。今ある 0.2 系の行は承認の時刻を持たないので数えず、「最初の 5 本」は、この直しを手元の plugin に入れた（人が頼んで `claude plugin update` した）後の 5 本から数え直す。最小版の spec の目的の確かめ（承認から done の分の中央値）も、このコマンドの中央値（done と block の分を足した spec ごとの分数の中央値）で読む。

## 要件
- R1: autopilot.py が runs.jsonl に書く done・block・merged の行は、その時点の state.json の `approved_at`（承認の時刻。epoch 秒）を `approved_at` の欄に持つ。
- R2: `autopilot.py runs` は、runs.jsonl の行のうち、`repo` 欄が今の repo の root（git の共通ディレクトリの親）かその下のパスで、`version` が 0.2 以上で、`approved_at` を持ち、`kind` が done か block の行だけを読む。JSON の object として読めない行は飛ばし、飛ばした行の数を出す。runs.jsonl が無ければ、無いと出して rc 0 で終わる。
- R3: `autopilot.py runs` は、spec ごと・`approved_at` ごとに、時刻の最も早い done か block の行の `active_min` だけを取り、spec の分数をその和とする（同じ承認の後に書かれた行は足さない）。
- R4: `autopilot.py runs` は、最初の承認の時刻の早い順に spec を並べ、予算を判定できた spec が N 本（`--first`、既定 5）そろうまで、spec ごとに名前・分数・予算・予算超えか・block の行の数と理由（done の後の block の行も含めた、その spec の block の行の全部）を 1 行で出す。予算は、その spec の行の `repo` 欄のパスの `docs/specs/<spec の名前>/spec.md`、無ければ今の repo の root の同じパスの `- 予算: <整数> 分` の行から読む。行が無ければ「予算なし」、どちらの spec.md も読めなければ「spec を読めない」と出し、その spec は N 本にも予算超えの数にも入れない（並べはする）。
- R5: `autopilot.py runs` は、最後に、予算を判定できた spec の分数の中央値、そのうち block の行が 1 本以上ある spec の数、「予算超え <k> / <判定できた数>（判定できない <m>）」を出し、判定できた数が N に届かなければ「まだ <N> 本に届かない」と出す。`--first` が 5 で、判定できた数が 5、k が 3 以上のときだけ「`/autopilot` の欠陥として直す」と出す。
- R6: root の CLAUDE.md の進め方の判定は、数え方の文の代わりに `autopilot.py runs` の出力で決めると書く（PR #468 で書いた束ね方・分数の出し方の文を消す）。

## 物差し
- R1: `python3 -m pytest plugins/spec-autopilot/tests/test_runs_report.py -q -k r1`
- R2: `python3 -m pytest plugins/spec-autopilot/tests/test_runs_report.py -q -k r2`
- R3: `python3 -m pytest plugins/spec-autopilot/tests/test_runs_report.py -q -k r3`
- R4: `python3 -m pytest plugins/spec-autopilot/tests/test_runs_report.py -q -k r4`
- R5: `python3 -m pytest plugins/spec-autopilot/tests/test_runs_report.py -q -k r5`
- R6: なし（文書の直し。文書の語を assert するテストは書かない規則）
- 守る: plugins/spec-autopilot/tests/test_runs_report.py、plugins/spec-autopilot/tests/test_min_*.py、.github/workflows/*.yml
- 逃げ道の許可: plugins/spec-autopilot/tests/test_runs_report.py（fixture の import の F401）

## 非目標
- マージ後の手戻りの PR の数を数えること（runs.jsonl に無い。今どおり人が数える）
- 評価役と main のトークン数を数えること
- `approved_at` の無い行（0.1 系の行と、この直しの前に 0.2 系で書いた行）を数えること。承認の時刻を at − active_min で逆算すると丸めで同じ承認を割るため
- 予算の行を lint で必須にすること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/core.py:145（log。行に approved_at を足す）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:431（main。`runs` を足す。`dir` を取らない）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1（docstring のコマンドの一覧）
- 変える: CLAUDE.md:31
- 変える: plugins/spec-autopilot/README.md:21（runs.jsonl の説明に承認の時刻と `runs` を足す）
- 新規: plugins/spec-autopilot/tests/test_runs_report.py（version の境界〔0.1.55 は外し、0.2.0・0.10.0 は読む〕と、R5 の判定できた数が 5 の境界を持たせる）
- 手本: plugins/spec-autopilot/tests/test_min_runlog.py、tests/test_min_fixtures.py（runs・SPEC_AUTOPILOT_HOME を tmp に向ける）
- 同じ入力: runs.jsonl を読むコードは plugin に無い（tests/test_min_fixtures.py:166 だけ）
- 回帰テスト: `python3 -m pytest plugins/spec-autopilot/tests/test_min_runlog.py plugins/spec-autopilot/tests/test_runs_report.py plugins/spec-autopilot/tests/test_min_layout.py plugins/spec-autopilot/tests/test_context_budget.py -q`

## 制約
- 予算: 60 分
- scripts/ は autopilot.py・core.py・ruler.py の 3 本のまま（test_min_layout）
- 公開 repo なので、社内の repo 名・社内で測った件数を書かない

## 自走の範囲
- 範囲: マージまで
- QA の環境: なし
- QA の書き込み先: なし
