# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->

- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3]
  - メモ: base で落ちることを確かめてから commit する。組み直した列（評価役の sha が HEAD の祖先でない）で check --stage pr のほかの門（handoff の閉じ方など）が通るか、done の後の merged で runlog.record_after_done が範囲マージ以上の spec でも書けるか、後の PR がテスト・文書だけの stack で前の PR のマージの記録だけで done が通るか、後の PR の CI の記録が base を付け替える前に取れるかも、テストで先に測る。前の PR の code のファイルを後の commit が変えた列で ready が断る落ちるテストも足す。1 本の筋のテスト（前の PR の await ci → ready --pr 1 → merged --pr 1 → ready --pr 2 → merged --pr 2 → done）も足す
- [x] T2: 根本の原因を直す [R1, R2, R3]
  - メモ: 否定された仮説から足したコードは戻す
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R2]
- [x] T4: after-pr.md の 2 と c-build.md の C の 5 に stacked PR の順のマージと前のブランチの切り方を書く [R4]
  - メモ: c-build.md の「main が spec の外に書いてよいのはこの戻しの commit だけ」と組み直しの食い違いを同じ行でそろえる。範囲が「マージ・デプロイ・QA まで」では「3（デプロイ）へ進むのは最後の PR の merged の後」と書き分ける。after-pr.md の上限 7189 字を超えたら理由を PR 本文に書く
  - メモ: 評価役 1 巡目の high（R3）: 承認の待ち（await --kind review）が上限を過ぎてマージを積んだ経路（exempt_kinds が merge を免除する経路）でも、done の後の merged を受けるよう parked_merge を直す
  - メモ: check が大きさ L で stacked PR を求めた。手元の plugin（0.1.53）の ready はこの直しを持たず、前の PR の head が評価役の見た HEAD とコードで違うと断る（Issue #445 そのもの）。そこで塊を「コードと文書（scripts・references・context-budget.json）」と「テスト（test_stacked_merge.py）と spec の記録」に分け、1 本目の head が最後のレビューとテストだけ違う列にした（0.1.53 の ready・check の stacked の判定で通る）。R1 と R3 で分ける案は、0.1.53 の ready が 1 本目を断り、done の後の merged も断る（#445 の形）ので退けた。組み直しで TDD の commit の順（テストが先）は消えるので、元の commit（ee591bae〜99137075）を PR 本文に書く
