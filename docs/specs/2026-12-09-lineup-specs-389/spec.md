# 記録した spec の state.json を読む処理を 1 つにし、行列を進める読み手が state.json の無い spec で止まらないようにする

- ADR: docs/adr/2026-12-09-lineup-specs-389.md

## 目的
人の発言（順に）:「Issueを順次対応して」「直す中身が決まっているものはHITL不要で順次マージして良い」、#389 に進むかの問いに「#389 に進む」。直す Issue は #389（本文とコメントの写し: docs/specs/2026-12-09-lineup-specs-389/evidence/issue-389.md）。

観測した事実: `lineup.py next` は（#375 の直しで）記録した spec の state.json が無いとき、その spec を飛ばして次へ進む。ところが、行列を進める側のほかの読み手は、今も記録したすべての spec の state.json を自分で読み、無い spec で止まる。Stop hook は `lineup.py next` を求めず、見回り役はセッションを起こさず、`autopilot.py approve --queue` は traceback で落ちる。飛ばした spec は done・block になるまで記録から外れないので、人のいない夜の間の行列が止まったままになる。

できあがったら、state.json の無い spec が記録に残っていても、Stop hook と見回り役は `lineup.py next` を求め続け、`approve --queue` は落ちずに承認する。state.json があるのに読めない spec では、今までどおり止まる。

## 要件
- R1: 記録した spec の state.json が無い（ファイルが無い・記録したパスがファイルになった）とき、Stop hook は、ほかの spec の有無によらず、その spec を読めない理由に数えない。ほかに着手できる queued の spec があれば `lineup.py next` を求めて止め、無ければその spec のために止めない。止めずに放すときも、state.json が無いために飛ばした spec の名前を 1 行知らせる（`lineup.py next` の `skipped:` の行と同じく）。state.json があるのに読めない spec があるときは、今までどおり読めない理由で止める。
- R2: 記録した spec のうち 1 本の state.json が無く、ほかに着手できる queued の spec があるとき、見回り役は host の死んだそのセッションを起こす。
- R3: このセッションの記録に state.json の無い spec があるとき、`autopilot.py approve <dir> --by .. --queue` と `autopilot.py lint <dir> --queue` は traceback で落ちず、その spec を前に並ぶ見込みの分数に数えずに通す。state.json があるのに読めない spec があるときは、traceback で落ちず、その spec の名前と state.json が読めないことを書いた 1 行の ERROR で断る。
- R4: `lineup.py next` が 1 回目に読んだ後に、レビュー待ち（wait、kind=review）の spec の state.json が消えたとき、next はその spec を再開せず（state.json を書き戻さず）、traceback で落ちずに、残りの行列を進める。読み直したときに state.json があるのに読めないなら、再開せずに ERROR の 1 行で止まる。
- R5: 後の spec と依る spec の対のファイル（lineup-after.json）か、依る spec・後の spec の state.json が、深い入れ子の JSON（Python の版によっては読むと RecursionError になる）のとき、`lineup.py next`・`autopilot.py approve --queue`・block の後の承認し直しは traceback で落ちず、それぞれ今の「読めない」の扱い（next は後の spec を読めない理由で block、approve --queue は依る spec が引けない ERROR、承認し直しは後の spec の待ちの記録を消していない NOTE を出して続ける）になる。

## 非目標
- state.json があるのに読めない spec を飛ばすこと（自走中かもしれないので、今までどおり止まる）
- 記録から state.json の無い spec を外すこと（ブランチか worktree を戻せば行列に戻る）
- `lineup.py next` の 1 回目の読み・依る spec の待ち方・block の理由の文を変えること（#375 で決めた）
- 版数を上げること（ほかの直しと合わせて、最後に版数だけの PR で上げる）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/state.py:55-56（load_state）
  - メモ: load_state は、読めない形（RecursionError を含む）を ValueError に包んで上げる（文に元の型名を入れる）。こうすると、ValueError を受ける今の受け口（autopilot.dependency_dirs・waits.py）は変えずに受かる。spec のディレクトリの一覧を受け、state を組で読み、state.json の無い spec と読めない spec を分けて返す関数をここに足す（下の層で scripts を import しない。stop.py・autopilot.py・lineup.py から循環なしに使える。記録の一覧は呼び出し元が session.recorded_specs で読んで渡す）。無いとみなす例外の集合は lineup.MISSING（FileNotFoundError・NotADirectoryError）と同じにし、ここに移す。tests/test_import_layers.py の LOWER・OWNERS（state が持つ名前の組）に足した名前を入れる
- 変える: plugins/spec-autopilot/scripts/lineup.py:132-216（MISSING、released、specs）
  - メモ: specs は state.py の関数を使い、tell の 1 行と ERROR の文は今のまま出す
- 変える: plugins/spec-autopilot/scripts/lineup.py:247-354（resume、cmd_next）
  - メモ: レビュー待ちを再開する 2 つのループ（先頭と末尾）で、再開の直前に読み直し、消えた spec は再開しない
- 変える: plugins/spec-autopilot/hooks/stop.py:409-498（decide、lineup_demand、goal_demand）
  - メモ: 記録した spec の state は state.py の関数で読む。無い spec は judge にも行列にも渡さない。読めない spec は今までどおり読めない理由にする
- 変える: plugins/spec-autopilot/hooks/stop.py:599-624（anomaly_notice）
  - メモ: 同じ種類の箇所。state.json の無い spec・読めない spec で例外になり、ほかの spec の知らせも落ちる（with_notice が握りつぶす）。その spec だけを飛ばし、残りを知らせる
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1004-1018（ahead_minutes）
  - メモ: ahead_minutes は state.py の関数の読めた組だけを数え、読めない spec があれば 1 行の ERROR で断る。dependency_dirs は load_state が ValueError に包むので変えない。autopilot.py は 1508 行で、行数を増やさない
- 変える: plugins/spec-autopilot/scripts/after.py:25-36（pairs）
  - メモ: 読みの受け口が (OSError, ValueError) だけで、RecursionError がすり抜ける。読めない形を全部受けて ValueError にする（load_state と同じ源で包む形）
- 変える: plugins/spec-autopilot/tests/test_lineup.py:1351-1360（test_stop_hook_demands_next_while_queued_specs_remain）
  - メモ: この近くに R1・R3・R4・R5 のテストを足す
- 変える: plugins/spec-autopilot/tests/test_watch.py:112-118（test_wakes_a_session_with_queued_specs_and_nothing_building）
  - メモ: この近くに R2 のテストを足す
- 変える: plugins/spec-autopilot/tests/test_import_layers.py:217-237（LOWER、test_state_out_session_import_only_stages_among_scripts）
  - メモ: state.py に足した関数の名前を、下の層が持つ名前の組に足す（state.py は scripts を import しないまま）
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:978
  - メモ: lint --queue が ahead_minutes を呼ぶ
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1021-1030
  - メモ: queue_lint（approve --queue）が ahead_minutes と dependency_dirs を呼ぶ
- 呼び出し元: plugins/spec-autopilot/scripts/waits.py:10-57
  - メモ: clear_waits_on・running_other が after.pairs と load_state を呼ぶ。受け口は (OSError, ValueError, AttributeError) で、源が ValueError に包めば受かる。waits.py は変えない
- 呼び出し元: plugins/spec-autopilot/scripts/watch.py:156-176
  - メモ: 見回り役の reasons が stop.lineup_demand を使い回すので、R1 の直しで求めを見つける（watch.py は変えない見込み）
- 別の実装: plugins/spec-autopilot/scripts/lineup.py:195-216
  - メモ: specs が「無い」と「読めない」を分けて読む今の唯一の実装。これを下の層に寄せる
- 同じ入力: recorded_specs
- 手本: plugins/spec-autopilot/tests/test_lineup.py:512-552
  - メモ: #375 の、state.json を消す・壊す・ファイルにするテストの形を借りる
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_watch.py plugins/spec-autopilot/tests/test_goal_stop.py plugins/spec-autopilot/tests/test_stop_bounds.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_import_layers.py -q -n auto

## 変えない挙動
- next は state.json の無い spec を 1 行出して飛ばし、次に着手する: plugins/spec-autopilot/tests/test_lineup.py::test_next_skips_a_recorded_spec_without_state_json_with_the_reason_and_starts_the_following_one
- next は state.json があるのに読めない spec で、着手せずに ERROR で止まる: plugins/spec-autopilot/tests/test_lineup.py::test_next_stops_without_starting_anything_when_a_recorded_state_json_is_unreadable
- 対のファイルが壊れているとき、Stop hook は行列を読めないと言う: plugins/spec-autopilot/tests/test_lineup.py::test_stop_hook_says_the_line_cannot_be_read_when_lineup_after_json_is_broken
- 目的の求めだけでは見回り役は起こさない: plugins/spec-autopilot/tests/test_watch.py::test_does_not_wake_a_session_that_only_has_the_goal_demand

## 前提
- 目的に届く: 行列を進める読み手（Stop hook・見回り役・approve --queue）が、next と同じ「無い spec は飛ばす・読めない spec は止まる」の集合で読めば、next が飛ばす spec でほかが止まることは無くなる（RecursionError は受け口ごとではなく、読む源の load_state・after.pairs で ValueError に包む）
- 運用: なし（コードの直しだけで、人や main が続けて行う作業は無い）
- 普通のやり方: 同じ入力を読む処理を 1 か所に寄せ、例外の分け方をそろえるのは、この repo が #375 で lineup の中に取った形（specs・released で同じ集合）を広げるもの
- 前提: Stop hook の lineup_demand・goal_demand は、記録したすべての spec を autopilot.load_state で読み、無い spec で FileNotFoundError を上げる
  - path: plugins/spec-autopilot/hooks/stop.py:462
  - path: plugins/spec-autopilot/hooks/stop.py:481
- 前提: 見回り役は lineup_demand の例外を握りつぶして起こさない
  - path: plugins/spec-autopilot/scripts/watch.py:170-173
- 前提: ahead_minutes は記録したすべての spec を load_state で読む
  - path: plugins/spec-autopilot/scripts/autopilot.py:1005
- 前提: after.pairs・dependency_dirs・waits.py の受け口は RecursionError を受けない
  - path: plugins/spec-autopilot/scripts/after.py:32
  - path: plugins/spec-autopilot/scripts/autopilot.py:1016
  - path: plugins/spec-autopilot/scripts/waits.py:25
- 過去: #375 の直し（PR 393。spec は main に無く、変更は commit 672fc9ee〜f76c2886）は、lineup.py の specs・released だけを直し、ほかの記録の読み手を非目標にした。#389 はその独立レビューが挙げた。同じ Issue を直す PR・spec は、gh の検索（PR 393 だけが当たり、#389 を挙げた PR）と git grep（0 件）で無いと確かめた

## 作り方
spec のディレクトリの一覧を受けて state の組を読み、state.json の無い spec と読めない spec を分けて返す関数を state.py に置き（下の層で scripts を import しない。stop.py・autopilot.py・lineup.py が循環なしに import できる。記録の一覧は呼び出し元が session.recorded_specs で渡す）、lineup.specs・Stop hook・ahead_minutes をその関数に寄せる。読めない形（RecursionError を含む）は、受け口ごとではなく、読む源の load_state と after.pairs で ValueError に包む。レビュー待ちの再開は、再開の直前に読み直す（docs/adr/2026-12-09-lineup-specs-389.md）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | decide・lineup_demand・goal_demand・anomaly_notice が state.py の関数で読み、無い spec を渡さず、飛ばした名前を知らせる | 全部 |
| R2 | 見回り役は stop.lineup_demand を使い回すので、R1 の直しで Stop hook と同じ判定で `lineup.py next` の求めを見つける | 全部 |
| R3 | ahead_minutes は state.py の関数の読めた組だけを数え、読めない spec があれば ERROR で断る | 全部 |
| R4 | 再開の直前に読み直し、消えた spec は再開せず、読めない spec では ERROR で止まる | 全部 |
| R5 | load_state と after.pairs が、読めない形を ValueError に包んで上げる | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の git repo で spec を 2 本 `approve --queue` し、1 本目の state.json を消して Stop hook（hooks/stop.py）に停止の入力を渡す。別に、1 本目の state.json を壊したときも渡す | base は「判定できない」で止まり `lineup.py next` を含まない。tip は block の理由に `lineup.py next` を含み、無い spec の名前を読めない理由に出さない。壊したときは tip も読めない理由で止める |
| R2 | 手元で実物 | R1 と同じ記録で、host の死んだセッションに対して watch.py を 1 回回す（claude をスタブにする） | base は起こさず、tip はそのセッションを 1 回起こす |
| R3 | 手元で実物 | spec を 2 本 `approve --queue` し、1 本目の state.json を消して 3 本目を `approve --queue` する。state.json を壊したときも同じに回す | base は traceback で落ちる。tip は、消したときは traceback を出さずに rc 0 で承認し 3 本目は queued、壊したときは traceback を出さずに 1 本目の名前を書いた ERROR で断り、3 本目は discovery のまま |
| R4 | 手元で実物 | レビュー待ちの spec を 1 本置き、gh をスタブにして承認の問い合わせの間にその spec の state.json を消してから next を回す | base は消えた state.json を書き戻すか traceback で落ちる。tip は state.json を書き戻さず、traceback を出さない |
| R5 | 手元で実物 | lineup-after.json と、依る spec・後の spec の state.json を深い入れ子にして、next・approve --queue・block の後の承認し直しを回す。手元の Python の json.loads が深い入れ子で RecursionError を上げないときは、json.loads を RecursionError を上げるものに差し替えて同じに回す | base は traceback で落ちる。tip は traceback を出さず、next は後の spec を読めない理由で block にし、approve --queue は依る spec が引けない ERROR で断り、承認し直しは NOTE を出して rc 0 |

- 目的の確かめ: R1

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: bug-fix
- 想定する脅威: 事故だけ（ブランチの切り替え・worktree の削除・壊れた記録）。敵対的に作った記録は対象にしない

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境:
- QA の書き込み先:
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:
- ロールバック:
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
