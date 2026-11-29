# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_said.py::test_writes_only_origin_human_prompts_verbatim_in_order_outside_the_repo::test_a_human_row_whose_message_is_not_a_dict_is_skipped_without_a_traceback::test_a_broken_line_with_origin_is_reported_with_its_count_and_the_rest_is_kept::test_prints_reason_and_rc0_for_a_transcript_without_origin_such_as_headless::test_prints_reason_and_rc0_without_a_file_when_there_is_no_prompt_record::test_prints_reason_and_rc0_when_the_transcript_cannot_be_read::test_sessions_with_the_same_spec_dir_name_write_different_files と cmd: 混ぜた transcript・記録なし・origin なし・壊れた行などで said.py を回し、全部 rc=0 で、発言は SPEC_AUTOPILOT_HOME/said/ の下にだけ書かれ、一時 repo は変わらなかった（evidence/R1.txt） |
| R2 | pass | cmd: 一時 repo で照合役を headless の claude で起動し、条件の無い spec では項目 13 が発言「チームの誰でも使えるようにしたい」を引いて ng、条件を足した spec では項目 13 に ng が無い（evidence/R2.txt。週の上限が戻った後に回した） |
| R3 | pass | cmd: 一時 repo で main 役の headless の claude に B の 3 を回させ、照合役の起動より前に said.py を実行し、起動の prompt に said.py の出力の行があった（evidence/R3.txt。週の上限が戻った後に回した） |
