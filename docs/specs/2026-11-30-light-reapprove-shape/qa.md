# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_light.py::test_light_block_reapproved_by_advisor_with_size_l_asks_the_human と cmd: .autopilot-qa/check.py で S→L と M→L（--queue 付き）の承認し直しが両方とも rc=1・ERROR に「人の返事」と大きさの文・phase=blocked になることを確かめた。変異 mut-R1-1（reapprove_errors を常に [] にする。base と同じ挙動）を当てると、このテストが assert (0 == 1) で落ちた |
| R2 | fail | tip の挙動は正しい（cmd: check.py で、M に未確認の前提を足して --queue を付けた場合と、S で QA の書き込み先を埋めて大きさだけ M にした場合が、どちらも rc=1・phase=blocked になった）。ただし --queue と QA の書き込み先の条件を守るテストが無い。--queue の新しい道を外す変異 mut-R2-1 も、承認し直しで QA の書き込み先の判定を外す変異 mut-R2-2 も、repo の R2 のテストで生き残った |
| R3 | pass | plugins/spec-autopilot/tests/test_light.py::test_light_approve_refuses_a_size_other_than_s_or_m・::test_m_approve_refuses_a_qa_write_target_and_shows_the_row・::test_m_approve_refuses_an_unconfirmed_premise_and_shows_the_row と cmd: 回帰テスト 263 本が通り、check.py で入口に L・XL・s と、M に 2 行がある spec と、S に QA の書き込み先がある spec を渡し、ERROR の文と通す・断るの結果が base と同じだった。形の判定は light_rules.py:91 の shape の 1 か所にある。変異 mut-R3-1 を当てると 2 本が落ちた |
