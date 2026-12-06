# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_referenced_files_exist・plugins/spec-autopilot/tests/test_spec_command.py::test_every_commands_md_reference_in_commands_and_stages_exists と cmd: `ls -d plugins/spec-autopilot/references/principles` が No such file（exit=1）、`git grep -n -E "no-waiting\|references/principles" -- plugins CLAUDE.md README.md` と docs/specs・docs/adr を除く repo 全体の grep がどちらも 0 件（exit=1）、回帰テストのコマンドが 59 passed、c-build.md の差分は C の頭の 1 文だけ（-1 行・+1 行）（証拠: docs/specs/2026-12-06-principles-removal-4/evidence/R1.txt） |
| R2 | pass | cmd: CLAUDE.md の 7 行目（原則の節）に「main に毎回効かせる規則は、いつ当てるかと一緒に hook の本文か skill・agent の説明文に置き、md の中の「読む」の指示の先にだけ置かない」があり、原則の節は見出しを含め 5 行のまま、字数 4430 が context-budget.json の上限 4430 以内（証拠: docs/specs/2026-12-06-principles-removal-4/evidence/R2.txt） |
| R3 | pass | cmd: CLAUDE.md の 13 行目（開発ルールの TDD の行）に「観測した失敗から検査（テスト・lint・hook）を足すときは、その失敗の実例（記録から再現した入力）で直す前に落ちることを確かめ、PR 本文に実例の出どころを書く」がある（証拠: docs/specs/2026-12-06-principles-removal-4/evidence/R3.txt） |
