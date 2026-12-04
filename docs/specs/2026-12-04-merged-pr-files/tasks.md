# タスク

- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3, R4, R5, R6]
  - メモ: base で落ちることを確かめてから commit する
- [x] T2: 根本の原因を直す [R1, R2, R3, R4, R5, R6]
  - メモ: 否定された仮説から足したコードは戻す
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1]
  - メモ: 同じ種類の箇所は無い。ready_pr（overnight.py の ready の門）はマージ前に head が評価役の commit と同じかを見る別の判定で、rollback_error は spec のマージを戻した PR かを見る別の判定なので当てない
- [x] T4: この spec が変えたファイルを main_only でなく merge 以外の commit から引き、マージ・fetch の後の merged を受ける [R1]
  - メモ: 評価役の high（既存の repo でマージ・fetch の後に正しい PR を R1 で断る）。ADR の「実装で変えたこと」
- [x] T5: この spec が変えたファイルを引く git log に --first-parent を足し、取り込んだ既定のブランチの側の commit を数えない [R1]
  - メモ: 評価役の 2 巡目の high（取り込んだ x.js を変える別の spec の PR を R1 で断れない）
- [x] T6: この spec が変えたファイルを handoff で記録し、done の後の merged はその記録を読む（git log で引き直さない） [R1]
  - メモ: 前提: この spec が変えたファイルをマージの後に履歴から引き直せる → 崩れた（評価役の 1〜3 巡目: main_only はマージ後に spec 自身を外し、--no-merges は merge の第 2 親を辿り、--first-parent は rebase で載せた commit を辿る）
  - メモ: docs/adr/2026-12-04-merged-pr-files-at-handoff.md
- [x] T7: main を取り込んだ後の CI の落ちを直す: test_overnight_equivalence の handoff の期待値に files を足し、test_test_dir_iac の merged のテストを R1 の振る舞いに合わせる [R1, R4]
  - メモ: 落ちたのは、handoff が state に files を足した差（意図した差）と、#293 のテストが done の後に新しい code のファイルを足した head を unreviewed で記録すると期待している点（この spec では R1 で断る。非目標に書いた振る舞い）
