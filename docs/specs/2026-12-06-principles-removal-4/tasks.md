# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->

- [x] T1: references/principles/no-waiting.md を消し、c-build.md の 5 行目の先頭の 1 文（「原則の `references/principles/no-waiting.md` に従う。」）だけを消し、transcript.py の done_usage の docstring からパスを外し、context-budget.json の no-waiting.md のキーを外し、wiring の no-waiting のテストを消し、spec_command のテストの集める先から references/principles を外して名前・docstring・メッセージを合わせる [R1]
  - メモ: c-build.md:5 の差分は先頭の 1 文だけにする（文の残りは変えない）。wiring のテストを消して `_ref` が使われなくなるなら同じ commit で消す（相談役の申し送り）
- [ ] T2: CLAUDE.md の 7 行目の末尾に「main に毎回効かせる規則は、いつ当てるかと一緒に hook の本文か skill・agent の説明文に置き、md の中の「読む」の指示の先にだけ置かない」を、13 行目の末尾に「観測した失敗から検査（テスト・lint・hook）を足すときは、その失敗の実例（記録から再現した入力）で直す前に落ちることを確かめ、PR 本文に実例の出どころを書く」を足し、context-budget.json の CLAUDE.md の上限を足した後の字数に上げる [R2, R3]
  - メモ: 行は増やさない（原則の節は見出しを含め 5 行以内のテストがある）
