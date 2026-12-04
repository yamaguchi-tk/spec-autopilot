# 支える Python の下限を 3.9 に決め、CI で 3.9 でも読めるかを確かめる

- ADR: docs/adr/2026-12-04-python-lower-bound.md

## 目的
hook と scripts は、利用者の PATH の `python3` で動く。macOS に最初から入っている `/usr/bin/python3` は 3.9 で、新しい版でしか読めない書き方が入ると、Agent の起動の hook と Stop hook が落ちる。CI は 3.14 だけで回るので、その書き方が入っても気づかない（Issue #311。#244 の直しの途中で、Python 3.12 からしか読めない f-string が CI を通った）。人の決定は「3.9 で進めて」。できあがると、下限が README に書かれ、3.9 で読めない書き方を入れた PR は CI が落とす。

## 要件
- R1: 3.9 で読めない書き方（f-string の中で外側と同じ引用符を使うなど）を `plugins/spec-autopilot/scripts` か `plugins/spec-autopilot/hooks` の `.py` に入れた PR では、CI は落ちる。今の main の scripts・hooks では、CI は通る。
- R2: `plugins/spec-autopilot/README.md` の「前提と制限」は、支える Python の下限を 3.9 と書き、その版は R1 で CI が確かめる版と同じである。

## 非目標
- テストを 3.9 で回すこと（テストは今までどおり 3.14 で回す。3.9 の job は compile だけ）
- 3.9 に無い標準ライブラリの関数を使ったときに、実行の前に気づくこと（compile で分かるのは構文だけ）
- hook の入口で版を確かめて案内を出すこと
- `docs/` の下のスクリプト・tests の 3.9 での compile
- 版数を上げること

## 影響範囲
- 変える: .github/workflows/test.yml:16-36（jobs）
  - メモ: 3.9 で compile する job を足す。今の spec-autopilot の job（3.14・shard 4 本）は変えない
- 変える: plugins/spec-autopilot/README.md:86（全体）
  - メモ: 変えるのは「前提と制限」の Python の行だけ
- 呼び出し元: なし
- 同じ入力: なし
- 手本: plugins/spec-autopilot/tests/test_ci_workflow.py:1-90
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_ci_workflow.py plugins/spec-autopilot/tests/test_context_budget.py -q

## 変えない挙動
- 3.14 の job の pip install の行は 1 本で、版を `==` で固定する（plugins/spec-autopilot/tests/test_ci_workflow.py::test_workflow_pins_every_pip_installed_tool_with_double_equals）
- pytest の step は 1 本で `-n auto` で回す（plugins/spec-autopilot/tests/test_ci_workflow.py::test_workflow_runs_pytest_in_parallel_with_n_auto）
- shard は 1〜4 で fail-fast しない（plugins/spec-autopilot/tests/test_ci_workflow.py::test_workflow_matrix_lists_shards_1_to_4_without_gaps_and_does_not_fail_fast）

## 前提
- 目的に届く: 構文の混入は CI で止まる。3.9 に無い標準ライブラリの関数の使用は止まらない（非目標）。利用者の `python3` が 3.9 より古いときは、README で知らせるだけ
- 運用: PR を出すたびに CI が 3.9 の job を回し、落ちたら PR の作者が 3.9 で読める書き方に直す。下限を上げるときは、README と workflow の版を同じ PR で変える（テストが突き合わせる）
  - 人の発言: 「3.9 で進めて」
  - path: .github/workflows/test.yml:3-7（pull_request と main への push で動く）
- 普通のやり方: 支える最も古い版を CI に入れて確かめる（GitHub Actions の actions/setup-python の python-version で版を選ぶ）
- 過去: #244 の直しの途中の commit 3da777cf で、Python 3.12 からしか読めない f-string が `autopilot.py` に入り、CI とテストは通り、独立レビューが見つけた（Issue #311。PR #312 で直した）。同じ Issue を直す PR・spec は無い（gh pr list --search 311 は #312 だけで、#312 は #311 を作った経緯として触れているだけ。git grep は 0 件）
- 前提: hook は PATH の `python3` で動く
  - path: plugins/spec-autopilot/hooks/stop.sh:6（`python3 "$(dirname "$0")/stop.py"`）
  - path: plugins/spec-autopilot/hooks/hooks.json:1-40
- 前提: macOS の `/usr/bin/python3` は 3.9 で、今の main の scripts・hooks はそれで全部 compile でき、主な CLI と hook 4 本が動く
  - コマンド: `/usr/bin/python3 --version` → Python 3.9.6
  - コマンド: `/usr/bin/python3 -m compileall -q plugins/spec-autopilot/scripts plugins/spec-autopilot/hooks` → rc=0
  - コマンド: `for s in autopilot overnight lineup light stats ladder; do /usr/bin/python3 scripts/$s.py --help; done` → 全部 rc=0
  - コマンド: `for h in hooks/*.py; do echo '{}' | /usr/bin/python3 $h; done` → 4 本とも rc=0
- 前提: 3.9 は、f-string の中で外側と同じ引用符を使う書き方を読めず、compileall が rc=1 を返す（再現）
  - コマンド: `git show 3da777cf:plugins/spec-autopilot/scripts/autopilot.py > old.py && /usr/bin/python3 -m py_compile old.py` → SyntaxError: f-string: unmatched '('
  - コマンド: `/usr/bin/python3 -m compileall -q <その書き方の 1 行だけのファイルを置いたディレクトリ>` → rc=1
- 前提: 3.14 の `ast.parse(..., feature_version=(3, 9))` は、その f-string の書き方を通すので、3.14 だけでは見分けられない
  - コマンド: `python3.14 -c 'import ast; ast.parse("x=f\"{__import__(\"os\").sep}\"", feature_version=(3, 9))'` → 例外なし
- 前提: setup-python が入れる 3.9 は、ubuntu 22.04・24.04 向けに 3.9.25 がある
  - コマンド: `gh api repos/actions/python-versions/contents/versions-manifest.json -H "Accept: application/vnd.github.raw"` → 3.9.25 の linux の platform_version は 22.04・24.04
  - 未確認: actions/setup-python@v7 が 3.9 を受けるかは、PR の CI で初めて分かる

## 作り方
test workflow に、Python 3.9 を入れて `python3 -m compileall -q plugins/spec-autopilot/scripts plugins/spec-autopilot/hooks` を回す job を 1 本足す。runs-on は 3.9 の配布がある `ubuntu-24.04` に固定する（ubuntu-latest が先へ進んで 3.9 が無くなると、job が版を入れられずに落ちるため）。pip install はしない（標準ライブラリだけで回る）。README の「前提と制限」の「Python 3 が要ります」を「Python 3.9 以上が要ります」にする。`tests/test_ci_workflow.py` に、README の下限と 3.9 の job の `python-version` が同じこと、その job が scripts と hooks を compileall に渡すことを確かめるテストを足す（コードが読む値と文書を突き合わせるテスト）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | test.yml に、ubuntu-24.04 で setup-python の 3.9 を入れ、scripts と hooks を compileall する job を足す | 全部 |
| R2 | README の前提と制限に 3.9 以上と書き、test_ci_workflow.py に README の版と job の python-version を突き合わせるテストを足す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | job の run の行を、手元の `/usr/bin/python3`（3.9）で、tip の scripts・hooks と、3.9 で読めない f-string を 1 行足した写しに回す。PR の CI で 3.9 の job が動いて通ることも見る | tip で rc=0、写しで rc=1。PR の CI の 3.9 の job が success |
| R2 | 手元で実物 | `python3 -m pytest plugins/spec-autopilot/tests/test_ci_workflow.py -q` を base と tip で回す | 足したテストが base で落ち、tip で通る |

- 目的の確かめ: R1

## 制約
- 予算: 45 分
- 大きさ: M
- playbook: bug-fix
- 想定する脅威: 事故（新しい版でしか読めない書き方の混入）だけ。悪意のある PR が CI を通す道は考えない

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境:
- QA の書き込み先:
- デプロイの起動:
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
- setup-python@v7 が 3.9 を入れられないと CI で分かったとき（版を上げる・action を変えるかは人が決める）
