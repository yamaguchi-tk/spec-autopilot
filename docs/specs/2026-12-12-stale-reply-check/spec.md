# PR のスレッドで「対応した」と返した直しが、後の commit で消えたまま、マージしないようにする

- ADR: docs/adr/2026-12-12-stale-reply-check.md

## 目的
自走の中で、レビューの指摘に「<sha> で対応した」と PR のスレッドに返した後、後のタスクの commit がその直しを消し、スレッドの返信が嘘のままマージされた（観測した失敗。main は返信して resolve したが、評価役の high を直す実装役へのタスクに、その指摘と返信を渡さなかった。実装役は PR のスレッドを読む手順を持たず、直しを外した。後のレビューが同じ指摘を出し直した）。同じ型を別の PR でも 2 件測った（返信に書いた権限・コメントが、後の commit で汎用の形に書き換えられて消えた）。
人は、対処療法でなく根本で直すこと（「根本的な解決をしたい 対処療法では困る」）と、その検査を完了条件に入れること（「完了条件にも入れる」「完了条件で進める」）を選んだ。止まれば、main は元の指摘を読み直し、直し直すか、今どこで成り立つかをスレッドに返す。

## 要件
- R1: `overnight.py ready <dir> --pr <n>`（`--rollback` でない）で、PR の inline のレビューのスレッドのうち、人の書き手の最後のコメント（bot のコメントは飛ばす）が名指しした commit がスレッドのファイルに足した行が、PR の head で全部消えている（head にファイルが無いときを含む）スレッドが 1 本でもあるとき、ready は rc=1 で ERROR を出し、スレッドごとにファイルの path・最後のコメントの URL・名指しした commit の短い sha を並べ、元の指摘を読み直して、直し直すか、今どこで成り立つか（ファイルと行、または新しい sha）をそのスレッドに返すよう言う。
- R2: スレッドに人の書き手のコメントが無いとき、人の書き手の最後のコメントが手元の git にある commit を名指ししないとき、名指しした commit がスレッドのファイルを変えていないか、そのファイルに足した行が 0 件のとき、足した行のうち 1 行でも head に残るとき、ready は R1 の理由では断らない（スレッドに人が新しい返信を足すと、その返信が人の最後のコメントになり、R1 の判定はその返信で当て直す）。コメントが 0 件の PR では、ready は今と同じに判定する。
- R3: PR の inline のコメントを gh で読めないとき、ready は rc=1 で、読めなかったことと読み直すコマンドを出して断る（ほかの判定は今のまま）。
- R4: `references/after-pr.md` の 2 の ready と merged の説明に、R1・R5 の判定で止まったときの扱い（ready: 元の指摘を読み直し、直し直すか、今どこで成り立つかをスレッドに返してから回し直す。merged: 直し直しは 6 の後続の PR で行い、スレッドには今どこで成り立つか〔ファイルと行〕か後続の PR の番号を返してから打ち直す）を書く。
- R5: 自走中（phase が building）の `overnight.py merged <dir> --pr <n>`（`--rollback` でない）は、マージした PR の head で R1 と同じ判定を当て、止めるスレッドが 1 本でもあれば、マージを記録せず rc=1 で ERROR を出す。ERROR はスレッドごとに R1 と同じ 3 つを並べ、マージ済みなので直し直しは後続の PR で行い、スレッドには今どこで成り立つか（ファイルと行）か後続の PR の番号を返すよう言う（後続の commit の sha はこの PR の head に無いので名指ししない）（コメントを読めなければ R3 と同じに断る）。記録が無いので、`autopilot.py check`・`done` は今の「今の HEAD を含むマージを確かめていない」の ERROR で通らない（ready を飛ばしてマージしても、完了条件が通らない）。スレッドに返信してから merged を打ち直すと記録する。

## 非目標
- 返信の文の意味（「対応した」と書いたか）を読むこと（commit の名指しと行の増減だけで決める）
- 名指しした commit を変えた行が別の場所へ移ったかを追うこと（全部消えたときだけ止め、1 行でも残れば止めない）
- `autopilot.py check` が gh を呼ぶこと（check は gh を呼ばない作りのまま。完了条件への裏付けは R5 の merged の記録を通す）
- 範囲が「PR まで」の spec と、done の後の merged（人が後からマージした PR）への検査（ready と自走中の merged を通らない）
- 実装役に PR のスレッドを読ませる手順（止まった後に main が直す）
- spec-autopilot の外の PR（手で作った PR）への検査

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/overnight.py:696-733（cmd_ready）
  - メモ: overnight.py は 1180 行。判定は新しい module に置き、cmd_ready からは呼ぶだけにする
- 変える: plugins/spec-autopilot/scripts/overnight.py:22-24（全体）
  - メモ: 先頭の usage の文の ready の説明
- 新規: plugins/spec-autopilot/scripts/stale_replies.py
- 新規: plugins/spec-autopilot/tests/test_stale_replies.py
- 変える: plugins/spec-autopilot/tests/test_overnight.py:20-40（全体）
  - メモ: 偽の gh（FAKE_GH）は答えの無い呼び出しに exit 1 を返し、ready・merged を呼ぶ既存のテスト（merged は 17 ファイル）が R3 で落ちる。答えの無い `api repos/{owner}/{repo}/pulls/<n>/comments` には空の答えを返す既定を FAKE_GH の 1 か所に足す
- 変える: plugins/spec-autopilot/scripts/overnight.py:806-865（cmd_merged）
- 変える: plugins/spec-autopilot/references/after-pr.md:16-20（全体）
  - メモ: after-pr.md には字数の上限がある（tests/context-budget.json:26）。超えるなら文を縮める
- 呼び出し元: なし
- 別の実装: なし
- 手本: plugins/spec-autopilot/scripts/overnight.py:106-121（gh、gh_json）
- 手本: plugins/spec-autopilot/tests/test_overnight.py:754
- 同じ入力: headRefOid
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_stacked_merge.py plugins/spec-autopilot/tests/test_merge_qa.py plugins/spec-autopilot/tests/test_deploy_failure.py plugins/spec-autopilot/tests/test_rollback.py plugins/spec-autopilot/tests/test_after_done.py plugins/spec-autopilot/tests/test_records_merge.py plugins/spec-autopilot/tests/test_carry.py plugins/spec-autopilot/tests/test_iac_human_rollback.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_stale_replies.py plugins/spec-autopilot/tests/test_context_budget.py -q -n auto

## 変えない挙動
- inline のコメントが 0 件で読める PR では、評価役の見た HEAD と PR の head の違いがコードなら、ready は今と同じに断り、CI の記録があれば通る: plugins/spec-autopilot/tests/test_overnight.py::test_ready_requires_the_reviewed_head_and_ci_on_it
- 戻す PR（`--rollback`）の ready は、スレッドを読まず今のまま判定する: plugins/spec-autopilot/tests/test_rollback.py
- done の後の merged は、スレッドを読まず今のまま記録する: plugins/spec-autopilot/tests/test_after_done.py

## 前提
- 目的に届く: 名指しした commit の直しが全部消えた返信は、マージの前に止まる。直しの一部だけが消えた返信と、commit を名指ししない返信は止まらない（測った 2 本の実例は、どちらも足した行が全部消えていた）。誤って止まった回は、スレッドに 1 行返すと抜けるので、中身を見ずに返す癖が付くと本物も同じ返事で抜ける（返信に今どこで成り立つかを書かせる手順で減らすだけで、機械では確かめない）
- 運用: main が after-pr.md の 2 で ready と merged を回し、止まったらスレッドを読み直して直すか返信する。止まった回は、後から足した返信としてスレッドに残る
  - 人の発言: 「完了条件で進める」
  - path: plugins/spec-autopilot/references/after-pr.md:16
- 普通のやり方: レビューのスレッドの「対応済み」を後の変更と突き合わせる道具は、GitHub の outdated の表示（行が変わったことだけを示し、直しが消えたかは見ない）のほかに見当たらない（探したのは GitHub の PR のレビューの文書と、この repo の gh api の使い方〔after-pr.md・dead-end.md の禁止文だけ〕）
- 前提: 根本の原因は、返信の主張が後の commit の後も成り立つかを確かめる仕組みが無いことで、main が実装役に指摘を渡し落としたのはその 1 回の現れである。渡す手順を足すのは散文の規則で守られない（repo の CLAUDE.md の原則）ので、マージの前に機械で突き合わせる
  - path: CLAUDE.md:5
- 前提: 人の言う「完了条件」は check が読む完了条件（範囲がマージ以上ならマージの記録）を指す。check は gh を呼ばないので、gh を読む ready でマージの前に止め、merged でマージの記録を止めて完了条件につなぐ
  - path: plugins/spec-autopilot/scripts/deploy.py:353-362
- 前提: merged は自走中にも gh で PR を読む
  - path: plugins/spec-autopilot/scripts/overnight.py:823
- 前提: main が gh で投稿する返信は、人の資格情報で書かれ、書き手の種別は User になる
  - コマンド: `gh api user --jq .type` → User
- 過去: 同じ型の検査の PR・spec は無い（`gh pr list --state all --search "スレッド"` と docs/specs の git grep で、返信と commit を突き合わせる spec は 0 件）。ready の PR の head の判定は docs/specs/2026-12-11-stacked-pr-merge-445 で足した
- 前提: ready は gh で PR の head を読み、評価役の HEAD・CI の記録・check を見て、通れば `gh pr merge` を打つよう言う
  - path: plugins/spec-autopilot/scripts/overnight.py:696-733
- 前提: check は gh を呼ばない
  - path: plugins/spec-autopilot/scripts/deploy.py:353-354
- 前提: PR の inline のコメントの API は、コメントごとに `in_reply_to_id`（返信のときだけ）・`user.type`・`path`・`body`・`html_url`・`created_at` を返す（確認日 2026-12-12）
  - URL: https://docs.github.com/en/rest/pulls/comments
  - コマンド: `gh api repos/<owner>/<repo>/pulls/<n>/comments --paginate --jq '.[]'` → 返信に in_reply_to_id・user.type・path・html_url がある（社外に出せない repo で確認）
- 前提: 公開の repo の PR の inline のコメントは、返信を含めて本物の gh で読める
  - コマンド: `gh api repos/cli/cli/pulls/15310/comments --paginate --jq '.[] | select(.in_reply_to_id!=null) | .id'` → 8 件
- 前提: この repo の PR には inline のコメントが 1 件も無い
  - コマンド: `gh api repos/yamaguchi-tk/spec-autopilot/pulls/<n>/comments --paginate --jq '.[].id'` → 全 PR で 0 件

## 作り方
新しい module `stale_replies.py` に、コメントの一覧（gh の答え）と repo の root と PR の head を受けて、止めるスレッドの一覧を返す関数を置く（gh は呼ばない。git だけを読む）。読み方は次のとおり。
- 人の書き手は `user.type` が `Bot` でないこと。スレッドは `in_reply_to_id` の根（返信でないコメントの id）でまとめ、`created_at`（同じ時刻なら `id`）の順で人の最後のコメントを取る
- 名指しは、本文の語の境界で切った 7〜40 桁の 16 進の語のうち、`git rev-parse --verify --quiet <語>^{commit}` で手元にある commit で、`git diff-tree --no-commit-id -r --name-only` がスレッドの `path` を含む、本文に出た順で最初のもの
- 足した行は、`--literal-pathspecs` を付けた第 1 親との diff（root commit は空の tree との diff）の `+` の行（`+++` の見出しを除き、前後の空白を除いて空でない行）。消えたかは、`git show <sha>:<path>` と `git show <head>:<path>` の行の数え（Counter）で、足した行のどれもが head の数が commit の時点の数より少ないこと
cmd_ready は、評価役の HEAD・CI の判定の後、check の前に、`gh api repos/{owner}/{repo}/pulls/<n>/comments --paginate --jq '.[]'` を読む（出力は 1 行に 1 つの JSON なので、行ごとに読む。gh_json は 1 つの JSON しか読めないので使わない。1 行でも読めなければ R3 の ERROR にし、空の出力は 0 件とする）。この関数を呼び、1 本でもあれば ERROR にし、読めなければ R3 の ERROR にする。cmd_merged は、phase が building で `--rollback` でないとき、gh でマージを確かめた後、記録の前に、同じ読み取りと関数を PR の head（headRefOid）で回す。読み取りと判定は ready と merged で 1 つの関数を共有し、ERROR の末尾の案内だけを分ける。検査は `gh pr view` で MERGED を確かめた後、記録の前に置き、記録済みの早い return は今のまま。偽の gh の既定の空の答えは comments の鍵だけに限り、script に答えがあればそちらを使う（R3 のテストが exit 1 を返せるように）。PR 本文には、観測した失敗の出どころを、社外に出せない repo の名前と件数を伏せて書く（CLAUDE.md の公開の規則）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | stale_replies.py の関数がスレッドの最後のコメントの commit を git で突き合わせ、cmd_ready が ERROR を並べる | 全部 |
| R2 | 同じ関数が、Bot・commit 無し・path を変えない commit・1 行でも残る commit を一覧から外す | 全部 |
| R3 | cmd_ready が gh の失敗を ERROR にし、読み直すコマンドを出す | 全部 |
| R4 | after-pr.md の 2 に止まったときの扱いを書く | 全部 |
| R5 | cmd_merged が building で同じ読み取りと関数を回し、止めるスレッドがあれば記録しない | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 代役 | 本物の gh で公開の repo の inline の返信のある PR（読み取りだけ。例: cli/cli の 15310）の comments を cmd_ready と同じコマンドで読み、スレッドに組めること（名指しの commit は手元に無いので止めない）を確かめる。そのうえで、一時の git repo で、ファイルに行を足す commit S、その行を全部消す commit、の順に作り、S を名指しした人の返信が最後のコメントのスレッドを gh の代役で返して `overnight.py ready` をかける。観測した失敗の形（返信の後のタスクが直しを外した）を再現する | rc=1 で、ERROR に path・html_url・S の短い sha が出る。直す前の ready（今の main）は同じ入力で rc=0 |
| R2 | 代役 | R1 の repo で、スレッドが Bot のコメントだけのとき・人の返信の後に Bot が返信したとき（止まる）・本文に sha が無いとき・S が別の path だけを変えたとき・S がそのファイルの行を消しただけのとき・足した行の 1 行を head に残したとき・S を名指しした返信の後に人の返信を足したとき、それぞれ ready をかける | どれも R1 の理由では断らない（評価役・CI・check の判定は今のまま） |
| R3 | 代役 | gh の代役がコメントの読み取りで exit 1 を返すときに ready をかける | rc=1 で、読めなかったことと読み直すコマンドが出る |
| R5 | 代役 | R1 の repo で、ready を打たずに、gh の代役でマージ済みの PR を返して `overnight.py merged` を打ち、続けて `autopilot.py check` を回す。スレッドに人の返信を足してから merged を打ち直す | 1 回目の merged は rc=1 で記録せず、check は「今の HEAD を含むマージを確かめていない」で落ちる。後続の commit の sha を名指しした返信では止まり続け、ファイルと行か後続の PR の番号の返信を足した後の merged は記録し、check のその ERROR が消える。今の main の merged は同じ入力で記録する |
| R4 | 手元で実物 | after-pr.md の 2 を読む | ready が止める条件と、止まったときに元の指摘を読み直し、直し直すか今どこで成り立つかをスレッドに返してから ready を回し直すことが書いてある |

- 目的の確かめ: R1
- 代役の理由: R1（名指しの commit が手元の git にあり、直しが消えた返信を持つ公開の PR が無く、書き込み先も無い。読み取りの形は本物の gh で確かめ、止まる判定は gh の応答だけを代役にして、git・state・CLI は実物）
- 代役の理由: R2（R1 と同じ）
- 代役の理由: R3（gh の失敗を本物で起こせない）
- 代役の理由: R5（R1 と同じ）

## 制約
- 予算: 90 分
- 大きさ: M
- 想定する脅威: 事故だけ（返信の主張が嘘のままマージすること）。返信の本文と `path` は人か agent が書く信頼しない値で、git の読み取りの引数にだけ使う（本文からは 16 進の形を確かめた語だけを使い、`path` は `--` の後か `<sha>:<path>` の組で渡し、改行・NUL を含む path は捨てる）。敵対的な書き手が止めを外すこと（後の返信を足す）は防がない
- playbook: feature、external-service

## モデル
<!-- 書かなければ既定（実装 sonnet-high・評価 opus-high）。始めから上げる役だけ書く。実装: sonnet-high・opus-medium・opus-xhigh・fable、評価: opus-high・opus-xhigh・fable（評価は既定より下げない） -->

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時の git repo
- QA の書き込み先:
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
