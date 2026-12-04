# test という名前のディレクトリにあるだけのファイルを、テストと見なさない

- ADR: docs/adr/2026-12-04-test-dir-iac.md

## 目的
評価役が見た後の変更が「テストと文書だけ」なら、評価役を回し直さずに check・マージの前の ready・merged を通す。この判定（`stages.is_code` の `TEST_PATH`）は、置き場が `tests/`・`test/`・`__tests__/` の下なら、中身によらずテストに数える（Issue #293）。

そのため、Terraform の test 環境（`envs/test/main.tf`・`envs/test/backend.tfbackend` など）は本番と同じく資源を作るのに、評価の後に変えても評価役を通らずにマージまで進む。PR #258 では Terraform の拡張子だけをコードに数える直しを試したが、`.tfbackend`・`.tftpl`・`file()` が読む JSON などが抜けるので外した。

できあがると、テストと見なすのはファイル名がテストの形のものだけになり、test という名前のディレクトリに置いただけのファイル（IaC・設定・テストの補助）は、評価の後に変えると評価役の回し直しが要る（merged は、断らずに評価の後に変わったことを記録する今の作りのまま）。

## 要件
- R1: 評価役が見た commit の後に、ファイル名がテストの形でないファイル（例: `envs/test/main.tf`・`envs/test/backend.tfbackend`・`tests/conftest.py`）を変えたとき、`CLI check` と `overnight.py ready` は評価役の回し直しを求めて断り、`overnight.py merged` はマージの記録に評価の後に変わったこと（unreviewed）を残す。
- R2: 評価役が見た commit の後に、ファイル名がテストの形（`test_*`・`*_test.*`・`*.test.*`・`*.spec.*`・`*.tftest.hcl`・`*.tftest.json`）のファイルと `docs/` の下のファイルだけを変えたとき、`CLI check` と `overnight.py ready` は今のまま評価役を回し直さずに通し、`overnight.py merged` は unreviewed を残さない。
- R3: `CLI lint` の大きさの数え方は R1・R2 と同じ判定でテストを除く（test という名前のディレクトリの、ファイル名がテストの形でないファイルを数える）。

## 非目標
- Terraform の拡張子や module の範囲でコードを決めること（PR #258 で拡張子の列挙は閉じなかった。module の範囲は Terraform でない IaC が残る）
- Java の `src/test/java/FooTest.java` のような、区切りの無い名前のテストをテストに数えること（観測した失敗が無い。今はコードに数えて評価役を回す側になる）
- 評価の後の変更を、テストでも全部評価役に回すこと（テストだけの直し〔CI の環境に合わせる直しなど〕で評価役を回さずに済む今の利点を残す）
- 軽量フローの保護 path の判定（`light_rules`。is_code を使わない）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/stages.py:41-46（TEST_PATH、is_code）
- 変える: plugins/spec-autopilot/tests/test_rename_gates.py:114-122（test_the_size_counts_code_moved_into_tests）
  - メモ: app.py を tests/app.py へ移すと、移動先も変えたファイルに数えるので、期待値が 1 から 2 になる
- 呼び出し元: plugins/spec-autopilot/scripts/stages.py:201-206
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:271-272
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:568
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:653
- 呼び出し元: plugins/spec-autopilot/scripts/review_rules.py:126-129
- 手本: plugins/spec-autopilot/tests/test_rename_gates.py:31（only_tests_and_docs を一時 repo で確かめるテスト）
- 同じ入力: TEST_PATH
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_rename_gates.py plugins/spec-autopilot/tests/test_stages.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_import_layers.py -q -n auto

## 変えない挙動
- コードを tests/ の下へ移しても、移動元をコードに数える: plugins/spec-autopilot/tests/test_rename_gates.py::test_moving_code_into_tests_is_counted
- docs/specs の下へ移したコードは、閉じた後の変更として断る: plugins/spec-autopilot/tests/test_rename_gates.py::test_moving_code_into_the_spec_after_the_close_is_refused
- stages の公開の名前（TEST_PATH・NOT_CODE）は残る: plugins/spec-autopilot/tests/test_import_layers.py

## 前提
- 目的に届く: test という名前のディレクトリの IaC を評価の後に変えると、check・ready・merged が評価役の回し直しを求める。代わりに、`tests/conftest.py`・テストの補助・fixtures の JSON を評価の後に変えたときも、評価役を回し直す。この repo では `tests/context-budget.json`（文書の字数の上限）と `tests/*_before.py`（同値の比べの写し）が当たる。lint の大きさも、これらを変える spec では数えるファイルが増える
- 運用: /autopilot の main が評価役の後の直しで check・ready・merged を回す。人の手順は変わらない
  - path: plugins/spec-autopilot/scripts/overnight.py:568（ready が only_tests_and_docs で評価役の head と比べる）
  - path: plugins/spec-autopilot/scripts/review_rules.py:126（check が最後のレビューの後の変更を見る）
- 普通のやり方: テストの見つけ方は、pytest・Go・Jest・Terraform のどれも、ディレクトリではなくファイル名の形で決める（pytest の `test_*.py`・`*_test.py`、Go の `*_test.go`、Jest の `*.test.*`・`*.spec.*`、Terraform の `*.tftest.hcl`）（出典 https://docs.pytest.org/en/stable/explanation/goodpractices.html 、https://developer.hashicorp.com/terraform/language/tests ）
- 過去: PR #258 で Terraform の拡張子だけを置き場によらずコードに数える直しを試し、`.tfbackend`・`.tftpl`・読み込まれる JSON が抜けるので外した（Issue #293 に理由がある）。gh pr list と git grep で、#293 を直す PR・spec がほかに無いことを確かめた（当たったのは元の PR #258 と、非目標に挙げただけの PR #305 の spec）
- 前提: 今の判定は、置き場が tests/・test/・__tests__/ の下なら、どのファイルもテストに数える
  - path: plugins/spec-autopilot/scripts/stages.py:41
  - コマンド: `一時 repo で envs/test/main.tf と envs/test/backend.tfbackend と tests/conftest.py を変えて stages.only_tests_and_docs(root, A, HEAD)` → True（origin/main の写し）
- 前提: merged は、評価役が見た commit の後にテスト・文書の外が変わっていると、断らずにマージの記録に unreviewed を残す
  - path: plugins/spec-autopilot/scripts/overnight.py:653-654
- 前提: is_code を読むのは、only_tests_and_docs（check・ready・merged）と lint の大きさの数え方（counted）だけ
  - path: plugins/spec-autopilot/scripts/stages.py:206
  - path: plugins/spec-autopilot/scripts/autopilot.py:272

## 作り方
`TEST_PATH` から置き場の分岐（`(^|/)(tests?|__tests__)/`）を外し、ファイル名の形だけにする。形は今の `test_*`・`*_test.*`・`*.test.*`・`*.spec.*` に、Terraform のテストの `*.tftest.hcl`・`*.tftest.json` を足す（`.tftest.` は `.test.` に当たらないため）。`NOT_CODE`（docs/ と .autopilot-qa/）と is_code の形は変えない。呼び出し元はどれも is_code を通すので、直すのは stages.py の 1 行だけになる。check・ready・merged は `stages.only_tests_and_docs` の値で分かれるので、R1 では False、R2 では今のまま True を返すことで満たす。コードを tests/ の下へ移すテスト（test_the_size_counts_code_moved_into_tests）は、移動先も数えるようになるので期待値を 2 に直す。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | TEST_PATH から置き場の分岐を外し、ファイル名の形だけでテストを決める | 全部 |
| R2 | ファイル名の形は今のものを残し、`*.tftest.hcl`・`*.tftest.json` を足す | 全部 |
| R3 | 大きさの数え方は is_code を通すので、同じ直しで変わる | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時 repo で評価役が見た commit を作り、`envs/test/main.tf`・`envs/test/backend.tfbackend`・`tests/conftest.py` をそれぞれ変えて commit し、only_tests_and_docs を回す。spec を building にして review を記録した後に同じ変更を commit し、`CLI check` と、gh を偽物に替えた `overnight.py ready`・`overnight.py merged` を回す | base で True、tip で False。check と ready は評価役の回し直しを求めて断り、merged の記録に unreviewed が付く |
| R2 | 手元で実物 | 同じ repo で `tests/test_a.py`・`a_test.go`・`x.spec.ts`・`x.test.js`・`tests/main.tftest.hcl`・`docs/a.md` だけを変えて only_tests_and_docs を回し、review の後に同じ変更を commit して check・ready・merged を回す | tip で True。check・ready が通り、merged の記録に unreviewed が付かない |
| R3 | 手元で実物 | 一時 repo で `tests/helper.py` だけを変えた spec と `tests/test_a.py` だけを変えた spec に `CLI lint` を回す | helper.py は変えたファイルに数え、test_a.py は数えない |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: bug-fix
- 想定する脅威: main が評価役の後に test 環境の IaC を変え、評価役を通さずにマージする（マージで動く apply が test 環境の資源を変える）

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時の git repo
- QA の書き込み先: なし
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
