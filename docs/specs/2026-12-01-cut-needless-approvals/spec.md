# 人に承認と判断を求めるのを、要る場面だけにする

- ADR: docs/adr/2026-12-01-cut-needless-approvals.md

## 目的
2026-11-28〜12-01 のセッションを分析すると、中身を変えていない spec の承認し直しが 5 件以上あった。同じ spec を 6 回承認した例もある。目的の spec の子では、相談役に同じ子の承認を 5 回聞き直した例と、人に「次の子へ進む」を聞いて止まった例があった。利用者は分析の観点に「無駄な承認」を挙げた。分析から出した改善案 10 個のうち、利用者は「1〜3 で始める」と返した。1〜3 は、外の原因の block で承認し直しを要らなくする案、載せ替えの失敗と block の連鎖を止める案、相談役の聞き直しと「次の子へ進む」の問いを止める案である。

続けて、別のセッション（rxmail の Terraform 取り込み、12-01 14:03〜15:47）で人に承認や判断を求めた場面を並べると、次のことが見えた。利用者はそのセッションについて「コンテキスト無しで承認を求められる　何度も求められる　のはなんで？」と問い、原因の一覧に「そのあたりも一括で修正して　フロー自体の設計に関わる話だと思う」と返した。

- 引き継いだ直後のセッションが、利用者の見ていない経緯を前提に「c05 をこの内容で承認しますか」と、子の番号と内部の呼び名だけで問うた。利用者は「c05がなんなのかが不明」と返した
- 1 通に、c11・c04 の判断、文言の直し 11 点、c06 以降の進め方の 2 択が混ざり、問いが最後に埋もれた
- 戻せる作業（spec の直し）の「進めてよいですか」を 25 分に 3 回問うた。規則（人に問うのは 3 つだけ）は SessionStart の文にあるが、守られていない
- 子の承認を相談役 2 本で通す道で、検証役が「確かめられない」主張を 1 件返すと人の承認に落ちる。c03（22 件中 1 件。経緯の記録についての主張）と c05（16 件中 1 件。CI を回すまで分からない AWS の権限）がこれで人に回った。IaC の spec は AWS でしか確かめられない点が必ず残る
- さらに別のセッション（目的の spec open-issues-batch の子の承認、12-01 15:50）では、前の子のマージの後、次の子 4 本が着手の検査で「変えるファイルが 6 本以上」として block になった。着手の lint が、init の時点の commit から数えたので、その後にマージされた前の子の変更まで数えた。spec の中身は変えておらず、相談役 2 本の道も「直す文が無いなら人に戻す」の決まりで通らず、人が「4 本とも承認し直す」と返した。利用者は「こっちでも承認のし直しが発生している　しかもコンテキスト無し」と言った

この spec では、人に承認を求めるのを、spec の中身を変えたときと相談役が否を返したときだけにし、人に問う文は、その文だけで答えられる形を機械で守らせる。仕組みが原因の block（依る spec の block・載せ替えの失敗・差分の外の失敗）は、人の承認なしに続きへ戻れるようにする。Issue #208 の 1 のうち着手の数え方（R7）と、3（依る spec の block の連鎖。R1）を受け持つ。

この spec を承認するときにも、承認し直しが 1 回起きた。人に示す前の `lint --goal` は OK だったが、`approve --goal` だけが「依る spec のある spec は --queue で承認する」の ERROR を出し（`- 依る spec: なし` の行を依る spec の名前と読んだ）、その行を消したので人の返事を求め直した。利用者は「1文字変えて承認は無駄だよね」と言い、承認の前の検査と承認の検査を揃える直し（R9）を足すよう返した。

## 要件
- R1: `lineup.py next` が queued の spec に着手するとき、依る spec が block か、依る spec を名前で 1 本に決められないなら、lineup.py は後の spec を block にせず queued のまま残す。同じ理由が続く間は、runs.jsonl に block の行を足さない。依る spec が着手できる状態に戻ったら、次の `lineup.py next` が人の発言も相談役も無しに後の spec に着手する。こうして待つ queued の spec があるだけでは、Stop hook は着手を求めない。待つ queued の spec と待つ理由は、`autopilot.py status` と朝の報告に出る。対のファイルか依る spec の state.json が読めないときは、今のとおり block にする。
- R2: `lineup.py next` が依る spec の先端の上に載せ替えるとき、作業ツリーの commit していない変更が spec の置き場（`docs/specs/` の下）のファイルだけなら、lineup.py はその変更を失わずに載せ替える。置き場の外に変更があるときは、今のとおり載せ替えられないとして扱う。
- R3: 自走中（building・wait）に main が `autopilot.py block <dir> --outside` で記録した spec は、spec.md・ADR の先頭・`## 自走の範囲` の節が最後の承認のときと同じなら、`autopilot.py resume <dir>` で、人の発言も相談役も無しに自走に戻る。同じ承認の巡で 2 回目の `--outside` の block の後は、resume は断り、今のとおり承認し直しを求める。人か相談役が承認し直したら、回数は 0 に戻る。
- R4: `autopilot.py approve --by-advisor` は、その spec について相談役（fable-advisor の段の表の名前）か検証役（advice-checker の段の表の名前）が否（相談役の `承認: 否`、検証役の反証あり・R6 で数えない主張を除いた確かめられない 1 以上）を返していたら、spec を直して聞き直した後でも断る。数える起動は、子の承認なら親の目的の承認より後、block の後の承認し直しなら block より後のものである。人の承認（`--by` だけ）は今のとおり受ける。断る文は、人に 1 通で示し、`lineup.py next` で次の spec へ進むよう示す。
- R5: このセッションが目的として承認した親 spec に、受け持つ子の無い親の要件か、R4 で断られていない discovery の子が残り、このセッションに自走中の spec と着手できる queued の spec が無いとき、Stop hook は turn を終えさせず、子を作る・相談役で承認して `lineup.py next` で進めるよう求める。親の要件が全部、done・block の子か R4 で断られた子に受け持たれたら、求めない。同じ turn で 2 回続けて求めた後は放す（子が lint で通らない・人の返事が要るときに turn を終えられるように）。
- R6: 相談役 2 本で通す承認（子の承認・block の後の承認し直し・軽量フローの M の承認）で、検証役が「確かめられない」とした主張が、承認する spec の「## 前提」の `  - 未確認:` を持つ前提と同じ点を指すと機械で確かめられれば、approve はその主張を確かめられないの数に入れない。そうして数えなかった主張は、done の後の人への報告（朝の報告）に、spec と前提の行と一緒に並ぶ。同じ点を指すと確かめられないか、`  - 未確認:` を持たない前提なら、今のとおり確かめられないに数える。
- R7: `lineup.py next` が queued の spec に着手するとき、lineup.py は統合先（origin）を fetch してから着手の lint を当て、spec の init の後に統合先へマージされた変更（同じ worktree で前に回した子の変更を含む）を、その spec の大きさと変えるファイルに数えない。fetch できないときは今のとおり数え、block の理由に fetch できなかったことを書く。
- R8: このセッションが spec-autopilot の spec を作った・承認した・引き受けた（init・approve・adopt・resume を実行した）後、assistant の最後の文が人への問い（`？` で終わる行）を含むとき、Stop hook は、その文が次の 4 つを満たさなければ turn を終えさせず、書き直すか問わずに進むよう求める。(1) `？` で終わる行がちょうど 1 つ。(2) `問いの種類:` の行が 1 つあり、値が「人しか知らない事実」「操作の許可」「目的を変える決定」のどれか。(3) `背景:` の行があり、問う理由になった出来事を、子の番号・要件の番号などの内部の呼び名だけで済ませずに書いている（内部の呼び名には、同じ行で何を指すかを添える）。(4) `推奨:` の行がある。求める文は、3 つの種類に当たらない問いなら問わずに進めると示す。
- R9: `autopilot.py lint <dir> --goal` は、`autopilot.py approve <dir> --goal` が人の発言の門より前に出す ERROR を、同じ spec に全部出す（`- 依る spec:` の行がある spec を --queue で承認するよう求める ERROR を含む）。こうして lint が OK を出した spec は、人の発言の門のほかの理由で approve --goal に断られない。

## 非目標
- 分析の改善案の 4〜10（pre-pr-review の巡を止める、評価役の外の原因の park、自分の plugin の PR のマージを聞かない、回帰テストの一覧の検査、spec の行の下書き、手順書の分割、待ちを事象で起こす）。利用者が 1〜3 を選んだので、別の spec にする
- 分析の観点の「呼び出した方が良いのに呼べていない」と「予定より時間がかかっている」のうち、1〜3 に入らないもの。分析と pstack の記事との突き合わせは会話で報告済みで、この spec には取り込まない
- block の後の相談役 2 段の承認し直しの手順そのもの（R4・R6 で否と確かめられないの数え方だけを変える）
- spec の中身を変えたときの子ごとの承認し直し（正当な承認なので減らさない）
- 問いの中身の良し悪し（背景が十分か・推奨が妥当か）を機械で判定すること。R8 は行の有無と形だけを見る
- Issue #208 の 1 のうち完了の検査（check）が後の spec の commit を数える件・2（依る spec の lint が着手まで遅れる）・4（承認し直しで前の巡の記録を数えない）
- AskUserQuestion の tool で出す問い（選択肢つきの UI で示すので、R8 は本文の問いだけを見る）
- 手順書の構成の変更（振り分け役・段ごとのファイル・原則の索引への分割、経緯の文を ADR へ移す。Issue #209 の向き）。利用者が「次の spec にする」と決めたので、この spec の done の後に別の目的の spec にする。この spec が script に移した規則の文は、その spec で手順書から消す

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/lineup.py:50-64（block）
- 変える: plugins/spec-autopilot/scripts/lineup.py:82-101（put_on）
- 変える: plugins/spec-autopilot/scripts/lineup.py:161-183（startable、demand）
- 変える: plugins/spec-autopilot/scripts/lineup.py:204-240（cmd_next）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1151-1172（cmd_block）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1191-1202（cmd_resume）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1070-1100（cmd_approve）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1217-1243（status）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:902-931（cmd_init）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:969-978（cmd_lint）
- 変える: plugins/spec-autopilot/scripts/morning.py:32-43（_waiting）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1453-1464（main）
- 変える: plugins/spec-autopilot/scripts/advisor_approval.py:54-115（launches、reply_errors）
- 変える: plugins/spec-autopilot/scripts/goal.py:45-51（approve）
- 変える: plugins/spec-autopilot/scripts/goal.py:96-123（child_errors）
- 変える: plugins/spec-autopilot/hooks/stop.py:417-424（lineup_demand）
- 変える: plugins/spec-autopilot/commands/autopilot.md:64（全体）
- 変える: plugins/spec-autopilot/commands/autopilot.md:153-171（全体）
- 変える: plugins/spec-autopilot/tests/test_lineup.py:166-176（test_next_blocks_the_spec_that_depends_on_a_blocked_spec）
- 変える: plugins/spec-autopilot/tests/test_lineup.py:273-300（test_next_blocks_a_dependent_spec_whose_dependency_is_not_in_the_session_record、test_next_blocks_a_dependent_spec_whose_dependency_name_matches_two_specs）
- 変える: plugins/spec-autopilot/tests/test_lineup.py:366-408（test_next_blocks_a_dependent_spec_after_cmd_block_dropped_its_dependency_from_the_record、test_no_state_json_of_the_dependent_pair_holds_a_local_path_after_queue_start_and_end、test_next_blocks_when_the_pair_written_at_the_queue_names_another_spec_than_after、test_next_blocks_when_the_dependency_directory_of_the_pair_is_gone）
- 変える: plugins/spec-autopilot/tests/test_advisor_approval.py:88-92（test_approve_by_advisor_uses_the_later_advisor_reply_when_it_was_asked_again）
  - メモ: R4 で、spec について否を返した起動の後の聞き直しは通らなくなる。今のテストの起動は prompt に spec の名前を含まないので、作り方の数え方では当たらないが、R4 の意図に合わせて書き直す
- 変える: plugins/spec-autopilot/scripts/lineup.py:134-155（start）
- 変える: plugins/spec-autopilot/scripts/morning.py:46-55（_head_lines）
- 変える: plugins/spec-autopilot/hooks/stop.py:378-415（decide）
- 変える: plugins/spec-autopilot/hooks/session_start.py:27-62（全体）
- 変える: plugins/spec-autopilot/agents/advice-checker.md:31-37（全体）
- 変える: plugins/spec-autopilot/commands/spec.md:25-36（全体）
- 呼び出し元: plugins/spec-autopilot/hooks/stop.py:396
- 呼び出し元: plugins/spec-autopilot/scripts/watch.py:171
- 呼び出し元: plugins/spec-autopilot/scripts/lineup.py:262-274
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1090-1091
- 別の実装: plugins/spec-autopilot/scripts/transcript.py:16
  - メモ: resume の出力の文を数える。blocked からの resume で文を変えるなら、異常の数え方が崩れないか確かめる
- 別の実装: plugins/spec-autopilot/hooks/user_prompt.py:4-6
  - メモ: resume が人の発言の門を通る前提の説明。blocked からの resume は人の発言を求めないので、説明を合わせる
- 手本: plugins/spec-autopilot/scripts/lineup.py:169-170（review_wait。待つ spec を判定する関数）
- 手本: plugins/spec-autopilot/scripts/transcript.py:121-126（_asks。本文が問いで終わるかを読む）
- 手本: plugins/spec-autopilot/scripts/goal.py:126-154（cover。親の要件ごとの子と phase）
- 同じ入力: phase、blocked、spec_sha256、scope_sha256、goal、after、SPEC_AUTOPILOT_HOME、CLAUDE_CONFIG_DIR
  - メモ: autopilot.py は 1,493 行で、利用者の目安の 1,500 行に近い。R3・R4 で足すコードは別のモジュールに置く
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_goal.py plugins/spec-autopilot/tests/test_goal_child.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_stop_bounds.py plugins/spec-autopilot/tests/test_small_fixes_2.py plugins/spec-autopilot/tests/test_watch.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_autopilot_r3_equivalence.py plugins/spec-autopilot/tests/test_size.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_tasks_comment_rows.py plugins/spec-autopilot/tests/test_spec_command.py plugins/spec-autopilot/tests/test_anomalies.py -q -n auto

## 変えない挙動
- 承認の後に spec.md か ADR の先頭が変わった spec は、着手で block になる: plugins/spec-autopilot/tests/test_lineup.py::test_next_blocks_a_spec_changed_after_the_approval_and_starts_the_following_one
- 着手の時点で lint が通らない spec は block になる: plugins/spec-autopilot/tests/test_lineup.py::test_next_blocks_a_spec_whose_check_at_the_start_fails
- 依る spec の先端の上に載せ替えて着手する: plugins/spec-autopilot/tests/test_lineup.py::test_next_starts_a_dependent_spec_on_top_of_its_dependency
- block の後の承認し直しは、人の発言か相談役 2 段が要る: plugins/spec-autopilot/tests/test_autopilot.py::test_resume_from_blocked_requires_reapproval
- 相談役 2 段の可で、block の spec が自走に戻る: plugins/spec-autopilot/tests/test_advisor_approval.py::test_approve_by_advisor_returns_a_blocked_spec_to_building
- 子は人の発言なしに相談役 2 段で queued になる: plugins/spec-autopilot/tests/test_goal_child.py::test_child_needs_no_human_prompt
- wait の後の resume は人の発言が要る: plugins/spec-autopilot/tests/test_autopilot.py::test_wait_releases_stop_hook_and_resume_needs_user

## 前提
- 目的に届く: R1〜R5 で、観測した承認し直しのうち、依る spec の block・載せ替えの失敗・差分の外の失敗によるものと、相談役の聞き直し・「次の子へ進む」の問いは無くなる。マージの許可の問いと、pre-pr-review の巡の多さは残る（非目標）
- 運用: 利用者が /autopilot で目的の spec を 1 回承認し、子と着手は main と script が人に聞かずに進め、人は朝の報告で block と相談役の否を読む
  - 人の発言: 「無駄な承認」
  - path: plugins/spec-autopilot/commands/autopilot.md:64
- 普通のやり方: 作業ツリーに変更があるまま載せ替えるときは `git rebase --autostash` で退避して戻すのが普通だが、この repo の worktree は stash の積み場を共有し、戻しが衝突しても rebase は終了コード 0 で終わるので使わない（ADR に書いた）
- 過去: 承認し直しの負担は PR 39（相談役 2 本で承認し直す）・85（block の後は相談役の承認し直しを先に試す）・91（コードが同じならマージとデプロイの記録を持ち越す）・111（承認の門の起点を lint が通した中身の時刻にする）で減らしてきたが、外の原因の block の承認し直しと、相談役の否の後の聞き直しは残っている。`gh pr list --state all --search "承認し直し"` で確かめ、Issue #208 を直す PR・spec は gh と git grep で 0 件だった
- 前提: put_on は `git rebase` を打ち、失敗したら `rebase --abort` して載せ替えられないとして block の理由を返す
  - path: plugins/spec-autopilot/scripts/lineup.py:96-100
- 前提: `git rebase --autostash` は、退避した変更の戻しが衝突しても終了コード 0 で終わり、変更を stash に残す
  - コマンド: `git rebase --autostash base` → 一時 repo で作業ツリーの f を base と衝突する中身に変えて回すと rc=0 で、Applying autostash resulted in conflicts と出て stash@{0} が残り、f が UU
- 前提: cmd_next は、依る spec を名前で 1 本に決められないときと、依る spec が block のときに、後の spec を block にする
  - path: plugins/spec-autopilot/scripts/lineup.py:222-232
- 前提: startable は依る spec の phase が待ち（WAITING）でなければ着手できるとし、demand はそれで Stop hook の着手の要求を出す
  - path: plugins/spec-autopilot/scripts/lineup.py:161-183
- 前提: lineup の block は毎回 runs.jsonl に block の行を書き、queued_from が discovery でなく承認の巡の記録があるときだけ、その巡を history に移す
  - path: plugins/spec-autopilot/scripts/lineup.py:50-64
- 前提: approve の門は、blocked の spec では block の時刻より後の人の発言か相談役の記録を求める
  - path: plugins/spec-autopilot/scripts/autopilot.py:1040-1044
  - path: plugins/spec-autopilot/scripts/autopilot.py:1090-1091
- 前提: resume は wait の後だけを受け、人の発言を求める
  - path: plugins/spec-autopilot/scripts/autopilot.py:1191-1196
- 前提: reply_errors は、相談役と検証役のそれぞれ最後の起動の返答だけを見るので、否の後に聞き直して可が出れば通る
  - path: plugins/spec-autopilot/scripts/advisor_approval.py:96-104
  - path: plugins/spec-autopilot/tests/test_advisor_approval.py:88-92
- 前提: subagent の記録（subagents/*.jsonl）の最初の行は user の行で、その content に起動の prompt が入る
  - コマンド: `head -1 <このセッションの subagents の jsonl> | python3 -c '…'` → type=user、content は「spec のディレクトリ: …/docs/specs/2026-11-24-s-prototype-gate」で始まる
  - path: plugins/spec-autopilot/scripts/advisor_approval.py:54-79（launches は rows[0] の timestamp だけを読み、prompt は読んでいない）
- 前提: 検証役は、主張ごとに `<主張の要約>: 成り立つ | 成り立たない | 確かめられない — <読んだ file:line など>` の行を書き、判定の行に確かめられないの数を書く
  - path: plugins/spec-autopilot/agents/advice-checker.md:35-36
- 前提: 着手の lint と大きさは、state.json の start（init の時点の commit。依る spec があれば依る spec の先端）から数え、手元の refs/remotes/origin/HEAD だけが変えたファイル（main_only）を除く。着手のときに fetch しないので、手元の origin/HEAD が前の子のマージより古いと、前の子の変更を数える
  - path: plugins/spec-autopilot/scripts/autopilot.py:391-406
  - path: plugins/spec-autopilot/scripts/autopilot.py:418-425
  - path: plugins/spec-autopilot/scripts/autopilot.py:443-450
  - path: plugins/spec-autopilot/scripts/autopilot.py:913-917
  - path: plugins/spec-autopilot/scripts/lineup.py:140-147
- 前提: Stop hook は payload の transcript_path で transcript を読める
  - path: plugins/spec-autopilot/hooks/stop.py:349-353
- 前提: 人に問うのを 3 つに限る規則と問いの書き方は、SessionStart の文と commands/spec.md の文で、機械の検査は無い
  - path: plugins/spec-autopilot/hooks/session_start.py:31
  - path: plugins/spec-autopilot/commands/spec.md:25-36
- 前提: Stop hook の行列の要求は queued の spec と review の wait だけを数え、discovery の子を数えない
  - path: plugins/spec-autopilot/hooks/stop.py:417-424
- 前提: approve は、--queue を付けず依る spec の行があり phase が discovery の spec を ERROR にするが、lint（--goal を含む）はこの検査をしない
  - path: plugins/spec-autopilot/scripts/autopilot.py:1075-1076
  - path: plugins/spec-autopilot/scripts/autopilot.py:969-971
- 前提: approve --goal は phase を discovery のまま残し、セッションの記録に親を足さない
  - path: plugins/spec-autopilot/scripts/goal.py:45-51

## 作り方
3 つの子に分ける。どれも人の承認を求める場面を、spec の中身を変えたときと相談役が否を返したときに絞る。

1. 子 1（R1・R2）: lineup.py の着手
   - 依る spec の block と「1 本に決められない」は、block にしない。queued のまま、待つ理由を state.json に書き、同じ理由なら書き直さない（runs.jsonl にも書かない）
   - startable は、依る spec が block のとき・1 本に決められないときを着手できないと数える（demand と Stop hook の要求と、R5 の「着手できる queued」がこれを使う）
   - 載せ替えの前に `git status --porcelain` を見て、変更が全部 `docs/specs/` の下なら、それを 1 つの commit にしてから rebase する
   - 待つ理由は status と朝の報告（morning の _waiting）に出す
2. 子 2（R3）: block に `--outside` を足す。外の block の回数を state.json の今の承認の巡に数え、承認（人・相談役）で 0 に戻す
   - resume は、wait の後は今のとおり人の発言を求め、`--outside` の blocked は承認時の hash と節の hash が同じで回数が 1 のときだけ人の発言なしに戻す
   - autopilot.py は 1,500 行の目安に近いので、判定は別のモジュールに置く。status・docstring・user_prompt.py の説明も合わせ、resume の出力の文は transcript.py の RESUME_OUT に当たる形のまま保つ
3. 子 3（R4・R5）: 相談役の否を spec ごとに数え、目的の spec の残りの子を Stop hook が求める
   - launches が起動の最初の user の行（prompt）も返し、prompt に spec のディレクトリ名がある起動を、その spec についての起動と数える
   - commands/autopilot.md の手順で、相談役と検証役の両方の prompt に spec のディレクトリを渡すと書く
   - approve --goal でセッションの記録に親を足し、Stop hook は goal.cover と R4 の判定で残る子を数える
   - 合わせて、commands/autopilot.md の目的の spec の項と「人に戻るとき」の文を、R3〜R5 の振る舞いに合わせて直す
4. 子 4（R6・R7）: 承認の門と着手の数え方
   - 検証役の出力の「確かめられない」の行に、spec の未確認の前提と同じ点なら `（spec の未確認: <前提の行の原文>）` を添えさせる。approve は、添えた行が spec の `- 前提:` の行と一致し、その下に `  - 未確認:` があるときだけ数から外し、外した主張を state.json に残して朝の報告に並べる
   - 着手（lineup.py の start）で lint の前に `git fetch --quiet --no-prune origin` を打つ。数え方（main_only）は変えない
5. 子 5（R8）: 人への問いの形を Stop hook で守らせる
   - Stop hook が transcript の最後の assistant の文を読み（問いかは transcript.py の _asks の読み方に合わせる）、`？` で終わる行があれば、`問いの種類:`・`背景:`・`推奨:` の行と `？` の行の数を見る。足りなければ block の理由で書き直しを求める（同じ turn で 2 回続けて止めたら放す。止め続けて費用を使わない）
   - 対象は、このセッションの記録（sessions/<id>.json）に spec があるか、このセッションが init・approve・adopt・resume を打ったセッションに限る（init でも記録に足す）
   - SessionStart の相談役の規則と commands/spec.md の問いの書き方に、この 3 行の形を書く
6. 子 6（R9）: lint --goal と approve --goal の検査を揃える
   - approve の中で人の発言の門より前に足している ERROR（今は依る spec の行と --queue の検査）を 1 つの関数にまとめ、lint --goal と approve の両方から呼ぶ

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | cmd_next の 2 つの block を、queued のまま待つ理由を書く形に替え、startable で待つ spec を着手できないと数える | 全部 |
| R2 | put_on の rebase の前に、変更が docs/specs の下だけなら commit し、外にあれば今の失敗を返す | 全部 |
| R3 | cmd_block に --outside を足して印と回数を残し、resume が印つきの blocked を、承認時の hash と節の hash が同じで回数が 1 のときだけ戻す | 全部 |
| R4 | launches が prompt も返し、spec 名を含む起動の否が窓の中にあれば approve --by-advisor を断る | 全部 |
| R5 | approve --goal で親をセッションの記録に足し、Stop hook が goal.cover と R4 の判定で残る子を数えて求める | 全部 |
| R6 | 検証役が確かめられない行に spec の未確認の前提を引かせ、approve が前提の行と突き合わせて数から外し、朝の報告に並べる | 全部 |
| R7 | 着手の lint の前に origin を fetch し、既存の main_only で統合先に入った変更を数えない | 全部 |
| R8 | Stop hook が最後の文の問いの行と 3 つの行を数え、足りなければ書き直しを求める | 一部（背景が十分かは判定しない） |
| R9 | approve の門の前の追加の ERROR を関数にまとめ、lint --goal からも呼ぶ | 全部 |
- 緩めた案: R8（形の検査をやめ、規則の文だけにする。得るもの: Stop hook が増えず、問いのたびに止まる費用が無い。失うもの: 今と同じく文が守られず、文脈の無い問いと戻せる作業の確認が残る）

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時 repo で、依る spec を block にして `lineup.py next` を 2 回と Stop hook を 1 回、依る spec を done にしてもう 1 回 `lineup.py next` を回す | 2 回とも後の spec が queued のままで、runs.jsonl に block の行が増えず、Stop hook は着手を求めない。3 回目で後の spec が building になる |
| R2 | 手元で実物 | 一時 repo で、state.json だけを変更したまま依る spec の先端の上に `lineup.py next` で着手する。spec の置き場の外のファイルを変えたままでも回す | 前者は着手でき、HEAD が先端を祖先に持ち、変更した state.json の中身が commit に残る。後者は今のとおり載せ替えられないと出る |
| R3 | 手元で実物 | 一時 repo で building の spec を `block --outside` にして `resume`、もう一度 `block --outside` にして `resume` を回す。spec.md を変えた後の `resume` と、人の承認し直しの後の `block --outside` と `resume` も回す | 1 回目の resume は人の発言なしに building に戻る。2 回目の resume と、spec.md を変えた後の resume は断られる。承認し直しの後の resume は通る |
| R4 | 手元で実物 | 一時の CLAUDE_CONFIG_DIR に、spec 名を prompt に含む相談役の記録を `承認: 否` → `承認: 可` の順に置き、`approve --by-advisor` を回す。別の spec 名の否だけがある場合も回す | 前者は断られ、断る文が人への 1 通と `lineup.py next` を示す。後者は通る。`--by` の人の承認は前者でも通る |
| R5 | 手元で実物 | 一時 repo で目的の spec を承認し、子 1 を done、子 2 を discovery にして Stop hook を回す。子 2 を R4 で断られた状態にしてもう一度回す | 1 回目は turn を止め、子の承認と `lineup.py next` を求める文を出す。2 回目は止めない |

| R6 | 手元で実物 | 一時の CLAUDE_CONFIG_DIR に、検証役の記録（確かめられない 1 件が spec の未確認の前提を引く／引かない／spec に無い前提を引く）を置き、`approve --queue --by-advisor` を回す | 引く場合だけ通り、state.json にその主張が残り、朝の報告にその主張と前提の行が出る。ほかの 2 つは今のとおり断られる |
| R7 | 手元で実物 | 一時 repo（bare の origin つき）で、子 A・B を同じ worktree で init して承認し、A を origin の既定のブランチにマージした後、手元の origin/HEAD を古いまま `lineup.py next` で B に着手する。origin を外した repo でも回す | 前者は B の着手の lint の変えるファイルに A のファイルが入らず、B が building になる。後者は今のとおり数え、block の理由に fetch できなかったことが出る |
| R8 | 手元で実物 | 一時のセッションの記録と transcript で、最後の文が (1) 3 行つきの問い (2) 行の無い問い (3) `？` が 2 行 (4) 問いの無い報告 の 4 通りで Stop hook を回す。spec の記録の無いセッションでも (2) を回す | (1)(4) は止めない。(2)(3) は書き直しを求める文で止める。2 回続けて止めた後は放す。記録の無いセッションの (2) は止めない |
| R9 | 手元で実物 | 一時 repo で、「## 制約」に `- 依る spec: なし` を持つ L の spec に `lint --goal` を回し、行を消してもう一度 `lint --goal` と、人の発言を記録して `approve --goal` を回す | 1 回目の lint が approve と同じ ERROR を出す。行を消した後は lint が OK で、approve --goal も人の発言の門のほかで断られない |

- 目的の確かめ: R1

## 制約
- 予算: 420 分
- 大きさ: L
- playbook: bug-fix
- 想定する脅威: main が spec の中の欠陥を外の原因と偽って `--outside` で block し、人の承認を飛ばす（resume は spec の hash と節が承認のときと同じで、承認の巡に 1 回だけに限る）
- 想定する脅威: 検証役が確かめていない主張に spec の未確認の前提を引いて、人の承認を飛ばす（approve は前提の行の一致と `  - 未確認:` の有無を機械で見て、外した主張は朝の報告に必ず並べる）
- 想定する脅威: Stop hook が問いの形で止め続け、turn が終わらず費用を使う（同じ turn で 2 回止めたら放す）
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
