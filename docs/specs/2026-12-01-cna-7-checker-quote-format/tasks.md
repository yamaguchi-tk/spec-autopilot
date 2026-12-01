# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1]
  - メモ: base で落ちることを確かめてから commit する。文書に語があるかだけを assert するテストは書かない（CLAUDE.md）。書くなら、検証役の定義の出力の例の行を、cna-4 のコード（advisor_approval.py の除外）が読めることを突き合わせる形にする
- [x] T2: 根本の原因を直す [R1]
  - メモ: 否定された仮説から足したコードは戻す。作り方 1〜3（advice-checker.md と advice-checker-fable.md を同じ文で直し、README.md:87 を cna-3 の後の今の文に合わせて直す）
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1]
  - メモ: 洗い出し: `grep -rnE '確かめられない|advice-checker|反証なし|主張ごとの結果' plugins README.md CLAUDE.md`（tests を除く）。検証役の出力の形を書く本体は agents/advice-checker.md と advice-checker-fable.md の 2 本だけで、T2 で同じ文を足した。ほかの定義に写しは無い（`主張ごとの結果` は agents 2 本とテストにだけある）
  - メモ: 当てない: commands/autopilot.md:159・171・172 は、cna-4 が確かめられないの数から前提の引いた主張を除く文に直し済みで、`（spec の未確認: <前提の原文>）` の形も T2 の定義と同じ
  - メモ: 当てない: README.md:20 と scripts/light.py の docstring（軽量フローの M の `確かめられない 0`）は、M は未確認の前提があれば入口で人に戻り、除く主張が無いので今のまま（作り方 3 の書き分け）
  - メモ: 当てない: hooks/session_start.py の ADVISE と references/advisor-rule.md（9・21・25 行目）は兄弟 cna-5 が直す。hooks/stop.py:480・scripts/outside.py:68 は検証役の名前だけを指し、判定の数を書かないので直さない
