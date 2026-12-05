# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: changed_files に、origin が無い repo と、origin/HEAD がこの spec のブランチを指し spec の commit を含む repo の RuntimeError を足す [R1, R2]
  - メモ: 前提: この spec の実装役の commit が origin/HEAD に入るのは、見分けられない形のときだけ → 崩れた（spec の PR を merge commit でマージした後の後続の PR では、前の dispatch の tip が正しく入る。評価役の 3 巡目の test_qa_round3.py の merge-tip）。作り直し: マージを記録した head の祖先の tip は除く（docs/adr/2026-12-05-merged-nongoals-r1.md）
  - メモ: 前提: 起点から HEAD までの first-parent の線の commit は spec の commit だけ → 崩れた（早送り・rebase で取り込むと origin/main の commit も線に乗る。評価役の 2 巡目の再現 test_R1_main_fast_forwarded_to_origin_main_then_committed・test_R1_main_rebased_onto_origin_main）
  - メモ: 前提: ブランチの名前の一致で spec のブランチが既定になった形を見分けられる → 崩れた（既定と同じ名前のブランチが既定を取り込んだ形と同じになり、別の名前で push した形は漏れる。1 巡目の評価役）
  - メモ: 前提: state.json の dispatch の base から handoff の tip までの commit は実装役の commit → 成り立つ（overnight.py の open_dispatch_errors が base..HEAD の commit の増えを実装役の commit として数える）。名前で比べず、この commit が origin/HEAD に入っているかで止める
  - メモ: 前提: dispatch の base から tip までの first-parent の commit のどれかが origin/HEAD に入っているかで見分けられる → 崩れた（実装役の commit の後に git pull --rebase すると、取り込んだ origin/main の commit が base の直後に乗る）。dispatch ごとの最後の commit（閉じた handoff の tip、開いていれば HEAD）が origin/HEAD に入っているかで止める
  - メモ: base が None の dispatch は commit があるものとして tip を見る（止める側）。tip が base と同じ dispatch は commit が無いので見ない
  - メモ: R1 は今のブランチの名前とも upstream とも比べない（origin/main から切ったブランチは origin/main を追うので、upstream を比べると、起点の無い repo で既定のブランチを取り込んだ形が止まる）
- [x] T2: handoff の行に main_head を残し、merged が main_head の欄の無い古い記録を断る。test_overnight_equivalence の期待値を作り直す [R3]
