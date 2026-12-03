# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_context_budget.py::test_claude_md_opens_with_a_principles_section_of_at_most_five_lines と cmd: `python3 .autopilot-qa/check.py` で CLAUDE.md の「## 原則」を読んだ。1 行目に「改善案は、足す案より先に、止めても結果が変わらない仕組みを外す案を検討する」があり、節は見出しを含めて 5 行で、R1 pass を出した（evidence/R1.txt） |
| R2 | pass | plugins/spec-autopilot/tests/test_context_budget.py::test_every_document_is_within_its_limit と cmd: 回帰テストは 14 passed。.autopilot-qa/mut-R2-1.patch で CLAUDE.md に 1 字足すと「CLAUDE.md: 4216 字 > 上限 4215 字」で落ち、戻すと 14 passed に戻った。全量 `python3 -m pytest plugins/spec-autopilot/tests/ -q -n auto` は 3278 passed。check.py で上限 4215 が実際の字数 4215 と同じであることも確かめた（evidence/R2.txt） |
