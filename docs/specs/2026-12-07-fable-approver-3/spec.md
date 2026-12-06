# 要件を緩める承認し直しも相談役 2 段で通し、朝の報告に承認を並べる

- ADR: docs/adr/2026-12-07-fable-approver-3.md

## 目的
人の発言:「当初の計画からの変更もFableの意見が合理的で問題なければ進めてよい」「HITLの時間の待ちがもったいない」「広げて進める」。

親の spec（docs/specs/2026-12-06-fable-approver）の R3・R5 を受け持つ。今は、block の後の承認し直しで「## 要件と作り方」の満たすかが `全部` から `一部` に動くと、相談役 2 段が可を返しても人の返事を待つ（advisor_approval.fulfil_errors）。朝の報告は最後の承認の承認者だけを出し、前の承認と承認の要約を出さない。できあがったら、要件を緩める承認し直しで approve の門が人の返事を求めなくなり、相談役 2 段の記録で通せるようになる。人は朝の報告と PR 本文で、だれがどの順に何を承認したかを後から読み、覆せる。

## 要件
- R1: block の後の `approve --by-advisor` で、「## 要件と作り方」の満たすかが最後の承認のときの `全部` から `一部` に動いた spec（新しく `一部` で足した要件を含む）と、満たすかの列の控えが無い（この版より前に承認した）spec も、ほかの条件が今と同じなら相談役 2 段の記録で承認する。`## 自走の範囲` の節が最後の承認のときと違うとき、high のあった巡が上限に届いたとき、軽量フローの大きさの条件に当たるときは、今までどおり人の返事が要る ERROR にする。`block` と `status` の案内も、同じ条件で `--by-advisor` の承認し直しを示す。
- R2: `overnight.py report` と `autopilot.py done` が出す朝の報告は、承認の前は今のまま承認者の行を出さず、承認の後は、その spec の承認を古い順に 1 行ずつ、`承認者: <人・相談役（人は承認していない）・軽量フロー（人の承認なし）>（<承認の要約>）` の形で、見出しのすぐ後に並べる。承認の要約は承認のときに `--by` か `--source` で渡した文で、同じ承認を 2 行にしない。`autopilot.py status` の承認者の行は今のまま変えない。
- R3: /autopilot の C の 5（references/stages/c-build.md）は、PR 本文に `NIGHT report <dir>` の承認者の行を写すと書く。

## 非目標
- `## 自走の範囲` の節を変える承認し直し・high の巡の上限の後の承認し直し・軽量フローの大きさの条件を相談役に任せること
- 段の文書（return.md・prepare-a.md・b-agree.md など）・SessionStart の規則の文・README・hooks/user_prompt.py の docstring の承認し直しの説明（満たすかの条件）を直すこと（親の R4。後の子 2026-12-07-fable-approver-4 が受け持つ。user_prompt.py の docstring は子 2 も直すので、子 2 の後に直す）
- fable-advisor の `承認:` の項を変えること（子 2 の 2026-12-07-fable-approver-2 が受け持つ）
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/advisor_approval.py:41-71（fulfil_of、record_approval、fulfil_errors）
  - メモ: R1。fulfil_errors と、それだけが読む fulfil の控え（fulfil_of）を外す。4-6 行のモジュールの docstring の満たすかの説明も直す（子 2 も同じ docstring を直すので、後にマージする側が取り込む）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1080-1088（reply_needed、advisor_gate_errors）
  - メモ: R1。fulfil_errors を呼ばない。autopilot.py は 1507 行で目安の 1500 行を超えているので、行を増やさない
- 変える: plugins/spec-autopilot/scripts/light.py（全体）
  - メモ: R1。9 行の docstring の fulfil の説明だけ
- 変える: plugins/spec-autopilot/scripts/morning.py:54-62（_head_lines）
  - メモ: R2。state.py の approver_line と APPROVER は status が使うので変えない
- 変える: plugins/spec-autopilot/references/stages/c-build.md（全体）
  - メモ: R3。22 行の C の 5 だけ。字数の上限（context-budget.json）の中に収める
- 変える: plugins/spec-autopilot/tests/test_advisor_approval.py（全体）
  - メモ: 590-650 行の満たすかの列のテストを R1 の期待に直す
- 変える: plugins/spec-autopilot/tests/test_light.py（全体）
  - メモ: 141-151 行の満たすかの列のテストを R1 の期待に直す
- 変える: plugins/spec-autopilot/tests/test_overnight.py（全体）
  - メモ: 840-851 行の承認者の行のテストを R2 の期待に直す
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1112
- 呼び出し元: plugins/spec-autopilot/scripts/light.py:85
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1190
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1265
- 呼び出し元: plugins/spec-autopilot/scripts/morning.py:160
- 手本: plugins/spec-autopilot/scripts/state.py:12-18（approver_line）
- 同じ入力: fulfil、approved_by、history
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_advisor_unverified.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_goal_child.py plugins/spec-autopilot/tests/test_mask_state_paths.py plugins/spec-autopilot/tests/test_autopilot_r3_equivalence.py plugins/spec-autopilot/tests/test_context_budget.py -q -n auto

## 変えない挙動
- 範囲の節を変えた承認し直しは人の返事が要る: plugins/spec-autopilot/tests/test_light.py::test_light_block_with_a_changed_scope_section_asks_the_human
- 満たすかが動かない承認し直しは相談役で通る: plugins/spec-autopilot/tests/test_advisor_approval.py::test_approve_by_advisor_accepts_a_fulfil_column_that_did_not_move_to_partial
- 承認の前の朝の報告に承認者の行が無い: plugins/spec-autopilot/tests/test_overnight.py::test_the_morning_report_has_no_approver_line_before_approval
- status の承認者の行: plugins/spec-autopilot/tests/test_autopilot.py
- 文書の字数の上限: plugins/spec-autopilot/tests/test_context_budget.py

## 前提
- 目的に届く: 計画の変更のうち、要件を緩める承認し直しの待ちが無くなる。範囲の節の変更・巡の上限・軽量フローの大きさの条件と、相談役 2 段の否・反証ありは今までどおり人を待つ。段の文書が人に示すよう書いている間は、main が文書に従って人に示すこともあるので、後の子 2026-12-07-fable-approver-4（親の R4。return.md:26 と hooks/user_prompt.py:17 の満たすかの条件の文を直す）が文書を直すまで待ちは残りうる
- 運用: 人は朝の報告と PR 本文の承認者の行で、相談役が承認した承認し直しを後から読み、覆すときはマージ前なら PR にコメントし、マージ後なら revert か直しの依頼を出す
  - 人の発言: 「当初の計画からの変更もFableの意見が合理的で問題なければ進めてよい」
- 普通のやり方: この repo の承認し直しの門（範囲の節と巡の上限を人に残し、ほかを相談役 2 段で通す）に沿う。出典は plugins/spec-autopilot/scripts/autopilot.py:1063-1075 と docs/adr/2026-11-26-advisor-reapproval.md
- 過去: 親の spec（docs/specs/2026-12-06-fable-approver、人が 2026-12-06 に承認）の R3・R5 と、その ADR（docs/adr/2026-12-06-fable-approver.md）の Decision。Issue の番号の名指しは無い
- 前提: 満たすかが `全部` から `一部` に動いた承認し直しと、満たすかの列の控えの無い承認し直しは人の返事を求める
  - path: plugins/spec-autopilot/scripts/advisor_approval.py:64-71、plugins/spec-autopilot/scripts/autopilot.py:1080-1088
- 前提: fulfil の控えを読むのは fulfil_errors だけ
  - コマンド: `grep -rn "fulfil" plugins/spec-autopilot/scripts` → advisor_approval.py の docstring（6 行）と fulfil_of・record_approval・fulfil_errors、autopilot.py:1082・1087 の fulfil_errors の呼び出し、light.py:9 の docstring だけ
- 前提: 朝の報告は最後の承認の承認者だけを、要約なしで出す
  - path: plugins/spec-autopilot/scripts/morning.py:54-62、plugins/spec-autopilot/scripts/state.py:12-18
- 前提: 承認し直しのとき、前の承認の approved_by と phase は history に残る
  - path: plugins/spec-autopilot/scripts/building.py:58-60
- 前提: c-build.md の字数は上限 11967 に対して 11915
  - コマンド: `python3 -c "print(len(open('plugins/spec-autopilot/references/stages/c-build.md',encoding='utf-8').read()))"` → 11915

## 作り方
advisor_approval.fulfil_errors と fulfil_of を外し、record_approval は scope_sha256 と excused_unverified だけを置き、state.json の fulfil を書かない。autopilot.py の reply_needed と advisor_gate_errors から fulfil_errors の呼び出しを外す（行は減る）。morning.py に、state.json の history（approved_by が文字列の行）と今の approved_by を古い順に読み、state.APPROVER の印で承認者を分け、approved_by から印（相談役・軽量フローの頭の文）を除いた文を要約として添えた行を返す関数を置き、_head_lines の承認者の行をそれに替える。c-build.md の C の 5 の本文に書くものの並びに、承認者の行を足す。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | fulfil_errors と fulfil の控えを外し、reply_needed と advisor_gate_errors から呼ばない | 全部 |
| R2 | morning.py が history と今の approved_by を古い順に並べ、印で承認者を分けて要約を添える | 全部 |
| R3 | c-build.md の C の 5 に、承認者の行を PR 本文に写す文を足す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の repo で承認した spec を block し、満たすかを `一部` に直して相談役 2 段の記録を置き approve --by-advisor を打つテスト。範囲の節を変えた spec と、控えを消した spec も。block と status の出力も見る | 満たすかを動かした spec と控えの無い spec は承認され、範囲の節を変えた spec は人の返事が要る ERROR。block と status は前者に --by-advisor を示す |
| R2 | 手元で実物 | 人の承認の後に block して相談役で承認し直した spec に overnight.py report を打つテスト。承認の前と、承認 1 回の spec も | 承認し直しの spec は見出しの後に `承認者: 人（…）`・`承認者: 相談役（人は承認していない）（…）` の 2 行が順に並ぶ。承認 1 回は 1 行、承認の前は 0 行 |
| R3 | 手元で実物 | c-build.md の差分を読み、test_context_budget.py を回す | C の 5 に承認者の行を写す文があり、字数の上限を超えない |

- 目的の確かめ: R1

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: feature
- 親 spec: 2026-12-06-fable-approver
- 親の要件: R3、R5
- 想定する脅威: 事故（相談役 2 段が、要件を緩めて目的に届かなくなる承認し直しを人に見せずに通す）。人は朝の報告と PR 本文の承認者の行で後から気づく。transcript や state.json の偽造は防がない

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境:
- QA の書き込み先:
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
