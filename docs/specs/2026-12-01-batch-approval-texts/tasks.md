# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3, R4]
  - メモ: base で落ちることを確かめてから commit する
  - メモ: R1 は、予算 30 分の spec 3 本のうち 1・2 本目を approve --queue で queued にしてから 3 本目に lint --queue を打つ形（夜の NOTE が出る）と、--queue の無い lint（出ない）を見る
  - メモ: R2 は、block した spec の満たすかを 全部 から 一部（…）に変えた形・変えない形・控えの無い state.json の 3 つで、approve --by-advisor と block・status の出力を見る
- [x] T2: 根本の原因を直す [R1, R2, R3, R4]
  - メモ: 否定された仮説から足したコードは戻す
  - メモ: 満たすかの列の比べ方は advisor_approval.py の新しい関数に置き、human_errors は変えない。autopilot.py が 1500 行を超えるなら、挙動を変えない別の commit で cmd_rework を rootcause.py に移す
- [ ] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R2, R3, R4]
