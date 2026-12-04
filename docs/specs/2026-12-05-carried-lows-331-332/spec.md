# PR #331・#332 で持ち越した low を直す

- ADR: docs/adr/2026-12-05-carried-lows-331-332.md

## 目的
PR #331（Issue #247 の low）と PR #332（Issue #245 の low）は、独立レビューの low・advisory を直さず、PR 本文の「やっていないこと」に残してマージした。人の発言「残りを対応して」を受けて、その 6 件を直す。直すと、goal の判定が読めない goal.at と同時の承認で食い違わなくなり、問いの種類の値の写しがずれたらテストが落ちるようになる。

## 要件
- R1: 親の goal.at が nan・inf の目的の spec で、子について相談役の否の記録があるとき、goal.remaining はその子を残る子に数えない（goal.child_errors と同じく、読めない at は 0 時から数える）。
- R2: goal --satisfied が親のロックを持っている間に approve --goal を打つとき、goal.record は、そのロックが外れるまで state.json を書かない（approve --goal が satisfied_elsewhere・done を上書きで消さない）。
- R3: goal.at が読めない親の子を approve --queue --by-advisor で承認するとき、goal.child_errors はその子の否を 0 時から全部数えて断り、goal が親を done にするとき、runs.jsonl の done の行の active_min は goal.at（読めなければ数えない）から数える。この 2 つを直接確かめるテストがある。
- R4: goal --satisfied の人の発言の門で読めた goal.at と、ロックの中の goal.at が違うとき、goal が出す ERROR は、門の後に変わった場合と門の時点で読めなかった場合のどちらにも当たる文にする。
- R5: return.md の人に戻る 1 通の段落は、「それ以外の迷い」の決め方を SessionStart の相談役の規則に任せ、「人に問わず」と言い切らない（規則は、反証ありで自走していないときは人に問う）。
- R6: hooks/stop.py の QUESTION_KINDS と、問いの種類の値を写した文書（return.md・commands/spec.md の問いの書き方の 7・hooks/session_start.py の相談役の規則）の値と順序が食い違うとき、テストが落ちる。

## 非目標
- Stop hook の問いの形の判定（question_demand）と、goal の通す・止めるの条件を変えること（R2 は書き込みの順だけを変える）
- 問いの種類の値の写しを減らすこと（PR #332 で人の返事を受けて足した）
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/goal.py:40-45（record）
- 変える: plugins/spec-autopilot/scripts/goal.py:276-294（remaining）
- 変える: plugins/spec-autopilot/scripts/goal.py:337-338（cmd）
- 変える: plugins/spec-autopilot/references/stages/return.md:24（全体）
- 変える: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py:117-126（test_asking_range_sentence_lives_only_in_asking_md_and_a2_and_return_point_to_it）
- 変える: plugins/spec-autopilot/tests/test_goal_satisfied.py:196-220（test_goal_satisfied_refuses_when_the_goal_at_differs_from_the_one_the_gate_used）
- 新規: plugins/spec-autopilot/tests/test_goal_carried_lows.py
- 呼び出し元: plugins/spec-autopilot/scripts/goal.py:127
  - メモ: approve --goal が record を呼ぶ
- 呼び出し元: plugins/spec-autopilot/hooks/stop.py:480
  - メモ: Stop hook が remaining を呼ぶ
- 別の実装: plugins/spec-autopilot/scripts/goal.py:208-238
  - メモ: child_errors。読めない at を 0 時から数える
- 手本: plugins/spec-autopilot/scripts/goal.py:311-325
  - メモ: cmd が spec のディレクトリに flock を掛ける
- 手本: plugins/spec-autopilot/tests/test_goal_child.py:54-66
  - メモ: 子の否で断るテスト
- 同じ入力: goal.at、active_min
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_goal.py plugins/spec-autopilot/tests/test_goal_child.py plugins/spec-autopilot/tests/test_goal_done.py plugins/spec-autopilot/tests/test_goal_satisfied.py plugins/spec-autopilot/tests/test_goal_stop.py plugins/spec-autopilot/tests/test_goal_carried_lows.py plugins/spec-autopilot/tests/test_question_shape.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py plugins/spec-autopilot/tests/test_context_budget.py -q -n auto

## 変えない挙動
- 目的として承認した親は discovery のまま goal の記録を持つ: plugins/spec-autopilot/tests/test_goal.py::test_approve_goal_records_the_goal_and_keeps_discovery_for_a_large_spec
- 親の目的の承認より前の否は、子の承認で数えない: plugins/spec-autopilot/tests/test_goal_child.py::test_child_is_not_refused_for_a_no_from_before_the_parent_was_approved_as_a_goal
- 門の at と goal.at が同じなら goal --satisfied は通る: plugins/spec-autopilot/tests/test_goal_satisfied.py::test_goal_satisfied_refuses_when_the_goal_at_differs_from_the_one_the_gate_used
- 問いの種類の 3 つの値は、それぞれ Stop hook が通す: plugins/spec-autopilot/tests/test_question_shape.py::test_stop_accepts_each_of_the_three_kinds
- 文書の字数が上限の中にある: plugins/spec-autopilot/tests/test_context_budget.py::test_every_document_is_within_its_limit

## 前提
- 目的に届く: 6 件とも PR 本文の「やっていないこと」に書いた中身をそのまま直す。R1・R2 は手で壊した state.json と、同時に打つ承認でだけ起きるので、実際の run で観測した失敗ではない
- 運用: なし（goal・approve --goal・Stop hook の中の直しで、人の手順は増えない）
- 普通のやり方: なし（この plugin の中の判定の食い違いと書き込みの順の直し）
- 過去: PR #331・#332 の本文の「やっていないこと」と独立レビューの持ち越しが、この 6 件の出どころ（`gh pr view 331 --json body`・`gh pr view 332 --json body` で読んだ）。Issue の番号は無い
- 前提: goal.remaining は goal.at を goal_at を通さずに読み、nan・inf をそのまま相談役の記録の時刻と比べる
  - path: plugins/spec-autopilot/scripts/goal.py:284（at の読み方）、plugins/spec-autopilot/scripts/advisor_approval.py:132（`start >= since` で比べる）
  - コマンド: `python3 -c "print(1.0 >= float('nan'), 1.0 >= float('inf'))"` → False False（どの記録も since より後にならず、否が数えられない）
- 前提: goal.child_errors は読めない at を 0 時から数える
  - path: plugins/spec-autopilot/scripts/goal.py:231
- 前提: goal.record はロックを取らずに state.json を読み直して書き、goal.cmd は spec のディレクトリに flock を掛けて読み・書きする
  - path: plugins/spec-autopilot/scripts/goal.py:40-45、plugins/spec-autopilot/scripts/goal.py:321-323
- 前提: 門の at（gate_at）は、門の時点で goal.at が読めなければ None になり、cmd はロックの中の goal.at と違えば「確かめた後に変わった」と出す
  - path: plugins/spec-autopilot/scripts/autopilot.py:1488-1490、plugins/spec-autopilot/scripts/goal.py:337-338
- 前提: return.md:24 は「それ以外の迷いは、人に問わず、SessionStart の相談役の規則で決める。」と書き、任せた先の advisor-rule.md は、反証ありで自走していないときは人に問うとする
  - path: plugins/spec-autopilot/references/stages/return.md:24、plugins/spec-autopilot/references/advisor-rule.md:9
- 前提: wiring のテストが return.md の「それ以外の迷いは、人に問わず、」までを部分一致で探す
  - path: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py:126
- 前提: 問いの種類の値は stop.py の QUESTION_KINDS にあり、return.md・commands/spec.md・session_start.py に写しがあって、突き合わせるテストは無い
  - path: plugins/spec-autopilot/hooks/stop.py:499、plugins/spec-autopilot/references/stages/return.md:24、plugins/spec-autopilot/commands/spec.md:37、plugins/spec-autopilot/hooks/session_start.py:53
  - コマンド: `grep -rn QUESTION_KINDS plugins/spec-autopilot/tests` → 0 件

## 作り方
goal.py は、remaining の at を goal_at(g) or 0.0 にそろえ、record を cmd と同じく spec のディレクトリの flock の中で読み・書きし、門の ERROR の文を 2 つの場合に当たる文にする。return.md は「人に問わず、」を外し、wiring のテストの探す文を合わせる。問いの種類は、stop.QUESTION_KINDS を読んで 3 つの文書の写しに同じ順で入っているかを見るテストを足す。child_errors と runlog の直接のテストも同じ新しいテストのファイルに置く。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | remaining の at を goal_at(g) or 0.0 にする | 全部 |
| R2 | record を spec のディレクトリの flock の中で読み・書きする | 全部 |
| R3 | 読めない at の親で子の否を数えるテストと、runs.jsonl の active_min を見るテストを足す | 全部 |
| R4 | 門の ERROR を「門で読んだ goal.at と、今の goal.at が違う」の形の文にする | 全部 |
| R5 | return.md の「人に問わず、」を外し、wiring のテストの探す文を合わせる | 全部 |
| R6 | QUESTION_KINDS と 3 つの文書の写しを突き合わせるテストを足す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | goal.at を nan・inf にした親と、否の記録のある子を作って goal.remaining を呼ぶ | base では子が残る子に入り、tip では入らない |
| R2 | 手元で実物 | 別のプロセスが spec のディレクトリの flock を持つ間に goal.record を呼ぶ | base ではすぐ書き、tip ではロックが外れるまで書かない |
| R3 | 手元で実物 | 足したテストを回す | 通る |
| R4 | 手元で実物 | gate_at を None・違う値にして goal.cmd を呼び、ERROR の文を読む | 2 つの場合のどちらにも当たる文が出て、断る |
| R5 | 手元で実物 | return.md の段落を読み、回帰テストを回す | 「人に問わず」が無く、字数が上限の中で、回帰テストが通る |
| R6 | 手元で実物 | 3 つの文書のどれかの値の順を入れ替えて足したテストを回す | 入れ替えると落ち、戻すと通る |

- 目的の確かめ: R1

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: bug-fix

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境:
- QA の書き込み先:
- デプロイの起動:
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: なし
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
