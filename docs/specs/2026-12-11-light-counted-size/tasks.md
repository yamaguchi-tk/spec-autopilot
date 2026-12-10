# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: R1〜R3 の再現を落ちるテストにして先に commit する（R1 は相談役 2 段の記録を作ってから） [R1, R2, R3]
  - メモ: base で落ちることを確かめてから commit する
- [x] T2: light_rules.size_errors と呼び出し元（light.py の cmd_approve・m_errors、autopilot.py の reply_needed・advisor_gate_errors から reapproval_errors）に、既存の repo では申告と数えた大きさの大きい方を渡す。数えられないときは L [R1, R2, R3]
- [x] T3: 同じ種類の箇所（申告の大きさだけで判定する門）を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R2, R3]
  - メモ: 結果: 申告の大きさだけで判定する門は light_rules.size_errors だけだった（light.py・reapproval_errors が共用）。overnight.prototype_ok は lint が discovery の申告 S を ERROR にするので当てない
  - メモ: 相談役の推奨。数える関数は light_rules に引数で渡し（例: size_errors(text, count=None)）、autopilot.py（1496 行）の行を増やさない。数えるのは軽量フローの run のときだけ（reapproval_errors の `if not s.get("light")` の後）で、status・block から呼ばれても例外を出さない。counted_size の影響範囲の ERROR も L に数える。light.py の docstring も直す。overnight.prototype_ok は lint が discovery の申告 S を ERROR にするので当てない
  - メモ: 前提: check（light_rules.errors）でも数えた大きさを見れば、承認の後の申告の書き換えを止められる → 崩れた（評価役 2 巡目・.autopilot-qa/check.py の R3。#441 の前 0db5b75c と base は、spec を変えず実装の差分が L に育った run の check を NOTE で通す。数えた大きさを check に入れると、spec の「夜に進める」の外の止まりが増える）
  - メモ: 前提: #441 の前に check が止めたのは、承認のハッシュに入っていた申告の行の書き換えだけ → 成り立つ（評価役 1 巡目の X1、0db5b75c は spec.md の変更の ERROR）。check では申告の行（size_of）だけを見る
