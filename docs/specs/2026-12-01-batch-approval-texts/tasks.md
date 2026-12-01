# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3, R4]
  - メモ: base で落ちることを確かめてから commit する
  - メモ: R1 は、予算 30 分の spec 3 本のうち 1・2 本目を approve --queue で queued にしてから 3 本目に lint --queue を打つ形（夜の NOTE が出る）と、--queue の無い lint（出ない）を見る
  - メモ: R2 は、block した spec の満たすかを 全部 から 一部（…）に変えた形・変えない形・控えの無い state.json の 3 つで、approve --by-advisor と block・status の出力を見る
- [x] T2: 根本の原因を直す [R1, R2, R3, R4]
  - メモ: 否定された仮説から足したコードは戻す
  - メモ: 満たすかの列の比べ方は advisor_approval.py の新しい関数に置き、human_errors は変えない。autopilot.py が 1500 行を超えるなら、挙動を変えない別の commit で cmd_rework を rootcause.py に移す
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R2, R3, R4]
  - メモ: 直した: 満たすかの列の動きを足す文の写し（advisor_approval.py の docstring・hooks/user_prompt.py の docstring・README.md の例外の段・commands/autopilot.md の承認し直しの 3 か所）と、rework の案内の節名の写し（references/dead-end.md の 3）
  - メモ: 当てない: lint の `--queue` は B の 3 と「まとめて承認する」の行が T2 で付いた。合意し直しの行・commands/spec.md の壁打ちの道は 1 本ずつの lint で、前に並ぶ spec が無い。goal.py の子の承認は cmd_approve を通り、fulfil を控える。ladder の「作り方を変える」の文は dead-end.md を指すだけで、節を直す指示ではない
- [ ] T4: 評価役の high を直す（reply_needed が承認の門と同じく reapproval_errors も見る） [R2]
  - メモ: 軽量フローの spec を block の後に大きさ L に直したとき、status・block が approve --by-advisor を案内しないこと。評価役の .autopilot-qa/test_qa.py の test_R2x_status_of_a_light_spec_edited_to_L_does_not_offer_the_advisor_reapproval を手本に、repo のテストに足す
  - メモ: autopilot.py は 1500 行で余裕が 0。行が増えるなら、挙動を変えない別の commit で先に関数を下の層に移す
