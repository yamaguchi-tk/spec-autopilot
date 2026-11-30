# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | cmd: base（334fc2d）では `git grep -n "人が一度承認した\|人が承認した spec\|人が（一度）承認" 334fc2d -- plugins/spec-autopilot/` が 3 件（fable-advisor.md:85・fable-advisor-high.md:72・fable-advisor-opus.md:72）、tip では同じ grep が 0 件（exit=1）。3 つの定義の `承認:` の行は各 1 本で、どれも「承認を記録した spec〔人の承認の無い軽量フローの spec を含む〕の block の後」を含む（evidence/R1.txt） |
| R2 | pass | cmd: 3 つの定義のそれぞれで、承認し直しの可の条件に「最後の承認で記録した要件・自走の範囲の中で（軽量フローの spec では、依頼の原文〔Issue か依頼文〕を広げも狭めもせず）、人の決めたこと（上の 0）と食い違わず、取り消しにくい操作を含まないときだけ」が 1 本ずつある。「人がすでに承認した」は 3 つとも 0 件（evidence/R2.txt） |
| R3 | pass | plugins/spec-autopilot/tests/test_ladder.py::test_every_advisor_rung_has_an_agent_with_the_declared_model_effort_and_the_same_body_as_its_default・plugins/spec-autopilot/tests/test_advisor_approval.py::test_fable_advisor_definition_names_the_approval_lines_the_code_reads・plugins/spec-autopilot/tests/test_light.py::test_light_block_reapproved_by_advisor_keeps_the_light_mark と cmd: 回帰テスト（test_ladder・test_advisor_approval・test_light）は base・tip とも 183 passed。3 つの本文（frontmatter の後）が同じで、`承認: 可`・`承認: 否` の形が残る（evidence/R3.txt） |
