# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2]
  - メモ: base で落ちることを確かめてから commit する
- [x] T2: 根本の原因を直す [R1, R2, R3]
  - メモ: 否定された仮説から足したコードは戻す
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R2]
  - メモ: 入口がほかに断る形は 3 つで、当て直さない。デプロイ・ロールバックのコマンドは承認の後も check が当て直す（light_rules.errors → command_errors(after_approve=True)）。保護 path も check が当て直す（light_rules.hits）。依る spec は spec の非目標
- [x] T4: 評価役の指摘を直す。R2 の新しい判定だけが止めるテストを 2 本足し、block の後の案内（autopilot.py の block と status）を承認し直しの判定にそろえる [R1, R2]
  - メモ: テスト 1 本目は、相談役 2 本で通した M の軽量フローを block し、自走の範囲を変えずに「## 前提」へ `  - 未確認:` を足して `approve --queue --by-advisor` を打つ。2 本目は、S で `- QA の書き込み先:` を埋めて軽量フローで承認し、block の後に大きさだけ M にして `approve --by-advisor` を打つ。どちらも rc=1・出力に「人の返事」と判定の文・phase=blocked を期待する。評価役の変異 mut-R2-1（--queue のとき reapprove_errors を外す）・mut-R2-2（承認し直しで QA の書き込み先の判定を外す）で落ちること
  - メモ: 案内は autopilot.py の block の出力（1153 付近）と status（1226 付近）で、human_errors だけを見て承認し直しを勧めている。reapprove_errors も見て、外れたら「人の返事を待つ」側を出す。軽量フローの S を block して大きさを L にした後の status で確かめる
