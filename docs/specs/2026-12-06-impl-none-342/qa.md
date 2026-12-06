# QA の結果

<!-- 結果は pass / unverified / fail。pass の証拠は `<path>::<テスト名>`（pytest の node id `<path>::<クラス>::<テスト名>` も可。複数は `・` で並べ、同じファイルの続きは `::<テスト名>`。続けて ` と cmd: ...` を書ける。末尾の 1 組の（…）は注記）・`cmd: <実行したことと結果>`・`manual: <操作と結果>`。並べたテストが 1 つでも無ければ check が落ちる。spec の段が手元で実物の要件の pass は `evidence/R<n>.*` に、デプロイ後の pass は `evidence/R<n>.txt` に、`$ <コマンド>` の行とその出力を残す（デプロイ後はデプロイの後に書き、頭に `- commit: <マージの sha>` と `- 結果: Confirmed` を 1 本ずつ）。unverified は spec の `- unverified の承認:` か、その要件を積んだ park があるときだけ通る -->
| 要件 | 結果 | 証拠 |
|---|---|---|
| R1 | pass | plugins/spec-autopilot/tests/test_size.py::test_lint_accepts_none_for_the_other_implementation_line と cmd: 一時の git repo に既存の repo の spec を作り `- 別の実装: なし` を書いて lint を回し、base は「`- 別の実装:` の なし が 照合の起点の commit … に無い」で exit 1、tip は exit 0・「数えた大きさ M（変える 2・呼び出し元 1・別の実装 0）」になった（タブと末尾の空白付きも同じ。`なし` 以外の語〔`ない`〕は今のとおり ERROR）（evidence/R1.txt。回帰テストは、state.json の regression〔8c6b0b07、1101 passed〕を tip と照合して回し直さなかった） |
| R2 | pass | plugins/spec-autopilot/tests/test_size.py::test_lint_rejects_none_together_with_other_implementation_paths と cmd: 同じ spec に `- 別の実装: なし` と起点にあるパスを両方書き、順序を 2 通り変えて tip の lint を回し、どちらも exit 1・「`- 別の実装:` に `なし` とパスを両方書いている（どちらかにする）」になった。パスだけなら exit 0、`- 呼び出し元:` の両方書きは今のとおり ERROR（evidence/R2.txt） |
