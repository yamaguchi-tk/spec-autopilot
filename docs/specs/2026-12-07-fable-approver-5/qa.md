# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_advisor_approval.py::test_approve_by_advisor_leaves_a_discovery_spec_with_a_human_only_row_to_the_human と cmd: 一時の repo で B の 4 の `CLI approve <dir> --by "<要約>" --by-advisor` を 2 段の記録の後に打つと rc=0・phase=building。直せない ng を足した prompt の記録でも通った。QA の書き込み先のある spec・反証ありの記録・opus-advisor が 1 段目の記録は rc=1 で、B の 5 の `--by-advisor` なしの approve で通った。B の 5 は NOTE が無くても寝る前のアプリの更新を示す。門を空にする変異でテストが落ちた（evidence/R1.txt） |
| R2 | pass | cmd: b-agree.md の B の 3 に「5 つの場面」が無く、「6 つの場面」と、承認の前の相談を 4 の 2 段の相談と 1 回にまとめる文があり、回し直しは「2 回に数えない」例外として書かれている（evidence/R2.txt） |
| R3 | pass | cmd: prepare-a.md の草案の項が「B の 1〜4 で書いて承認まで回す」と書き、OK を求める文は門が人を求めて示すときに添える形。8 行の verify skill の PR は B の 4 を名指さない（evidence/R3.txt） |
| R4 | pass | plugins/spec-autopilot/tests/test_goal_command.py::test_goal_procedure_invocations_parse_with_the_real_argparse・plugins/spec-autopilot/tests/test_goal.py::test_approve_goal_by_advisor_records_the_goal_with_the_advisor_mark と cmd: 大きさ L の spec に 44 行の `CLI approve <dir> --by "<要約>" --goal --by-advisor` を打つと rc=0 で goal.by が相談役の記録。人の返事の `--goal` も rc=0（evidence/R4.txt） |
| R5 | pass | cmd: return.md の 18・26 行から一部に下げる直し・初回の承認・満たすかが外れ、巡の上限が入った。満たすかを一部に下げた承認し直しは `--by-advisor` で rc=0、queued の spec と範囲の節を変えた承認し直しは rc=1 で approve の門と合う（evidence/R5.txt） |
| R6 | pass | plugins/spec-autopilot/tests/test_context_budget.py::test_every_document_is_within_its_limit と cmd: b-agree.md 8868（上限を 8828 から 8870 に上げた。3 か所を詰めても直せない ng の経路と夜の知らせの分 36 字が足りなかった）、prepare-a.md 10103/10108、return.md 4375/4425（evidence/R6.txt） |
