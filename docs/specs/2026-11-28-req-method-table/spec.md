# 要件ごとに、選んだ作り方で全部満たすか一部だけかを表にし、一部だけなら緩めた案と一緒に承認の前に出す

- ADR: docs/adr/2026-11-28-req-method-table.md

## 目的
人の発言（順に）:「要件と完了条件から実装方法も最適な方法を自分で選べればこちらに示す必要は無いとも思っている が、ちょいちょい期待値と違う実装方法が選択されている 要件が不完全にしか満たせない実装方法になっている」「要件を満たす為の実装方法を検討して欲しい 要件を緩めればもっとシンプルになる、低コストになる、運用性可能性が良くなる、拡張性が良くなる可能性があるならそれを提示して欲しい」。壁打ちで、承認のときに要件と作り方の表と緩めた案が出れば、期待と違う作り方は防げるかを問い、人は「はい」と答えた。

観測した事実: 調査の記憶の spec は、作り方（調べた結果をファイルに書き、次の調査で読む）が「覚えて賢くなる」を一部しか満たさないまま承認され、マージの後に人が気づいた。AWS 権限付与の SlackOps でも、承認の後に人が作り方を差し戻した。

できあがったら、spec を承認に出すとき、要件ごとに選んだ作り方で「全部」満たすか「一部だけ」かが表で出て、一部だけの要件は、満たせない点と要件を緩めた案（得るもの・失うもの）と一緒に、承認の前に人に見える。

## 要件
- R1: spec に「## 要件と作り方」の節が無いとき、または節の表に行の無い要件があるとき、`CLI lint` は ERROR にする。
- R2: 「## 要件と作り方」の表の「満たすか」の列が `全部` でも `一部（<満たせない点>）` でもない行があるとき、または表に要件に無い番号の行があるとき、`CLI lint` は ERROR にする。
- R3: 「満たすか」が `一部（…）` の要件について、同じ節に `- 緩めた案: R<n>（<緩めた要件>。得るもの: <…>。失うもの: <…>）` の行が無いとき、`CLI lint` は ERROR にする。
- R4: 「満たすか」が `一部（…）` の要件があるとき、`CLI lint` と `CLI approve` は、要件ごとに満たせない点と緩めた案を NOTE で出す。
- R5: 一部だけの要件がある spec を人に示して承認を求めるとき、main は、その要件・満たせない点・緩めた案を、示す中身の先頭に置く。

## 非目標
- 一部だけの要件が無いときに、要件を緩めた案を求めること（書いてよいが、lint は求めない）
- 運用の前提の出どころ、人の発言の原文を照合役に渡すこと（この spec に依る次の spec で扱う）
- 照合役・評価役の定義を変えること（表の中身が正しいかは、今の照合役の項目 8・10 と人の承認に任せる）
- 軽量フロー（`light.py approve`）を表の検査から外すこと（今の lint を共有するので、同じく求める）
- 版数を上げること（repo の CLAUDE.md の決まりどおり、マージの後に版数だけの PR で上げる）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/stages.py:130-146（lint）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:541（lint）
  - メモ: stages の検査の NOTE を warnings に足す。autopilot.py は 1335 行なので、検査の本体は stages.py に置く
- 変える: plugins/spec-autopilot/templates/spec.md（全体）
  - メモ: 「## 作り方」の後ろ（「## QA の方向性」の前）に「## 要件と作り方」の節の雛形を足す。テストの NEW_PREMISES が「## 前提」から「## 作り方」までを切り出して差し替えるので、その間には置かない
- 変える: plugins/spec-autopilot/commands/autopilot.md（全体）
  - メモ: B の 1（表を書く）と B の 4（一部だけの要件と緩めた案を先頭に示す）
- 呼び出し元: plugins/spec-autopilot/commands/spec.md:45
  - メモ: 5 の 2 は spec を B の 1・2 で書き、5 の 6 は示す中身を B の 4 に任せる。B の 1・4 を直せば届くので、このファイルは変えない
- 呼び出し元: plugins/spec-autopilot/tests/test_autopilot.py:19-67
  - メモ: GOOD_SPEC に表の節が無いと、これを使うテストの lint・approve が全部落ちる。表の節を足す
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:933
- 呼び出し元: plugins/spec-autopilot/scripts/light.py:37
- 呼び出し元: plugins/spec-autopilot/scripts/lineup.py:118
  - メモ: 承認と着手のときに既存の spec を lint し直す。表の無い既存の spec は、承認し直しと着手で止まる（ADR の Consequences）
- 呼び出し元: plugins/spec-autopilot/tests/test_light.py:485
- 呼び出し元: plugins/spec-autopilot/tests/test_ladder.py:333
- 呼び出し元: plugins/spec-autopilot/tests/test_init_models.py:10
  - メモ: 3 本とも templates/spec.md を読む。雛形の表の節が、これらのテストの検査を通る形にする
- 呼び出し元: plugins/spec-autopilot/tests/test_autopilot.py:2992
  - メモ: NEW_PREMISES は GOOD_SPEC の「## 前提」から「## 作り方」までを切り出す。表の節を「## 作り方」の後ろに置けば、前提を差し替えるテストで表の節が消えない
- 変える: plugins/spec-autopilot/README.md（全体）
  - メモ: 29 行目の lint の検査の一覧に、要件と作り方の表の検査を書き足す
- 同じ入力: なし
- 手本: plugins/spec-autopilot/scripts/stages.py:119-127（purpose_errors）
  - メモ: 節の中の行を正規表現で読み、要件の番号と突き合わせる形を借りる
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_stages.py plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_ladder.py plugins/spec-autopilot/tests/test_init_models.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_consent_adr.py plugins/spec-autopilot/tests/test_spec_command.py plugins/spec-autopilot/tests/test_goal_command.py plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py -q -n auto

## 変えない挙動
- 目的の確かめの行の検査: plugins/spec-autopilot/tests/test_stages.py::test_lint_rejects_a_missing_doubled_unknown_or_unreadable_purpose_check
- QA の方向性の段と理由の行の検査: plugins/spec-autopilot/tests/test_stages.py::test_lint_requires_the_reason_for_a_deploy_stage
- 要件の無い理由の行の検査: plugins/spec-autopilot/tests/test_stages.py::test_lint_rejects_a_reason_for_an_unknown_requirement

## 前提
- 目的に届く: 表は main が書くので、main が「全部」と書いた要件が実は一部しか満たさないとき、lint は止められない。そこは照合役（項目 8 の目的と要件の照合）と人の承認に頼る。また、緩めた案を求めるのは一部だけの要件に限るので、人の言う「要件を緩めればもっとシンプルになる…可能性があるならそれを提示して欲しい」のうち、全部満たす要件をさらに緩めて単純にできる場合は、main が任意で書かない限り人に届かない。目的に届いたかは、マージの後の 5 本の run で、承認の後に人が作り方を差し戻した回数で測るまで言えない
- 運用: main が spec を書くとき（`/autopilot` の B の 1、`/spec` の 5 の 2）に表を書き、lint が欠けを止める。人は承認のときに、先頭に出た一部だけの要件と緩めた案を見て、緩めるか作り方を変えるかを返す。保つのは repo の持ち主で、表の形を変えるときは stages.py・templates/spec.md・GOOD_SPEC を一緒に直す
- 普通のやり方: 要件ごとに設計の対応と充足を表にする要件トレーサビリティ表（requirements traceability matrix）。出典: https://en.wikipedia.org/wiki/Traceability_matrix
- 過去: 2026-11-28-spec-command が、QA の方向性に `- 目的の確かめ:` の行を求める lint を stages.py に足してマージ済み（PR #135）。同じ形（節の中の行を読み、要件の番号と突き合わせる）で足す
- 前提: lint の NOTE（warnings）は `CLI lint` と `CLI approve` の両方の出力に出る
  - path: plugins/spec-autopilot/scripts/autopilot.py:859-865（cmd_lint が report に warnings を渡す）
  - path: plugins/spec-autopilot/scripts/autopilot.py:933-959（cmd_approve が lint の warnings を report に渡す）
- 前提: 要件の番号と本文は stages.py の requirements が「## 要件」から読む
  - path: plugins/spec-autopilot/scripts/stages.py:84

## 作り方
stages.py に「## 要件と作り方」の節を読む検査を足す。節の行は形で選ばず、全部を GFM の読み方で空行・コメント・表（見出し・区切り・本文）・`- 緩めた案:` の行のどれかに分け、どれでもない行を ERROR にする。表の本文の行は、先頭と末尾の縦棒を任意とし、すぐ前に `\` の無い縦棒でセルを分け、1 つ目のセルが `R<n>` に完全一致しなければ ERROR にし、要件の番号と突き合わせ、セルが 3 つかを確かめ、「満たすか」を `全部` か `一部（<満たせない点>）` の形で読む。一部の要件ごとに同じ節の `- 緩めた案: R<n>（…）` の行を探す。検査は ERROR と NOTE の 2 つの一覧を返し、autopilot.py の lint が ERROR を errors に、NOTE を warnings に足す（autopilot.py の行の予算のため、本体は stages.py に置く）。雛形と `/autopilot` の B の 1 と 4（`/spec` の 5 の 2 と 6 はここを指す）に、表を書くことと、一部だけの要件と緩めた案を先頭に示すことを書く。退けた案と理由はこの spec の ADR と、R2 の作り直しの docs/adr/2026-11-29-req-method-table-lines.md。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | stages.py に表の節を読む検査を足し、要件の番号と突き合わせる | 全部 |
| R2 | 同じ検査で「満たすか」の列を `全部` か `一部（…）` の形で読み、要件に無い番号を ERROR にする | 全部 |
| R3 | 同じ検査で、一部の要件ごとに `- 緩めた案: R<n>（…）` の行を探す | 全部 |
| R4 | 検査が NOTE の一覧も返し、autopilot.py の lint が warnings に足す | 全部 |
| R5 | commands/autopilot.md の B の 4 に、一部だけの要件と緩めた案を先頭に示すと書く（`/spec` の 5 の 6 は B の 4 を指す） | 一部（main が文書に従うかは、headless の claude の 1 回の run でしか確かめられず、毎回従うとは言い切れない） |

- 緩めた案: R5（「先頭に置く」を「lint と approve の NOTE に出る」に緩め、R4 に含める。得るもの: 文書の直しと実物の run の QA が要らない。失うもの: NOTE は夜通しの前提などほかの NOTE と並んで出るので、人が見落としうる）

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時 repo で `CLI init` した spec に、節が無いもの・要件の行が欠けたものを書き、`CLI lint` を回す | どちらも rc=1 で、欠けた節か要件の番号を ERROR に出す。全部の要件に行がある spec は通る |
| R2 | 手元で実物 | 同じ一時 repo で、「満たすか」が `ほぼ`・`一部`（括弧なし）・`一部（）` の行と、要件に無い R9 の行を書き、`CLI lint` を回す | どれも rc=1 で ERROR |
| R3 | 手元で実物 | 一部の要件に緩めた案の行が無い spec と、ある spec で `CLI lint` を回す | 無ければ rc=1、あれば rc=0 |
| R4 | 手元で実物 | R3 の通る spec で `CLI lint` と、人の発言の記録を置いた一時 repo で `CLI approve` を回し、出力を読む | どちらの出力にも、一部の要件の番号・満たせない点・緩めた案を含む NOTE の行がある |
| R5 | 手元で実物 | `claude -p --plugin-dir <worktree>/plugins/spec-autopilot` で、一部だけの要件を持つ spec を用意した一時 repo で、spec を示して承認を求める turn を 1 回回し、返事を読む | 返事の先頭（目的・要件より前）に、一部だけの要件・満たせない点・緩めた案がある |

- 目的の確かめ: マージ後（マージの後の /autopilot と /spec の 5 本の run の transcript で、承認の後に人が作り方を差し戻した回数を数え、0 回）

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: feature
- 想定する脅威: なし（lint の検査を 1 つ足し、通していた spec を止める向き。人の発言の門は変えない）

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境: 手元の一時 repo と、この worktree の plugin を `--plugin-dir` で読む headless の claude
- QA の書き込み先: 手元の一時 repo と spec のディレクトリの evidence だけ
- デプロイの起動:
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
