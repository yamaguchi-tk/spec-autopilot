# テストと見なす名前の形を、テストのコードの拡張子に絞る

- ADR: docs/adr/2026-12-04-test-name-source-ext.md

## 目的
PR #319（Issue #293）で、テストかどうかを置き場ではなくファイル名の形（`test_*`・`*_test.*`・`*.test.*`・`*.spec.*`・`*.tftest.hcl`・`*.tftest.json`）で決めるようにした。その評価役が low を返した。名前の形に当たる test 環境の設定（`docker-compose.test.yml`・`config/database.test.yml`・`envs/test_env.tfvars` など）は、拡張子を問わないので今もテストに数え、評価の後に変えても評価役を回し直さずにマージまで進む。人の依頼「lowを修正して」で直す。

できあがると、テストと見なすのは、名前の形に加えて拡張子がテストのコードのもの（と Terraform のテスト）だけになり、設定やデータは名前によらず評価の後に変えると評価役の回し直しが要る。

## 要件
- R1: 評価役が見た commit の後に、名前がテストの形でも拡張子がテストのコードでないファイル（例: `docker-compose.test.yml`・`config/database.test.yml`・`envs/test_env.tfvars`・`fixtures/x.spec.json`）を変えたとき、`CLI check` と `overnight.py ready` は評価役の回し直しを求めて断り、done の後の `overnight.py merged` はそのファイルをコードとして扱う（この spec が評価役の commit までに変えていないファイルなら断り、変えていたファイルなら unreviewed を残す）。
- R2: 評価役が見た commit の後に、名前がテストの形で拡張子がテストのコード（`py`・`go`・`rb`・`js`・`jsx`・`ts`・`tsx`・`mjs`・`cjs`・`mts`・`cts`・`java`・`kt`・`scala`・`swift`・`rs`・`cs`・`php`・`ex`・`exs`）のファイル、`*.tftest.hcl`・`*.tftest.json`、`docs/` の下のファイルだけを変えたとき、`CLI check` と `overnight.py ready` は今のまま評価役を回し直さずに通し、done の後の `overnight.py merged` はそのファイルをコードとして扱わない（断らず、unreviewed も残さない）。
- R3: `CLI lint` の大きさの数え方は R1・R2 と同じ判定でテストを除く。

## 非目標
- テストと見なす形を増やすこと（`*_spec.rb`・`FooTest.java` など。観測した失敗が無い。今はコードに数えて評価役を回す側）
- シェルのスクリプト（`test_*.sh`）をテストに数えること（デプロイなどの手順の名前にも使われうるので、コードに数える側に置く）
- 置き場（tests/ など）で決める形に戻すこと（Issue #293 で外した）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/stages.py:41（TEST_PATH）
- 呼び出し元: plugins/spec-autopilot/scripts/stages.py:201-206
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:262
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:582
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:651
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:657
- 呼び出し元: plugins/spec-autopilot/scripts/review_rules.py:126-129
- 手本: plugins/spec-autopilot/tests/test_test_dir_iac.py（only_tests_and_docs と check・ready・merged・lint を一時 repo で確かめるテスト）
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_test_dir_iac.py plugins/spec-autopilot/tests/test_rename_gates.py plugins/spec-autopilot/tests/test_stages.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_import_layers.py -q -n auto

## 変えない挙動
- test という名前のディレクトリの IaC・補助はコードに数え、名前がテストの形のテストのコードと docs/ だけなら通す: plugins/spec-autopilot/tests/test_test_dir_iac.py
- コードを tests/ の下へ移しても、移動元をコードに数える: plugins/spec-autopilot/tests/test_rename_gates.py::test_moving_code_into_tests_is_counted

## 前提
- 目的に届く: 名前がテストの形の設定・データ・IaC は、評価の後に変えると評価役を回し直す。拡張子の一覧に無い言語のテスト（`.dart`・`.lua` など）は、コードに数えて評価役を回す（止める側）。一覧は止める側に倒れるので、漏れても評価役を通らずに進む道は開かない
- 運用: /autopilot の main が評価役の後の直しで check・ready・merged を回す。人の手順は変わらない
  - path: plugins/spec-autopilot/scripts/overnight.py:582（ready が only_tests_and_docs で評価役の head と比べる）
  - path: plugins/spec-autopilot/scripts/review_rules.py:126（check が最後のレビューの後の変更を見る）
- 普通のやり方: テストの道具は、名前の形と拡張子の両方でテストを見つける（pytest は `test_*.py`、Go は `*_test.go`、Jest は `*.test.[jt]s?(x)`・`*.spec.[jt]s?(x)`）（出典 https://docs.pytest.org/en/stable/explanation/goodpractices.html 、https://jestjs.io/docs/configuration#testmatch-arraystring ）
- 過去: PR #319（Issue #293）の評価役の low。PR #258 では Terraform の拡張子を列挙してコードに数えようとして漏れた（列挙が漏れると評価役を通らずに進む側）。今回の列挙は逆に、漏れるとコードに数える側に倒れる
- 前提: 今の判定は、名前の形に当たれば拡張子を問わずテストに数える
  - path: plugins/spec-autopilot/scripts/stages.py:41
  - コマンド: `python3 -c "import stages; print([stages.is_code(p) for p in ['docker-compose.test.yml', 'envs/test_env.tfvars', 'config/database.test.yml']])"` → [False, False, False]（origin/main の写しの scripts で回した）
- 前提: is_code を読むのは、only_tests_and_docs（check・ready）、done の後の merged のファイルの見分け（pr_file_verdict）、lint の大きさの数え方（counted）だけ。merged は自走中（building）にはファイルを見ず、done の後だけ、評価役の commit までにこの spec が変えていないコードのファイルを断り、変えていたコードのファイルが評価の後に変わっていれば unreviewed を残す
  - path: plugins/spec-autopilot/scripts/stages.py:206
  - path: plugins/spec-autopilot/scripts/overnight.py:651-662
  - path: plugins/spec-autopilot/scripts/overnight.py:690-703
  - path: plugins/spec-autopilot/scripts/autopilot.py:262

## 作り方
`TEST_PATH` の名前の形（`test_*`・`*_test.*`・`*.test.*`・`*.spec.*`）の末尾を、任意の拡張子から R2 の拡張子の一覧に絞る。`*.tftest.hcl`・`*.tftest.json` はそのまま残す。check・ready・merged・lint は is_code を通すので、直すのは stages.py の 1 行だけになる。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 名前の形の末尾をテストのコードの拡張子に絞り、設定・データの拡張子を外す | 全部 |
| R2 | 一覧の拡張子と `*.tftest.*` は今のまま当たる | 全部 |
| R3 | 大きさの数え方は is_code を通すので、同じ直しで変わる | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時 repo で評価役が見た commit を作り、`docker-compose.test.yml`・`config/database.test.yml`・`envs/test_env.tfvars`・`fixtures/x.spec.json` をそれぞれ変えて、only_tests_and_docs と check・ready を回す。done の後の merged は、そのファイルを spec が変えていない場合と、評価役の commit までに変えていて評価の後にも変えた場合で回す | base で「テストだけ」、tip でコード扱い。check・ready は回し直しを求め、merged は前者を断り、後者に unreviewed を残す |
| R2 | 手元で実物 | 一覧の拡張子のテストのファイル（`tests/test_a.py`・`a_test.go`・`x.spec.ts`・`a.test.tsx`・`x_test.rb` など）と `tests/main.tftest.hcl`・`docs/a.md` だけを変えて同じく回す | tip でも「テストだけ」。check・ready が通り、done の後の merged は断らず unreviewed も残さない |
| R3 | 手元で実物 | `docker-compose.test.yml` だけを変えた spec と `tests/test_a.py` だけを変えた spec に `CLI lint` を回す | yml は変えたファイルに数え、test_a.py は数えない |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: bug-fix
- 想定する脅威: main が評価役の後に、名前がテストの形の設定（`docker-compose.test.yml` など）を変え、評価役を通さずにマージする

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
