# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3]
  - メモ: base で落ちることを確かめてから commit する
  - メモ: 直しは文書（commands/autopilot.md・評価役の定義 3 本）だけ。文書に語や文があるかだけを assert するテストは書かない（repo の CLAUDE.md）。自動テストにできる再現が無ければ、再現の手順（一時の repo で壊れた patch に git apply を当てると印が残る形など）をメモに残し、テストは足さずに T1 を閉じる
  - メモ(T1 の結果): 自動テストは足さない。変異の印を作る・読むコードは scripts・hooks に無く（`grep -rn '\.applied\|mut-R' plugins/` は agents 3 本と commands/autopilot.md の文書だけに当たる）、直す先は文書の手順だけなので、落ちるテストにできる再現が無い（文書の語を assert するテストは書かない、CLAUDE.md）
  - メモ(再現の手順): R2・R3 は、一時の repo で見出しの行数が本文と合わない patch（`@@ -1,5 +1,4 @@` で本文が 4 行）を作り、`git apply --check`・`git apply`・`git apply -R` を回すと 3 つとも corrupt patch で rc=128（spec の前提の節で確かめ済み）。評価役の今の手順は印を `git apply` の前に書くので、この patch で印が残り、C の 3 が block する。R1 は、done の後の main の問いの次に人が「推奨で」と返す場面で、今の C の 6 が一律に相づちとして扱う
- [x] T2: 根本の原因を直す [R1, R2, R3]
  - メモ: 否定された仮説から足したコードは戻す
  - メモ: 評価役の定義 3 本の本文は同じに保つ（tests/test_ladder.py が段の本文の一致を見る）。frontmatter と出力の節は変えない
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R2, R3]
  - メモ(T3 の結果): 洗い出した範囲は plugins・README・docs の全文（grep で `.applied`・`mut-R`・`git apply`・変異・相づち・推奨で・done の後）。変異の印を書くのは評価役 3 本だけで、3 本とも T2 で同じ直しを当て済み（test_ladder が本文の一致を見る）。印を読むのは C の 3 だけ。done の後の返事の扱いは C の 6 と「done の後に直しを頼まれたとき」だけで、直し済み。ほかは当てない: scripts/out.py の AFTER_DONE は「wait を使わずにそのまま聞く」だけで推奨つきの問いと矛盾しない。commands/spec.md の「任せると言われたら推奨で決める」と fable-advisor 系 3 本の「推奨で進める」は done の後の返事ではない。回帰テスト 58 件通過
