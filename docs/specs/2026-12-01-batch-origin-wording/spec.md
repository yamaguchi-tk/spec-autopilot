# 照合の ERROR の文が、依る spec の着手でも起点を正しく言う

- ADR: docs/adr/2026-12-01-batch-origin-wording.md

## 目的
人の発言:「目的の spec でまとめて」「OK、承認」（目的の spec 2026-12-01-open-issues-batch の承認）。親の R6（#84）を受け持つ。

影響範囲と前提の照合の ERROR の文は「init の時点の commit」と言うが、依る spec の着手では照合の起点が依る spec の先端に置き換わる。人と agent は、名前やパスが無いのを init の時点の commit で探し、実際の起点と違う所を直して 1 巡むだにする。できあがったら、ERROR の文が実際の起点を言う。

## 要件
- R1: 影響範囲（`- 同じ入力:`・`- 変える:`・`- 新規:`・`- 呼び出し元:`・`- 別の実装:`）と前提の path の照合の ERROR の文は、照合に使った commit を「照合の起点の commit」と言ってその sha（先頭 12 字）を含め、依る spec の着手で起点が依る spec の先端に置き換わったときは「依る spec の先端」の語を、起点が init の時点の commit のときは「init の時点」の語を含める。前者の文は「init の時点」と言わない。
- R2: 同じ語で照合の起点を説明する文書（plugins/spec-autopilot/README.md・commands/autopilot.md・references/existing-repo.md・templates/spec.md）は、照合の起点が依る spec の着手では依る spec の先端になることが分かる。commands/autopilot.md はもう 87 行で書いているので変えない。

## 非目標
- 照合の起点そのもの（init の時点・依る spec の先端）を変えること
- 軽量フローの判定の起点の言い方（commands/autopilot.md の 146・148 行の「init の時点の commit」。照合とは別の起点）
- 照合の ERROR 以外の「init の時点」の言い方（autopilot.py:447 の state.json に start が無いときの例外、premises.py:69 の新しく作る repo の文、docstring・コメント）
- 欄を足す前に init した spec の state.json に、init の時点の commit を書き足すこと（欄が無ければ「init の時点」と読む。sha は正しいので探す commit は誤らない）
- lineup.py の着手の手順を変えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:285-325（_input_row、_changed_names、_path_row）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:363-385（impact）
  - メモ: 起点の種類の語を既定値（init の時点）つきのキーワード引数で受け、照合の関数に渡す（R1）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:902-925（cmd_init）
  - メモ: 置き換わらない欄 1 つを常に書き、start と同じ commit を控える（init の時点の commit が無ければ値は None）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:443-454（counted_size）
  - メモ: state.json の start と控えた init の時点の commit を比べて種類の語を決め、impact に渡す
- 変える: plugins/spec-autopilot/scripts/autopilot.py:536-541（_premise_lint）
  - メモ: 同じ比べ方で種類の語を決め、premises.check に渡す
- 変える: plugins/spec-autopilot/scripts/premises.py:63-99（_path_errors、check）
  - メモ: check は種類の語を既定値（init の時点）つきのキーワード引数で受け、_path_errors に渡す。_path_errors は 73 行の文だけ変える。69 行の新しく作る repo の文は変えない
- 変える: plugins/spec-autopilot/README.md（全体）
  - メモ: 29 行目の lint の説明
- 変える: plugins/spec-autopilot/references/existing-repo.md（全体）
  - メモ: 7・18 行目
- 変える: plugins/spec-autopilot/templates/spec.md（全体）
  - メモ: 影響範囲と前提の説明のコメント
- 変える: plugins/spec-autopilot/tests/test_autopilot.py（全体）
  - メモ: 611・3244・3253・3261・3409・3471 行が今の文を見る
- 変える: plugins/spec-autopilot/tests/autopilot_before.py（全体）
  - メモ: 同値のテストが持つ前の実装の写し。impact に同じ既定値のキーワード引数を足し、同じ文を返すようにそろえる（同値のテストは既定値で呼ぶ）
- 変える: plugins/spec-autopilot/tests/premises_before.py（全体）
  - メモ: 同値のテストの写し。check に同じ既定値のキーワード引数を足し、同じ文を返すようにそろえる
- 呼び出し元: plugins/spec-autopilot/scripts/lineup.py:215-235
  - メモ: 依る spec の着手で start を置き換え（145 行）、ap.lint を当て直す。変えない
- 手本: plugins/spec-autopilot/scripts/autopilot.py:601-612（lint。`- 依る spec:` の行と phase で照合を外すかを決める）
- 同じ入力: start、after
  - メモ: state.json の欄
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_autopilot_equivalence.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_import_layers.py -q -n auto
  - メモ: 全量は締めに 1 回と PR の CI で回す（CLAUDE.md:5）

## 変えない挙動
- 照合の判定（どの行を ERROR にするか）: plugins/spec-autopilot/tests/test_autopilot_equivalence.py
- 依る spec の着手で lint を当て直す: plugins/spec-autopilot/tests/test_lineup.py
- テストの全量: plugins/spec-autopilot/tests/

## 前提
- 目的に届く: ERROR の文が照合に使った commit の sha と起点の種類を言うので、人と agent は依る spec の着手でもその commit で探せる
- 運用: 人と agent が lint・approve・lineup.py next の ERROR を読んで影響範囲と前提を直す
  - 人の発言: 「目的の spec でまとめて」
- 普通のやり方: なし（spec-autopilot に固有の文の直しで、外に同じ種類のものが無い）
- 過去: #84 を直す PR・spec は無い（目的の spec の着手の前に gh と git grep で確かめた）
  - メモ: 親の spec の `- 過去:` の行
- 前提: 照合の ERROR の文は「init の時点の commit」と言い、同値のテストの写しも同じ文を持つ。照合の関数は起点の sha（start）を引数で受けている
  - path: plugins/spec-autopilot/scripts/autopilot.py:290-325、plugins/spec-autopilot/scripts/premises.py:63-75、plugins/spec-autopilot/tests/autopilot_before.py:36
- 前提: 依る spec の着手では、lineup.py が state.json の start を依る spec の先端に置き換えてから lint を当て直す
  - path: plugins/spec-autopilot/scripts/lineup.py:140-160
- 前提: `- 依る spec:` を持つ spec でも、着手の前に block された（承認の後の spec.md の変更・先端が読めない・依る spec が block など）ときは start が init の時点のまま phase が blocked になり、その後の lint は init の時点の commit で照合する。そのため起点の種類は `- 依る spec:` の行の有無では決まらず、start を置き換えた事実で決まる。start を書くのは init（autopilot.py:916）と依る spec の着手（lineup.py:145）の 2 か所だけ
  - path: plugins/spec-autopilot/scripts/lineup.py:134-154、plugins/spec-autopilot/scripts/lineup.py:50-63、plugins/spec-autopilot/scripts/autopilot.py:601-607、plugins/spec-autopilot/scripts/autopilot.py:913-916
- 前提: commands/autopilot.md:87 は、依る spec の着手では依る spec の先端で照合を当て直すと書いている
  - path: plugins/spec-autopilot/commands/autopilot.md:87
- 前提: 同値のテストは、今の実装と写しの戻り値（文を含む）が同じかを見る
  - path: plugins/spec-autopilot/tests/test_autopilot_equivalence.py:1-3

## 作り方
この spec の ADR のとおり、cmd_init が置き換わらない欄 1 つを常に書き、start と同じ commit（無ければ None）を控える。`d` を持つ呼び出し側（counted_size・_premise_lint）が、欄があって start が控えと違えば「依る spec の先端」、同じか欄が無い（前の版の init）ときは「init の時点」と起点の種類の語を決め、impact と premises.check に既定値（init の時点）つきの keyword-only 引数で渡す（tests/test_import_layers.py が premises.check の位置引数の並びを固定しているため）。impact と premises.check が受ける本文は影響範囲・前提の節だけで state.json を読めないため。照合の ERROR の文の起点は「照合の起点の commit <sha 先頭 12 字>（init の時点）」か「照合の起点の commit <sha 先頭 12 字>（依る spec の先端）」にする。既定値つきなので、同値のテストと lineup.py の呼び方は変わらない。文言を突き合わせるテストと、同値のテストの前の実装の写し（tests/autopilot_before.py・premises_before.py）の文も、同じ文にそろえる。autopilot.py が 1500 行を超えるなら、語を作る関数を premises.py に置く。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | cmd_init が init の時点の commit（無ければ None）を常に控え、counted_size・_premise_lint が start と控えを比べて起点の種類を決めてキーワード引数で渡し、照合の ERROR の文に「照合の起点の commit」と start の先頭 12 字と種類の語を入れる。テストと写しの文もそろえる | 全部 |
| R2 | 文書 3 本の照合の起点の説明に、依る spec の着手では先端になることを書く。commands/autopilot.md は 87 行で書いているので変えない | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 依る spec のある spec の着手で、依る spec の先端に無い名前を `- 変える:` に書いて lineup.py next を回すテストと、依る spec の無い spec で lint を回すテストと、依る spec のある spec を着手の前に block して（承認の後に spec.md を変える）lint を回すテストと、新しく作る repo で依る spec のある spec を着手し、前提の path が依る spec の先端に無いテスト | 1 つ目と 4 つ目の block の理由に「照合の起点の commit」と依る spec の先端の sha（先頭 12 字）と「依る spec の先端」があり「init の時点」が無い。2 つ目と 3 つ目の ERROR に「照合の起点の commit」と init の時点の sha と「init の時点」があり、「依る spec の先端」が無い。同値のテストが通り、autopilot.py が 1500 行以下 |
| R2 | 手元で実物 | 文書 3 本の差分と commands/autopilot.md:87 を読み、`git grep -n "init の時点の commit" plugins/spec-autopilot/scripts` を打つ | 文書 4 本に依る spec の着手の起点の説明がある。grep の当たりは、照合の ERROR でない文（premises.py の新しく作る repo の文、autopilot.py の start が無いときの例外、docstring・コメント）だけ |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: bug-fix
- 親 spec: 2026-12-01-open-issues-batch
- 親の要件: R6
- 着手の順: 2026-12-01-batch-wait-readers → 2026-12-01-batch-approval-texts → 2026-12-01-batch-origin-wording → 2026-12-01-batch-anomaly-counts → 2026-12-01-batch-after-done-docs（親の子 1 → 子 2 → 子 3 の順を、分けた子に広げたもの。lineup.py next が承認した順に着手する）
- 想定する脅威: 事故（部品が人か agent に誤った案内・件数・止まりを返し、夜の自走が要らない block や誤った操作をする）。state.json・transcript・awaits.jsonl の偽造は防がない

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
- commands/autopilot.md をほかのセッションの PR が先に変えて、取り込みで食い違いが出たとき（当たる要件を park に積み、ほかを進める）
