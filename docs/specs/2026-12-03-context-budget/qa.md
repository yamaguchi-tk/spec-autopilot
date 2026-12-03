# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_context_budget.py::test_every_document_is_within_its_limit::test_over_limit_message_names_the_file_chars_and_limit と cmd: .autopilot-qa/check.py が tip f680045 を写し、写しの CLAUDE.md に 1 字足すと `CLAUDE.md: 4178 字 > 上限 4177 字` が出て落ち、戻すと通った（evidence/R1.txt） |
| R2 | pass | plugins/spec-autopilot/tests/test_context_budget.py::test_limits_json_and_targets_have_the_same_names::test_name_diff_names_both_a_new_file_and_a_stale_key と cmd: 写しで references/zz-qa.md を git add すると `上限が無い: plugins/spec-autopilot/references/zz-qa.md` が出て落ち、templates/tasks.md を git rm すると `今は無い: plugins/spec-autopilot/templates/tasks.md` が出て落ち、戻すと通った（evidence/R2.txt） |
| R3 | pass | plugins/spec-autopilot/tests/test_context_budget.py::test_every_document_is_within_its_limit::test_hook_text_is_counted_without_the_install_path と cmd: tip f680045 の counts() の 46 件と JSON の 46 件をキーごとに比べて違いは 0 件（evidence/R3.txt） |
| R4 | pass | cmd: python3 .autopilot-qa/check.py で CLAUDE.md の「## 原則」の節（tip f680045）を読む。期待: spec の R4 が名指す 4 項目と ADR の妥当性の結論 2 つがすべて入り、見出しを含めて 5 行以内。実際: 見出しと 4 行の計 5 行で、「必ず守らせる規則だけをコード（テスト・hook）にし、それも観測した失敗があるときだけ足す」を含め、6 項目とも入った（R4 missing: []、R4 pass、rc=0。evidence/R4.txt） |
