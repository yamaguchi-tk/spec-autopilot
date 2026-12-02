# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
<!-- メモ（相談役の指摘）: (1) R1 の「だけを持ち」は frontmatter・`# /autopilot`・`依頼: $ARGUMENTS`（今の autopilot.md:1-8）も残す側に数える。(2) phase の表の行き先は hr-8-status の R1 と同じ対応にする（discovery は要件の行の有無で prepare-a か b-agree、queued・building は c-build〔light なら light〕、wait・blocked は return、done は c-after-done）。(3) 原則の索引への 1 行に「どの段でも読む」旨を書く -->
- [x] T1: 振り分け役の今の行数とバイト数と、動かす文・直す名指しの場所を記録する [R1, R2, R4]
  - メモ: 測定（base 4d5d582、plugins/spec-autopilot/）: `wc -l -c commands/autopilot.md` → 49 行・2621 バイト（150 行・16,000 バイト以下の基準に入っている）
  - メモ: 場所: 「人に問う・示す文は、done より前のどの段でも `commands/spec.md` の「問いの書き方」を読んで従う。」は commands/autopilot.md:21。iac.md:10 は「（`commands/autopilot.md` の C の安全規則）」で名指しする
  - メモ: 前提との差: 前提の「頭は 1〜22 行」は合う。振り分け役は前の子が段の節を見出しと読む行だけにした後の値
- [x] T2: 振り分け役に phase（discovery・queued・building・wait・blocked・done）と軽量フローごとの次に読む段のファイルの表と、原則の索引への 1 行を書き、21 行の文を references/principles/asking.md へ中身を変えずに動かす。references/principles/index.md と rules-as-code.md を作り、iac.md:10 の名指しを references/stages/c-build.md に直し、親の対応表に行を書く [R1, R2, R3, R4]
  - メモ: 相談役の指摘の 3 点に従う。(1) frontmatter・`# /autopilot`・`依頼: $ARGUMENTS` も残す側に数える。(2) phase の表の行き先は、discovery は要件の行の有無で prepare-a.md か b-agree.md、queued・building は c-build.md（light なら light.md）、wait・blocked は return.md、done は c-after-done.md。(3) 原則の索引への 1 行に「どの段でも読む」旨を書く。rules-as-code.md は plugin の中だけで読める 1〜2 文と、map.md は repo で手順書を直す人向けと明記したパスにする。既存のテストを書き換えて通さない
- [x] T3: 変えた後の値を測り、stages と principles のどのファイルも振り分け役か索引から名指しされるかを数えて記録する [R1, R4]
  - メモ: 測定（base e62e700、plugins/spec-autopilot/）: `wc -l -c commands/autopilot.md` → 60 行・3231 バイト（前 49 行・2621 バイト。phase の表と索引の 1 行が増え、21 行の文が抜けた）。150 行・16,000 バイト以下を満たす
  - メモ: references/stages/*.md と references/principles/*.md の 9 本のファイル名ごとに、commands/autopilot.md か references/principles/index.md に名前があるかを `grep -q -F` で見て、名指しされないファイルは 0 件
  - メモ: `grep -c '人に問う・示す文は'` → commands/autopilot.md 0 件、references/principles/asking.md 1 件
  - メモ: 実装役の報告: 対応表の hr-6b の節は「## hr-6 T2:」の節の前に置いた。test_spec_autopilot_wiring.py の hr-6 の対応表のテストが、hr-6 の見出しから末尾までの行を数えるため。後の子が末尾に節を足すと同じテストが落ちる
