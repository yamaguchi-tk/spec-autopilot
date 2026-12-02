# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | cmd: 5 本と agents/autopilot-reviewer-xhigh.md で `grep -c 'commands/autopilot.md'` を回し、全部 0 件。tests/test_spec_command.py の docstring も 0 件。`.autopilot-qa/check_hr7.py` を tip 2a462e0 で回して rc=0。名指しした references/stages/*.md は実在し、名指しした見出しと項もある。origin/main の取り込みが変えたのは c-build の C の 2・C の 6 の本文と prepare-a の A の 3 の表の M の行だけで、見出しと項の番号は変わっていない。`- 回帰テスト:` に test_ladder.py・test_agent_gate.py・test_handbook_router.py を足して 786 passed（evidence/R1.txt） |
| R2 | pass | plugins/spec-autopilot/tests/test_spec_command.py::test_every_commands_md_reference_in_commands_stages_and_principles_exists と cmd: 参照を集める先は commands・references/stages・references/principles の 3 つで、`assert refs` は残り、段と原則のファイルに `commands/spec.md` の参照があることも assert で求める。参照は 6 か所。回帰テストは 786 passed（evidence/R2.txt） |
