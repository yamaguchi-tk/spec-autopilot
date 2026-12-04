# タスク

- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3, R4, R5, R6]
  - メモ: base で落ちることを確かめてから commit する
- [x] T2: 根本の原因を直す [R1, R2, R3, R4, R5, R6]
  - メモ: 否定された仮説から足したコードは戻す
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1]
  - メモ: 同じ種類の箇所は無い。ready_pr（overnight.py の ready の門）はマージ前に head が評価役の commit と同じかを見る別の判定で、rollback_error は spec のマージを戻した PR かを見る別の判定なので当てない
- [x] T4: この spec が変えたファイルを main_only でなく merge 以外の commit から引き、マージ・fetch の後の merged を受ける [R1]
  - メモ: 評価役の high（既存の repo でマージ・fetch の後に正しい PR を R1 で断る）。ADR の「実装で変えたこと」
- [ ] T5: この spec が変えたファイルを引く git log に --first-parent を足し、取り込んだ既定のブランチの側の commit を数えない [R1]
  - メモ: 評価役の 2 巡目の high（取り込んだ x.js を変える別の spec の PR を R1 で断れない）
