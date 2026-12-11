# 目的の spec と子の spec の仕組みを外す

- ADR: docs/adr/2026-12-11-remove-goal-children.md

## 目的
人の方針は「人が出す要件には最終の形しかなく、途中で細かく刻むのはエージェントの都合」「pstack のように夜にできるだけ進められることが必須」で、人が承認するのは要件を書いた spec 1 本、分けるのは PR の単位だけにする。目的の spec を子の spec に分けて回す仕組みは、12/04 以降の done の blocks のうち約 10 件に関わる。そのうち、子を同じ worktree で順に回した HEAD・記録のずれと、子のブランチでの承認し直しの約 5 件は、この仕組みにだけある。仕組みを外し、この約 5 件の種類の block が出ないようにし、目的の spec が子を作ることで生む依る spec の連鎖も無くす（まとめて承認で人が並べた依る spec の連鎖は残る）。

## 要件
- R1: `autopilot.py approve <dir> --goal` か `autopilot.py lint <dir> --goal` を打ったとき、autopilot.py は未知の引数として rc 2 で断り、state.json に `goal` を書かない。
- R2: `autopilot.py goal <dir>` を打ったとき、autopilot.py は未知のサブコマンドとして rc 2 で断る。
- R3: 壁打ち中（discovery）の spec を `approve --queue --by-advisor` で打ったとき、autopilot.py は `- 親 spec:` の行の有無によらず、block の後の承認し直しと同じ門で判定し、人の返事による承認を求めて断る（まとめて承認は人の返事で行う）。
- R4: Stop hook が turn の終わりを判定するとき、stop.py は目的の spec の残りの子を回すよう求めない。
- R5: `lineup.py next` と `autopilot.py status` が出力するとき、出力に目的の spec の引き継ぎメモ（handoff.md）の行を含めない。
- R6: `- 依る spec:` の行のある spec を `lint --queue`・`approve --queue` で承認し `lineup.py next` で着手するとき、autopilot.py と lineup.py は今と同じく依る spec の先端の上に載せ替え、依る spec が block なら待たせ、依る spec のある spec を --queue なしで承認しようとすると断る。
- R7: plugin の手順の文書・agents・hooks の案内文・README を読むとき、目的の spec・子の spec・`--goal`・`親 spec`・`親の要件` を手順として名指しする文が無い。

## 非目標
- `- 依る spec:` とまとめて承認（`--queue`）を外すこと
- 手順の文書の、目的の spec を名指ししない文の書き直し（大きさで止めない変更に合わせる直しは別の PR）
- 進行中の目的の spec を、普通の spec に書き直すこと（手元の plugin を更新する前に人と行う）
- 古い state.json の `goal` を読む互換の仕組み

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/goal.py（全体）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:47（goal）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:566-603（_closing_lint、lint）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:958-975（cmd_lint）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1076-1106（cmd_approve）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1256（handoff_lines）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1430-1493（main）
- 変える: plugins/spec-autopilot/hooks/stop.py:470-477（goal_demand）
- 変える: plugins/spec-autopilot/hooks/stop.py:509-553（goal_demand）
- 変える: plugins/spec-autopilot/scripts/lineup.py:29（goal）
- 変える: plugins/spec-autopilot/scripts/lineup.py:186（handoff_lines）
- 変える: plugins/spec-autopilot/scripts/light.py:34（goal）
- 変える: plugins/spec-autopilot/scripts/light.py:86（remember_parent）
- 変える: plugins/spec-autopilot/scripts/consent.py:51-65（phase_errors、refusals）
- 変える: plugins/spec-autopilot/scripts/preflight.py:12-45（check）
- 変える: plugins/spec-autopilot/scripts/advisor_approval.py:4（goal）
- 変える: plugins/spec-autopilot/scripts/state.py:1（goal）
- 変える: plugins/spec-autopilot/scripts/outside.py（全体）
- 変える: plugins/spec-autopilot/hooks/session_start.py:43-44（ADVISE）
- 変える: plugins/spec-autopilot/hooks/user_prompt.py（全体）
- 変える: .spec-autopilot/protected-paths:5（goal.py）
- 変える: plugins/spec-autopilot/README.md（全体）
- 変える: plugins/spec-autopilot/references/stages/prepare-a.md（全体）
- 変える: plugins/spec-autopilot/references/stages/b-agree.md（全体）
- 変える: plugins/spec-autopilot/references/stages/c-after-done.md（全体）
- 変える: plugins/spec-autopilot/references/stages/c-build.md（全体）
- 変える: plugins/spec-autopilot/references/advisor-rule.md（全体）
- 変える: plugins/spec-autopilot/references/after-pr.md（全体）
- 変える: plugins/spec-autopilot/references/playbooks/iac.md（全体）
- 変える: plugins/spec-autopilot/agents/fable-advisor.md（全体）
- 変える: plugins/spec-autopilot/agents/fable-advisor-high.md（全体）
- 変える: plugins/spec-autopilot/agents/fable-advisor-opus.md（全体）
- 変える: plugins/spec-autopilot/agents/opus-advisor.md（全体）
- 変える: plugins/spec-autopilot/tests/test_goal.py（全体）
- 変える: plugins/spec-autopilot/tests/test_goal_block.py（全体）
- 変える: plugins/spec-autopilot/tests/test_goal_carried_lows.py（全体）
- 変える: plugins/spec-autopilot/tests/test_goal_child.py（全体）
- 変える: plugins/spec-autopilot/tests/test_goal_command.py（全体）
- 変える: plugins/spec-autopilot/tests/test_goal_done.py（全体）
- 変える: plugins/spec-autopilot/tests/test_goal_parent.py（全体）
- 変える: plugins/spec-autopilot/tests/test_goal_satisfied.py（全体）
- 変える: plugins/spec-autopilot/tests/test_goal_stop.py（全体）
- 変える: plugins/spec-autopilot/tests/test_goals_record_407.py（全体）
- 変える: plugins/spec-autopilot/tests/test_handoff_memo.py（全体）
- 変える: plugins/spec-autopilot/tests/test_advisor_unverified.py（全体）
- 変える: plugins/spec-autopilot/tests/test_consent.py（全体）
- 変える: plugins/spec-autopilot/tests/test_question_shape.py（全体）
- 変える: plugins/spec-autopilot/tests/test_mask_state_paths.py（全体）
- 変える: plugins/spec-autopilot/tests/test_type_names_404.py（全体）
- 変える: plugins/spec-autopilot/tests/test_import_layers.py（全体）
- 変える: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py（全体）
- 変える: plugins/spec-autopilot/tests/autopilot_before.py（全体）
- 変える: plugins/spec-autopilot/tests/autopilot_r3_before.py（全体）
- 変える: plugins/spec-autopilot/tests/test_autopilot.py（全体）
- 変える: plugins/spec-autopilot/tests/test_autopilot_equivalence.py（全体）
- 変える: plugins/spec-autopilot/tests/test_autopilot_r3_equivalence.py（全体）
- 変える: plugins/spec-autopilot/tests/test_consent_adr.py（全体）
- 変える: plugins/spec-autopilot/tests/test_counter_evidence.py（全体）
- 変える: plugins/spec-autopilot/tests/test_load_state_object_413.py（全体）
- 変える: plugins/spec-autopilot/tests/test_nonobject_state_411.py（全体）
- 変える: plugins/spec-autopilot/tests/test_overnight.py（全体）
- 変える: plugins/spec-autopilot/tests/test_watch.py（全体）
- 変える: plugins/spec-autopilot/tests/test_lineup.py（全体）
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1489
- 呼び出し元: plugins/spec-autopilot/hooks/stop.py:475
- 別の実装: なし
- 手本: plugins/spec-autopilot/scripts/after.py:12（AFTER）
- 同じ入力: goal、goals.json、handoff.md
- 回帰テスト: `python3 -m pytest plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_consent.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_advisor_unverified.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_watch.py plugins/spec-autopilot/tests/test_question_shape.py plugins/spec-autopilot/tests/test_mask_state_paths.py plugins/spec-autopilot/tests/test_type_names_404.py plugins/spec-autopilot/tests/test_nonobject_state_411.py plugins/spec-autopilot/tests/test_autopilot_equivalence.py plugins/spec-autopilot/tests/test_autopilot_r3_equivalence.py plugins/spec-autopilot/tests/test_consent_adr.py plugins/spec-autopilot/tests/test_counter_evidence.py plugins/spec-autopilot/tests/test_load_state_object_413.py plugins/spec-autopilot/tests/test_light.py -q -n auto`

## 変えない挙動
- 依る spec の先端への載せ替えと待ち: plugins/spec-autopilot/tests/test_lineup.py
- 依る spec のある spec は --queue でしか承認できない門: test_goal.py にだけあるテストを plugins/spec-autopilot/tests/test_consent.py に移して守る
- 壁打ち中の spec の --by-advisor の最初の承認: plugins/spec-autopilot/tests/test_advisor_unverified.py の子でないテスト

## 前提
- 目的に届く: 子の仕組みにだけある約 5 件の種類の block と、目的の spec が作る依る spec の連鎖は出なくなる。まとめて承認で人が並べた依る spec の連鎖の block は残る
- 運用: 外した版を手元に入れるのは人で、ほかの repo で回っている目的の spec の子が終わってから `claude plugin update` を打つ
  - 人の発言: 「それで進めて」
- 普通のやり方: なし（この plugin 固有の仕組みの削除で、外に比べる先が無い）
- 過去: 目的の spec は 2026-11-26-goal-split で入り、goal-block-continue・goal-satisfied-elsewhere・goals-record-407 などで継ぎ足した（runs.jsonl の done の行と docs/specs のディレクトリ名で確かめた）
- 前提: 大きさで止める判定を外す one-spec-no-size-stop（#441）はマージ済みで、この spec はその後に着手する（人の発言「one-spec の PR がマージされたら進めて」）
  - コマンド: `git log --oneline origin/main -3` → Merge pull request #441 from yamaguchi-tk/claude/one-spec-no-size-stop
- 前提: 依る spec の仕組み（after.py・consent.py の after_errors）は goal を import しない
  - path: plugins/spec-autopilot/scripts/after.py:12（AFTER）
  - path: plugins/spec-autopilot/scripts/consent.py:44（after_errors）
  - コマンド: `grep -n "import goal" plugins/spec-autopilot/scripts/*.py plugins/spec-autopilot/hooks/*.py` → autopilot.py・lineup.py・light.py と、stop.py の関数の中
- 前提: 今は discovery の --queue --by-advisor は親 spec の行によらず goal.child_errors に入り、親 spec の行が無ければ断る。child の分岐を消すと advisor_gate_errors から human_errors に入り、人の返事を求めて断る
  - path: plugins/spec-autopilot/scripts/autopilot.py:1087-1092
  - path: plugins/spec-autopilot/scripts/goal.py:223-224
  - path: plugins/spec-autopilot/scripts/autopilot.py:1071-1073（advisor_gate_errors）

## 作り方
goal.py と goal 専用のテストを消し、呼んでいる箇所を外す。cmd_approve は child の分岐を消し、`--by-advisor` は常に advisor_gate_errors と advisor_approval.reply_errors を通す。stop.py は goal_demand と、goals.json・親の state.json を読む処理を消す。依る spec の仕組みには触らない。goal 専用のテストの補助関数を import するテストは、子のテストを消し、要る補助関数をそのファイルに移す。test_goal.py の依る spec の --queue の門のテストは test_consent.py に移す。差分は削除が大半で約 2,700 行になるので、stacked PR に分ける（1 本目: scripts・hooks・テスト、2 本目: 手順の文書・agents・README）。spec は 1 本のまま。2 本の PR は同じ run で続けてマージし、間で版数を上げない（1 本目だけが入った間、文書が消えた --goal を案内するため）。autopilot_before.py・autopilot_r3_before.py（前の版の写し）は、等価性のテストごと goal の項を外す。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | autopilot.py の lint・approve の parser から --goal を外し、goal.approve と preflight の goal を消す | 全部 |
| R2 | goal サブコマンドの parser・門・cmds の項を消す | 全部 |
| R3 | cmd_approve の child の分岐と remember_parent を消し、--by-advisor は advisor_gate_errors を常に通す | 全部 |
| R4 | stop.py の goal_demand と呼び出しを消す | 全部 |
| R5 | lineup.py と autopilot.py の status から goal.handoff_lines を外す | 全部 |
| R6 | after.py・lineup.py・consent.py の依る spec の部分に触らず、--queue の門のテストを test_consent.py に移して通す | 全部 |
| R7 | README・references・agents・session_start.py・user_prompt.py の目的の spec の文を消すか直す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の repo で spec を init し approve --goal と lint --goal を打つ | rc 2 で、state.json に goal が無い |
| R2 | 手元で実物 | autopilot.py goal <dir> を打つ | 未知のサブコマンドで rc 2 |
| R3 | 手元で実物 | 親 spec の行を書いた spec と書かない spec を、相談役の記録つきで approve --queue --by-advisor | どちらも同じ ERROR で断り、人の返事を求める |
| R4 | 手元で実物 | goals.json を置いたセッションで stop.py に payload を渡す | 目的の spec の求めを出さない |
| R5 | 手元で実物 | handoff.md のある spec で status を打つ | handoff の行が出ない |
| R6 | 手元で実物 | 依る spec の 2 本を一時の repo で --queue 承認し lineup.py next、依る spec のある spec を --queue なしで approve | 先端の上に着手し、--queue なしは断る |
| R7 | 手元で実物 | README・references・agents・hooks を --goal・親 spec・親の要件・目的の spec で grep | 手順として名指しする文が 0 件 |

- 目的の確かめ: マージ後（次の 5 本の run の blocks に、子を同じ worktree で回したずれと子のブランチでの承認し直しが出ないことを runs.jsonl で確かめる）

## 制約
- 予算: 240 分
- 大きさ: L
- playbook: refactor
- 想定する脅威: 事故（main が古い goal の記録に頼った手順を踏む）だけ。消した記録を読む攻撃は考えない

## モデル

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
