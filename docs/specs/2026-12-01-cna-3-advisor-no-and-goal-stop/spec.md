# 相談役の否の後の聞き直しを断り、目的の spec の残りの子を Stop hook が求める

- ADR: docs/adr/2026-12-01-cna-3-advisor-no-and-goal-stop.md

## 目的
目的の spec「人に承認と判断を求めるのを、要る場面だけにする」（docs/specs/2026-12-01-cut-needless-approvals）の子。親の目的は、中身を変えていない spec の承認し直し（観測で 5 件以上、同じ spec を 6 回）と、文脈の無い問いを減らすことで、利用者は分析の観点に「無駄な承認」を挙げ、「そのあたりも一括で修正して　フロー自体の設計に関わる話だと思う」と返した。相談役が否を返した子を聞き直しで通す道と、子が done の後に人へ「次の子へ進む」を問って止まる道を無くす

## 要件
- R1: `autopilot.py approve --by-advisor` は、その spec について相談役（fable-advisor の段の表の名前）か検証役（advice-checker の段の表の名前）が否（相談役の `承認: 否`、検証役の反証あり・親の R6 で数えない主張を除いた確かめられない 1 以上）を返していたら、spec を直して聞き直した後でも断る。数える起動は、子の承認なら親の目的の承認より後、block の後の承認し直しなら block より後のものである。人の承認（`--by` だけ）は今のとおり受ける。断る文は、人に 1 通で示し、`lineup.py next` で次の spec へ進むよう示す。
- R2: このセッションが目的として承認した親 spec に、受け持つ子の無い親の要件か、R1 で断られていない discovery の子が残り、このセッションに自走中の spec と着手できる queued の spec が無いとき、Stop hook は turn を終えさせず、子を作る・相談役で承認して `lineup.py next` で進めるよう求める。親の要件が全部、done・block の子か R1 で断られた子に受け持たれたら、求めない。同じ turn で 2 回続けて求めた後は放す（子が lint で通らない・人の返事が要るときに turn を終えられるように）。見回り役は、この求めだけでは止まったセッションを起こさない（人の返事待ちのセッションを起こし続けないため）。

## 非目標
- 親 spec のほかの要件（R1・R2・R3・R6・R7・R8・R9）。ほかの子が受け持つ
- 親 spec の非目標の全部（docs/specs/2026-12-01-cut-needless-approvals/spec.md の「## 非目標」）
- 断られた子と否の理由を、status や朝の報告に新しく出すこと（断る文と、朝の報告の `goal <親>` の結果で読む。下の運用）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/advisor_approval.py:54-115（launches、reply_errors）
- 変える: plugins/spec-autopilot/scripts/goal.py:45-51（approve）
- 変える: plugins/spec-autopilot/scripts/goal.py:96-123（child_errors）
- 変える: plugins/spec-autopilot/hooks/stop.py:378-414（decide）
  - メモ: R2 の求め（goal_demand）を、lineup_demand の後に足す
- 変える: plugins/spec-autopilot/scripts/transcript.py:63-75（Overdue、transcript_lines）
  - メモ: 隣に、最後の人の発言より後の Stop hook の押し返しのうち、渡した本文を含むものが続けて何回あるかを数える関数を足す（作り方 5）
- 変える: plugins/spec-autopilot/commands/autopilot.md:64（全体）
- 変える: plugins/spec-autopilot/commands/autopilot.md:153-171（全体）
  - メモ: 155・167 行の「確かめられない 1 以上」「確かめられない 0 で通る」の文を、cna-4 の除外に合わせて直す（作り方 8）
- 変える: plugins/spec-autopilot/tests/test_advisor_approval.py:88-92（test_approve_by_advisor_uses_the_later_advisor_reply_when_it_was_asked_again）
  - メモ: R1 で、spec について否を返した起動の後の聞き直しは通らなくなる。今のテストの起動は prompt に `spec のディレクトリ:` の行を持たないので、R1 の意図に合わせて書き直す
- 変える: plugins/spec-autopilot/tests/test_watch.py:112-118（test_wakes_a_session_with_queued_specs_and_nothing_building）
  - メモ: 隣に、R2 の求めだけが残るセッションを見回り役が起こさないテストを足す
- 呼び出し元: plugins/spec-autopilot/hooks/stop.py:396
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1089-1091
  - メモ: cmd_approve は cna-4 が reply_errors に d を渡す形にする。block の後の窓は reply_errors が d の state.json から読むので、この子は cmd_approve を変えない
- 呼び出し元: plugins/spec-autopilot/scripts/light.py:44
  - メモ: m_errors も reply_errors を呼ぶ。最後の起動に `spec のディレクトリ:` の行を求めるのは、軽量フローの M の承認にも当たる
- 呼び出し元: plugins/spec-autopilot/scripts/watch.py:156-176
  - メモ: 見回り役の reasons は stop.lineup_demand を読んで止まったセッションを起こす。R2 の求めは lineup_demand の外の関数に置き、reasons からは呼ばない（作り方 4）
- 手本: plugins/spec-autopilot/scripts/goal.py:126-154（cover。親の要件ごとの子と phase）
- 手本: plugins/spec-autopilot/scripts/watch.py:53-56（host_file。セッションの記録の隣に置くファイルの場所）
- 手本: plugins/spec-autopilot/scripts/transcript.py:209-227（_from_human、_human。人の発言と Stop hook の押し返しを見分ける）
- 同じ入力: goal、phase、CLAUDE_CONFIG_DIR、SPEC_AUTOPILOT_HOME、stop_hook_active
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_goal.py plugins/spec-autopilot/tests/test_goal_child.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_stop_bounds.py plugins/spec-autopilot/tests/test_watch.py plugins/spec-autopilot/tests/test_goal_command.py plugins/spec-autopilot/tests/test_spec_command.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_anomalies.py -q -n auto

## 変えない挙動
- 相談役 2 段の可で、block の spec が自走に戻る: plugins/spec-autopilot/tests/test_advisor_approval.py::test_approve_by_advisor_returns_a_blocked_spec_to_building
- 子は人の発言なしに相談役 2 段で queued になる: plugins/spec-autopilot/tests/test_goal_child.py::test_child_needs_no_human_prompt
- 見回り役は queued の spec が残るセッションを起こす: plugins/spec-autopilot/tests/test_watch.py::test_wakes_a_session_with_queued_specs_and_nothing_building

## 前提
- 目的に届く: 親 spec（2026-12-01-cut-needless-approvals）の R4・R5 を満たし、親の目的のうち相談役の聞き直しと「次の子へ進む」の問いを無くすところに届く。main が prompt に `spec のディレクトリ:` の行を書き忘れた起動の否は数えないが、その起動は可としても数えないので、聞き直しでは通らない。親のほかの要件はほかの子が受け持つ
- 運用: 利用者が /autopilot で目的の spec を 1 回承認し、子と着手は main と script が人に聞かずに進める。R1 で断られた子は discovery（block の後なら blocked）のまま残り、人は、main が示す 1 通（断られた子と否の理由）と、朝の報告に main が書く `goal <親>` の結果（子ごとの phase）で読む
  - 人の発言: 「無駄な承認」
  - path: plugins/spec-autopilot/commands/autopilot.md:64（目的の spec の項の (3) 通らない子は discovery のまま残し次の子へ進む、(6) 朝の報告に子ごとの approved_by と goal の結果を書く）
  - path: plugins/spec-autopilot/commands/autopilot.md:155（通らないときは 1 通にまとめて人に示し、lineup.py next で次に進む）
- 普通のやり方: 対象ごとに記録を数える作りは、この repo の goal.cover（親の要件ごとに子と phase を数える）が手本で、subagent の起動の記録は advisor_approval.launches と overnight.launches が同じ置き場（<config>/projects/*/<session>/subagents/）から読む。この子は launches に prompt を足し、cover の数え方を Stop hook から呼ぶ。新しい道具は使わない
- 過去: 相談役 2 本の承認（PR 39・85）と起点を lint の時刻にそろえる直し（PR 111）で advisor_approval が作られ、どの版も最後の起動の返答だけを見てきた（`git log --oneline -- plugins/spec-autopilot/scripts/advisor_approval.py` と `gh pr list --state all --search "承認し直し"` で確かめた）。spec ごとに否を数える直しは無い
- 前提: reply_errors は、相談役と検証役のそれぞれ最後の起動の返答だけを見るので、否の後に聞き直して可が出れば通る
  - path: plugins/spec-autopilot/scripts/advisor_approval.py:95-115
  - path: plugins/spec-autopilot/tests/test_advisor_approval.py:88-92
- 前提: 先に着手する兄弟 cna-4 が、advisor_approval.py に返答 1 本の判定 `reply_verdict(role, reply, d)` と、`reply_errors(session, since, d)` の形を入れる
  - 未確認: cna-4 はまだ着手していない。承認の順（cna-4 の後にこの子）で着手するので、この子の着手の時点では入っている
- 前提: subagent の記録（subagents/*.jsonl）の最初の行は user の行で、その content に起動の prompt が入る。今の相談役・検証役の prompt は、行の先頭が `spec のディレクトリ:` の行をほとんど持たない
  - コマンド: `<config>/projects/*spec-autopilot*/*/subagents/ の相談役・検証役の jsonl の最初の行を python で読み、行の先頭が「spec のディレクトリ:」の行を数える` → この repo のセッションの記録 243 本のうち、その行を持つのは fable-advisor の 6 本（どれも 1 本）だけで、fable-advisor の 129 本と advice-checker の 108 本は 0 本
  - path: plugins/spec-autopilot/scripts/advisor_approval.py:54-79（launches は rows[0] の timestamp だけを読み、prompt は読んでいない）
- 前提: Stop hook の行列の要求は queued の spec と review の wait だけを数え、discovery の子を数えない。見回り役も同じ関数を読んで止まったセッションを起こす
  - path: plugins/spec-autopilot/hooks/stop.py:417-424
  - path: plugins/spec-autopilot/scripts/watch.py:169-175
- 前提: Stop hook の入力の stop_hook_active は、この停止が hook の block の後の続きかを示す真偽 1 つで、同じ turn で何回続けて止めたかを持たない。decide は、読めないものを 1 回止める理由にし、続き（stop_hook_active）では知らせに回して放す
  - path: plugins/spec-autopilot/hooks/stop.py:379
  - path: plugins/spec-autopilot/hooks/stop.py:402-404
  - path: plugins/spec-autopilot/hooks/stop.py:471
- 前提: Stop hook の押し返しは、transcript に、本文が `Stop hook feedback:` の行と、その次の行からの block の reason の全文から成る user の行（isMeta）として残る
  - コマンド: `<config>/projects/*spec-autopilot*/*.jsonl の user の行のうち、本文がこの plugin の CONTINUE の文を含む Stop hook feedback の行を python で読む` → 129 行のすべてが 「Stop hook feedback:」の行の次の行から reason が続き、isMeta が true。最も長い 1,445 字の行も reason の最後の箇条書きの行まで残っていた。これより長い reason が切られないかは未確認
  - path: plugins/spec-autopilot/scripts/transcript.py:22
  - path: plugins/spec-autopilot/scripts/transcript.py:215-227
- 前提: transcript を時間の上限つきで読む関数は、上限を過ぎると Overdue を投げる
  - path: plugins/spec-autopilot/scripts/transcript.py:63-75
- 前提: セッションごとの記録は SPEC_AUTOPILOT_HOME/sessions/<id>.json に置き、見回り役は同じ置き場に <id>.host.json を足している（id は受理集合に合うものだけ）
  - path: plugins/spec-autopilot/scripts/session.py:9-14
  - path: plugins/spec-autopilot/scripts/watch.py:53-56
- 前提: approve --goal は phase を discovery のまま残し、目的の承認の時刻を state.json の goal.at に書くが、セッションの記録に親を足さない
  - path: plugins/spec-autopilot/scripts/goal.py:32-36
  - path: plugins/spec-autopilot/scripts/goal.py:45-51

## 作り方
1. launches が起動の最初の user の行（prompt）も返す。どの spec についての起動かは、prompt の行の先頭が `spec のディレクトリ:` の行（ちょうど 1 本）で決める。その行の値（前後の空白と末尾の `/` を除く）の最後のパスの部分が、承認する spec のディレクトリ名と同じなら、その spec についての起動と数える。行が無い・2 本以上ある起動は、どの spec についての起動でもない
2. 否の判定は、先の兄弟 cna-4 が入れた `reply_verdict(role, reply, d)` を使い、errors が空でない返答を否と数える（親の R6 の除外は reply_verdict の中で当たる。返答の行が読めない形も否に数え、断る側に倒す）。reply_errors の引数は `reply_errors(session, since, d)`（session: セッションの id、since: 起点の時刻、d: 承認する spec のディレクトリの Path。この名前とこの位置）で、返り値は `(errors, excused)` とする。reply_errors は、可として数える相談役と検証役の最後の起動にも、prompt の `spec のディレクトリ:` の行が d を指すことを求める（指していなければ、その旨を errors に足す）
3. 窓の中の否は、advisor_approval.py に足す別の関数（窓の時刻・セッション・d を受け、errors を返す）で数える。窓は、子の承認なら親の state.json の goal.at で、goal.py の child_errors が渡す。block の後の承認し直しなら d の state.json の blocked.at で、reply_errors が d の state.json を state.load_state で読んで当てる（承認の起点〔since〕は spec を直すと後ろへずれ、直す前の否が窓から外れるので、since とは別に block の時刻を使う。autopilot.py の cmd_approve は cna-4 が d を渡す形のまま変えない）。窓の中に d についての起動で否のものが 1 本でもあれば、`approve --by-advisor` を断る。断る文は人への 1 通と `lineup.py next` を示す
4. approve --goal で、セッションの記録の隣のファイル（SPEC_AUTOPILOT_HOME/sessions/<id>.goals.json）に親のパスを足す。自走の spec の記録（<id>.json）には足さず、Stop hook の judge と SessionStart の状態の行を変えない
5. Stop hook の decide は、lineup_demand が何も求めないとき、別の関数（goal_demand）で、記録した親ごとに goal.cover と作り方 3 の判定で残る子と子の無い要件を数えて求める。求めの本文には、その時点の中身（残る子のディレクトリ名と、子の無い親の要件の番号の並び）を入れる。goals.json か親の state.json が読めないときは、decide の今の形に合わせ、読めないものとして 1 回止め、続き（stop_hook_active）では知らせに回して放す。見回り役の reasons は lineup_demand だけを読み、goal_demand を呼ばないので、R2 の求めではセッションを起こさない
6. stop.py の decide の中の順は、既存の止める理由（自走中の spec の判定と、行列の要求〔lineup_demand〕）→ cna-3 の目的の spec の残りの子の求め（goal_demand）→ cna-5 の問いの形の検査（ほかに止める理由が無いときだけ、最後に当てる）とする。
7. 同じ turn で 2 回続けて求めた後は放す。累計ではなく、進みの無い繰り返しで数える。transcript.py に、transcript のパスと照合する文字列（今出そうとする求めの本文）を引数に取る関数を 1 つ置き、最後の人の発言（transcript.py の _human が人と見分けるもの）より後の `Stop hook feedback` の行を後ろから読み、その文字列を含む行が続く数（含まない feedback の行で止める）を返す。goal_demand は、この数が 2 以上なら求めずに放す。子が 1 本進めば本文が変わるので、また求める。transcript が読めない・時間の上限を過ぎた（transcript.Overdue）ときは放す側にする。後に着手する兄弟 cna-5 は、問いの形の検査で同じ関数を使う。新しい置き場のファイルは作らない
8. commands/autopilot.md の目的の spec の項（64 行）と「人に戻るとき」の文（153-171 行）を、相談役と検証役の両方の起動の prompt に、行の先頭が `spec のディレクトリ: <承認する spec のディレクトリ>` の行を 1 本書くことと、R1・R2 の振る舞いに合わせて直す。渡し方はこの手順の文で決める（承認の 3 つの道〔子の承認・block の後の承認し直し・軽量フローの M の承認〕の手順はどれも commands/autopilot.md にある）。SessionStart の相談役の規則（session_start.py の ADVISE）の同じ文は、後に着手する兄弟 cna-5 が入れる
9. あわせて、commands/autopilot.md:155 の「確かめられない 1 以上」と 167 の「`判定: 反証なし（確かめられない 0 / <n>）` の行が出たときだけ通る」を、先の兄弟 cna-4 の除外（spec の未確認の前提を引いて数えなかった主張を除いた確かめられないの数）に合わせて直す

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | launches が prompt も返し、`spec のディレクトリ:` の行で spec を決め、cna-4 の reply_verdict で否と見た起動が窓の中にあれば approve --by-advisor を断る | 全部 |
| R2 | approve --goal で親をセッションの目的の記録に足し、Stop hook が goal.cover と R1 の判定で残る子を数えて、同じ本文の求めが続けて 2 回になるまで求める。見回り役はこの求めを読まない | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の CLAUDE_CONFIG_DIR に、prompt に `spec のディレクトリ: <spec>` の行を持つ相談役の記録を `承認: 否` → `承認: 可` の順に置き、`approve --by-advisor` を回す。別の spec の行の否だけがある場合と、最後の可の起動が `spec のディレクトリ:` の行を持たない場合も回す | 1 つ目と 3 つ目は断られ、1 つ目の断る文が人への 1 通と `lineup.py next` を示す。2 つ目は通る。`--by` の人の承認は 1 つ目でも通る |
| R2 | 手元で実物 | 一時 repo で目的の spec を承認し、子 1 を done、子 2 を discovery にして、同じ turn の transcript に、同じ本文の求めの押し返しの行を 0・1・2 行置いて Stop hook を 3 回回す。続けて子 2 を queued から done に進めて本文が変わった状態で 4 回目を回す。子を R1 で断られた状態にしてもう一度回す。goals.json を壊して、stop_hook_active の無い停止と有る停止を回す。同じ状態で見回り役の tick を回す | 1 回目と 2 回目は turn を止め、子の承認と `lineup.py next` を求める文を出し、3 回目は放す。子が進んだ後の 4 回目は（残る子と要件があれば）また止める。断られた状態では止めない。goals.json が読めないときは 1 回止め、続きでは放す。見回り役はセッションを起こさない |

- 目的の確かめ: R1

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: bug-fix
- 親 spec: 2026-12-01-cut-needless-approvals
- 親の要件: R4、R5
- 依る spec: 2026-12-01-cna-4-unverified-and-fetch
- 想定する脅威: Stop hook が残りの子を求め続け、turn が終わらず費用を使う（同じ本文の求めが続けて 2 回になったら放す）。spec の照合は main の事故だけを想定する。main が prompt に `spec のディレクトリ:` の行を書き忘れた起動の否は数えないが、その起動は可にも数えないので聞き直しで通らない。subagent の記録の偽造は守らない（advisor_approval.py の冒頭の決めと同じ）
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
