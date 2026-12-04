# タスク

- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3]
  - メモ: base で落ちることを確かめてから commit する
- [x] T2: 根本の原因を直す [R1, R2, R3]
  - メモ: 否定された仮説から足したコードは戻す。c-build.md の review の拒む条件の文に、確かめ直しの巡を足す
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R3]
  - メモ: handoffs を読む 4 か所を洗った。agent_gate の評価役は review_gate が正本で同じ直しが当たる。overnight.py:502（dispatch を閉じる handoff）・agent_gate の実装役の判定・overnight.py:640（done の後の merged）は spec の非目標か R3 の「実装役の判定は変えない」なので当てない
