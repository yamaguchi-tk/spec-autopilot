# 依る spec の block と載せ替えの失敗で、後の spec を block にしない

- ADR: docs/adr/2026-12-01-cna-1-lineup-wait.md

## 目的
目的の spec「人に承認と判断を求めるのを、要る場面だけにする」（docs/specs/2026-12-01-cut-needless-approvals）の子。親の目的は、中身を変えていない spec の承認し直し（観測で 5 件以上、同じ spec を 6 回）と、文脈の無い問いを減らすことで、利用者は分析の観点に「無駄な承認」を挙げ、「そのあたりも一括で修正して　フロー自体の設計に関わる話だと思う」と返した。依る spec の block の連鎖と、載せ替えの失敗による承認し直しを無くす。Issue #208 の 3 を受け持つ

## 要件
- R1: `lineup.py next` が queued の spec に着手するとき、依る spec が block か、依る spec を 1 本に特定できないなら、lineup.py は後の spec を block にせず queued のまま残す。同じ理由が続く間は、runs.jsonl に block の行を足さない。依る spec が着手できる状態に戻ったら、次の `lineup.py next` が人の発言も相談役も無しに後の spec に着手する。こうして待つ queued の spec があるだけでは、Stop hook は着手を求めない。待つ queued の spec と待つ理由は、`autopilot.py status` と朝の報告に出る。依る spec の記録が読めないときは、今のとおり block にする。
- R2: `lineup.py next` が依る spec の先端の上に載せ替えるとき、作業ツリーの commit していない変更が spec の置き場（`docs/specs/` の下）のファイルだけなら、lineup.py はその変更を失わずに載せ替える。置き場の外に変更があるときは、今のとおり載せ替えられないとして扱う。

## 非目標
- 親 spec のほかの要件（R3・R4・R5・R6・R7・R8・R9）。ほかの子が受け持つ
- 親 spec の非目標の全部（docs/specs/2026-12-01-cut-needless-approvals/spec.md の「## 非目標」）
- 依る spec の block そのものを解くこと（依る spec は今のとおり人か相談役の承認し直しで戻る）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/lineup.py:1-14（全体）
  - メモ: モジュールの docstring の「1 本に決まらなければ blocked」「依る spec が block なら blocked」を直す
- 変える: plugins/spec-autopilot/scripts/lineup.py:82-101（put_on）
- 変える: plugins/spec-autopilot/scripts/lineup.py:161-183（startable、demand）
- 変える: plugins/spec-autopilot/scripts/lineup.py:204-240（cmd_next）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1217-1243（status）
- 変える: plugins/spec-autopilot/scripts/morning.py:32-43（_waiting）
- 変える: plugins/spec-autopilot/commands/autopilot.md:87（lineup）
  - メモ: 「まとめて承認する」の項の「依る spec が block なら、後の spec も block になる」を直す
- 変える: plugins/spec-autopilot/tests/test_lineup.py:166-174（test_next_blocks_the_spec_that_depends_on_a_blocked_spec）
- 変える: plugins/spec-autopilot/tests/test_lineup.py:261-270（test_next_still_reads_an_absolute_path_left_in_after_by_the_earlier_version）
- 変える: plugins/spec-autopilot/tests/test_lineup.py:273-300（test_next_blocks_a_dependent_spec_whose_dependency_is_not_in_the_session_record、test_next_blocks_a_dependent_spec_whose_dependency_name_matches_two_specs）
- 変える: plugins/spec-autopilot/tests/test_lineup.py:366-399（test_next_blocks_a_dependent_spec_after_cmd_block_dropped_its_dependency_from_the_record、test_no_state_json_of_the_dependent_pair_holds_a_local_path_after_queue_start_and_end、test_next_blocks_when_the_pair_written_at_the_queue_names_another_spec_than_after）
- 呼び出し元: plugins/spec-autopilot/scripts/lineup.py:50-64
  - メモ: block。着手の block の残りの理由（承認の後の変更・lint・載せ替え・読めない記録）が呼ぶ。中身は変えない
- 呼び出し元: plugins/spec-autopilot/hooks/stop.py:396
- 呼び出し元: plugins/spec-autopilot/scripts/watch.py:171
- 呼び出し元: plugins/spec-autopilot/scripts/lineup.py:262-274
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1146-1147
  - メモ: done の後の morning.report と morning.notify
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:810-817
  - メモ: notify・report の CLI
- 手本: plugins/spec-autopilot/scripts/lineup.py:169-170（review_wait。待つ spec を判定する関数）
- 手本: plugins/spec-autopilot/scripts/lineup.py:228-229（wait の依る spec を待つ後の spec を queued のまま飛ばす）
- 同じ入力: phase、blocked、after、SPEC_AUTOPILOT_HOME
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_stop_bounds.py plugins/spec-autopilot/tests/test_watch.py plugins/spec-autopilot/tests/test_small_fixes_2.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_runlog.py plugins/spec-autopilot/tests/test_tasks_comment_rows.py -q -n auto

## 変えない挙動
- 承認の後に spec.md か ADR の先頭が変わった spec は、着手で block になる: plugins/spec-autopilot/tests/test_lineup.py::test_next_blocks_a_spec_changed_after_the_approval_and_starts_the_following_one
- 着手の時点で lint が通らない spec は block になる: plugins/spec-autopilot/tests/test_lineup.py::test_next_blocks_a_spec_whose_check_at_the_start_fails
- 依る spec が人を待つ間は、後の spec を queued のまま飛ばす: plugins/spec-autopilot/tests/test_lineup.py::test_next_passes_over_a_spec_whose_dependency_is_waiting_for_a_person
- 依る spec の先端の上に載せ替えて着手する: plugins/spec-autopilot/tests/test_lineup.py::test_next_starts_a_dependent_spec_on_top_of_its_dependency
- spec の置き場の外の追跡済みのファイルに commit していない変更があれば、載せ替えられないとして block になる: plugins/spec-autopilot/tests/test_lineup.py::test_next_blocks_a_dependent_spec_that_cannot_be_put_on_its_dependency
- 対の先のディレクトリが消えた依る spec は、block になり、Stop hook の着手の要求に数えない: plugins/spec-autopilot/tests/test_lineup.py::test_next_blocks_when_the_dependency_directory_of_the_pair_is_gone
- 同上: plugins/spec-autopilot/tests/test_lineup.py::test_demand_does_not_count_a_dependent_spec_whose_dependency_directory_of_the_pair_is_gone
- 対のファイルが読めないときは block になる: plugins/spec-autopilot/tests/test_lineup.py::test_next_blocks_with_the_reason_that_lineup_after_json_cannot_be_read
- 依る spec の state.json が読めないときは block になる: plugins/spec-autopilot/tests/test_lineup.py::test_next_blocks_with_the_reason_that_the_state_json_of_the_dependency_cannot_be_read
- 着手の block は runs.jsonl に block の行を書く: plugins/spec-autopilot/tests/test_runlog.py::test_lineup_next_block_at_start_appends_row_with_null_active_min_when_no_earlier_round
- morning.py は下の層だけを import し、関数の複雑度を 10 以下に保つ: plugins/spec-autopilot/tests/test_import_layers.py::test_morning_imports_only_lower_modules_among_scripts
- 同上: plugins/spec-autopilot/tests/test_import_layers.py::test_morning_functions_stay_within_the_complexity_target_except_the_moved_notify

## 前提
- 目的に届く: 親 spec（2026-12-01-cut-needless-approvals）の R1・R2 を満たし、親の目的のうち依る spec の block と載せ替えの失敗による承認し直しを無くすところに届く。親のほかの要件はほかの子が受け持つ
- 運用: 利用者が /autopilot で目的の spec を 1 回承認し、子と着手は main と script が人に聞かずに進め、人は朝の報告で block と相談役の否を読む。待つ queued の spec は、その spec の `- 通知:` の先への知らせと、その spec の朝の報告（`overnight.py report <dir>`）と `autopilot.py status` で読む
  - 人の発言: 「無駄な承認」
  - path: plugins/spec-autopilot/commands/autopilot.md:64
- 普通のやり方: この repo では、依る spec が人を待つ（wait）間の後の spec を、block にせず queued のまま飛ばしている（lineup.py:228-229 の `if not startable(...): continue`。tests/test_lineup.py:177 が確かめる）。この子はそれと同じ形に寄せ、違いは待つ理由を state.json に残して status と朝の報告に出すところだけ
- 普通のやり方: 作業ツリーに変更があるまま載せ替えるときは `git rebase --autostash` で退避して戻すのが普通だが、この repo の worktree は stash の積み場を共有し、戻しが衝突しても rebase は終了コード 0 で終わるので使わない（この spec の ADR に書いた）
- 過去: 依る spec の block で後の spec を block にする分岐は、lineup.py を切り出した最初の commit からあり（`git log -S'が block")' -- plugins/spec-autopilot/scripts/lineup.py` で e4afa9c）、「名前で 1 本に決められない」の block は、after に名前だけを書く直し（302acf3）で足した。どちらも待つ形にする直しは、gh と git grep で見つからなかった（Issue #208 の 3 が未着手）
- 前提: put_on は `git rebase` を打ち、失敗したら `rebase --abort` して載せ替えられないとして block の理由を返す
  - path: plugins/spec-autopilot/scripts/lineup.py:96-100
- 前提: git は、追跡済みのファイルに commit していない変更があると rebase を始めず終了コード 1 で終わる。未追跡のファイルは、載せ替え先と同じパスでなければ rebase を塞がず、作業ツリーに残る。同じパスなら rebase は終了コード 1 で止まる
  - コマンド: `git rebase <base>` → 一時 repo で、追跡済みの docs/specs/b/state.json を変えたまま回すと `cannot rebase: You have unstaged changes` で rc=1。それを commit し、未追跡の docs/specs/other.md を残して回すと rc=0 で、other.md は未追跡のまま残る。載せ替え先にある core.js と同じパスの未追跡のファイルを置いて回すと `untracked working tree files would be overwritten by checkout` で rc=1
- 前提: `git rebase --autostash` は、退避した変更の戻しが衝突しても終了コード 0 で終わり、変更を stash に残す
  - コマンド: `git rebase --autostash base` → 一時 repo で作業ツリーの f を base と衝突する中身に変えて回すと rc=0 で、Applying autostash resulted in conflicts と出て stash@{0} が残り、f が UU
- 前提: cmd_next は、依る spec を名前で 1 本に決められないときと、依る spec が block のときに、後の spec を block にする。対のファイルか依る spec の state.json が壊れているときも block にする
  - path: plugins/spec-autopilot/scripts/lineup.py:220-232
- 前提: 対の先のディレクトリが消えたとき（state.json が無い）、released は [] を返し、dependency は「1 本に決められない」と同じ (名前, None) を返す
  - path: plugins/spec-autopilot/scripts/lineup.py:104-131
- 前提: startable は依る spec の phase が待ち（WAITING）でなければ着手できるとし、demand はそれで Stop hook の着手の要求を出す。依る spec が blocked でも着手できると数える
  - path: plugins/spec-autopilot/scripts/lineup.py:161-183
- 前提: lineup の block は毎回 runs.jsonl に block の行を書き、overnight.notify で spec の `- 通知:` の先に知らせる
  - path: plugins/spec-autopilot/scripts/lineup.py:50-64
- 前提: 朝の報告（morning.report）は、渡された spec 自身の state.json だけを読み、人の判断を待つものを _waiting で作る。done の後に autopilot.py が出し、`overnight.py report <dir>` でも出せる。`- 通知:` が Slack の DM なら notify も報告の行を載せる
  - path: plugins/spec-autopilot/scripts/morning.py:32-53
  - path: plugins/spec-autopilot/scripts/morning.py:145-153
  - path: plugins/spec-autopilot/scripts/morning.py:167-191
  - path: plugins/spec-autopilot/scripts/autopilot.py:1146-1147
- 前提: morning.py が import できる scripts は deploy・ladder・transcript・stages・state だけで、関数の複雑度は notify を除いて 10 以下
  - path: plugins/spec-autopilot/tests/test_import_layers.py:401-423

## 作り方
1. 依る spec の引き方（state.json の `after` の名前を、このセッションの記録から、無ければ repo の外の対のファイル lineup-after.json から引く）は今のまま。「依る spec を 1 本に特定できない」は、名前で記録にも対にも見つからない・2 本以上ある・対の先の名前が after と違うときを指す。「依る spec の記録が読めない」は、対のファイルか依る spec の state.json が壊れているとき（今の ValueError）と、対の先のディレクトリが消えたときを指す。後者は戻らない待ちなので、今のとおり block にする（cmd_next で、対が after と同じ名前を指し、そのディレクトリに state.json が無いかを見て分ける。released と demand の扱いは変えない）
2. 依る spec が block のときと 1 本に特定できないときは、block を呼ばない。queued のまま、state.json に待つ理由（`waiting_on`: 理由の文と時刻。手元のパスは masked で伏せる）を書き、前と同じ理由なら書き直さない。理由を初めて書いた・変わったときだけ overnight.notify で知らせる（block と同じ知らせ方）。runs.jsonl には書かない。着手するときに `waiting_on` を消す
3. startable は、依る spec が blocked のときと 1 本に特定できないときを着手できないと数える（demand と Stop hook の要求がこれを使う）
4. 載せ替えの前に、追跡済みのファイルの変更（`git status --porcelain --untracked-files=no`）を見る。全部が `docs/specs/` の下なら、それだけを 1 つの commit にしてから rebase する。外にあれば今のとおり rebase を打ち、失敗を返す。未追跡のファイル（同じ worktree に置いたほかの子の spec の置き場など）は commit に含めない。未追跡のファイルが載せ替え先と同じパスで rebase を塞ぐときは、今のとおり `rebase --abort` して載せ替えられないとして block にする。`--autostash` は使わない（この spec の ADR の価値観で退けた行）
5. 待つ理由は、`autopilot.py status` の queued の行と、待つ spec 自身の朝の報告（morning の _waiting が、自分の state.json の `waiting_on` を読んで「人の判断を待つもの」に足す）に出す。morning は新しい scripts を import しない
6. lineup.py の docstring と commands/autopilot.md:87 の「依る spec が block なら、後の spec も block になる」を、待つ形に直す
7. 待つ理由は人に届くようにする: morning.notify の 1 行（通知先がデスクトップのときも）に `waiting_on` の理由を足す。`lineup.py next` は待つ spec ごとに `waiting: <名前>（理由）` を stdout に出す（runs.jsonl には書かない）
8. `waiting_on` は、cmd_next で理由が成り立たなくなったとき（依る spec が戻った・別の理由で block になった）と着手のときに消す。status と _waiting は phase が queued のときだけ `waiting_on` を読む
9. 載せ替えの前の commit は、「依る spec の先端が既に祖先なら何もしない」の判定（lineup.py:94-95）の後に置く。commit が失敗したとき（pre-commit hook・identity など）は `--no-verify` で通さず、載せ替えられないとして理由を返す。追跡済みの docs/specs の下の変更は、ほかの spec の state.json も同じ commit に入る（ADR の Consequences に書く）

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | cmd_next の 2 つの block を、queued のまま待つ理由を書く形に替え、startable で待つ spec を着手できないと数え、理由を status と待つ spec の朝の報告に出す | 全部 |
| R2 | put_on の rebase の前に、追跡済みの変更が docs/specs の下だけなら commit し、外にあれば今の失敗を返す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時 repo で、依る spec を block にして `lineup.py next` を 2 回と Stop hook を 1 回、`autopilot.py status` と `overnight.py report` を後の spec に 1 回、依る spec を done にしてもう 1 回 `lineup.py next` を回す | 2 回とも後の spec が queued のままで、runs.jsonl に block の行が増えず、Stop hook は着手を求めず、status と朝の報告に待つ理由が出る。3 回目で後の spec が building になる |
| R2 | 手元で実物 | 一時 repo で、追跡済みの state.json だけを変更し、未追跡のほかの spec の置き場を置いたまま、依る spec の先端の上に `lineup.py next` で着手する。spec の置き場の外の追跡済みのファイルを変えたままでも回す | 前者は着手でき、HEAD が先端を祖先に持ち、変更した state.json の中身が commit に残り、未追跡のファイルは commit に入らず残る。後者は今のとおり載せ替えられないと出る |

- 目的の確かめ: R1

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: bug-fix
- 親 spec: 2026-12-01-cut-needless-approvals
- 親の要件: R1、R2

- マージ後の予算: 30 分

## 自走の範囲
- 範囲: マージまで
- QA の環境:
- QA の書き込み先:
- デプロイの起動:
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
