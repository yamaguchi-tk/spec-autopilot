# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | cmd: prepare-a.md の目的の spec の項（印の行は 1 本）に、範囲がマージ以上なら最初の子だけを書き、子が done になってマージされるたびに main を取り込んだ先端から次の子を切り、依る spec の行を書かずに (1)〜(3) を回して承認すると書いてあることを読んだ。tip の写しで `autopilot.py init` を回し、依る spec の行の無い discovery の子に `lint` をかけると `NOTE: 数えた大きさ S（変える 1・呼び出し元 0・別の実装 0）` が出た。対照として、依る spec の行のある子では数えた大きさが出なかった（.autopilot-qa/check.py と .autopilot-qa/test_r1_lint.py、2 passed） |
| R2 | pass | cmd: 項に「「PR まで」なら、子を全部先に書く」と「「PR まで」なら、後の子は前の子のブランチから切り、`- 依る spec: <前の子>` の行を書く」があり、base の (1)〜(6) の文が tip の項にそのまま残っていることを .autopilot-qa/check.py で確かめた |
| R3 | pass | plugins/spec-autopilot/tests/test_context_budget.py::test_every_document_is_within_its_limit・::test_limits_json_and_targets_have_the_same_names と cmd: state.json の regression（238c1e0404f055d1f6d98c39b2dd8a453258d9d3）を tip と照合して回帰テストを省いた（exit 0・passed 77・failed 0・error 0）。prepare-a.md の字数は 9583 から 9832 で、増えたのは 249 字（300 字以内）。上限は 9832。旧い値 9583 は `git grep -l -F '9583' -- plugins/spec-autopilot/tests` で当たらなかった |
