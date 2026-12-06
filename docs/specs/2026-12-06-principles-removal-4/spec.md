# no-waiting.md を消して原則のファイルを外し終え、原則の置き場と検査の足し方を CLAUDE.md に書く

- ADR: docs/adr/2026-12-05-principles-removal.md

## 目的
目的の spec（2026-12-05-principles-removal）は、読まれず結果も変えない原則のファイルを外し、原則の置き場と検査の足し方を CLAUDE.md に決める。子 1〜3（PR #345・#347・#350）で、(c) の例外の節を `references/c-exception.md` に移し、asking.md・索引・rules-as-code.md・sessions.md を消した。この子は最後の 1 本で、残る no-waiting.md と、それを指す C の頭の文・transcript.py の docstring を外し、`references/principles/` を無くす。あわせて、pstack との比較で見つけた 2 点（人の発言「2 点も入れて」）を repo の root の CLAUDE.md に書く。12/03 以降に段のファイルを読んだ 23 本のうち、no-waiting.md を開いたのは 1 本だった（人の発言「読むのが前提のフローだったらマズいし 読まなくても想定通り動くのなら無駄」）。

## 要件
- R1: 変えた後の plugin に `references/principles/` のディレクトリは無く、plugin・repo の root の CLAUDE.md・README.md（docs/specs・docs/adr を除く）に、`no-waiting.md` と `references/principles/` の名指しが 0 件である。
- R2: 変えた後の repo の root の CLAUDE.md の「## 原則」は、main に毎回効かせる規則を、いつ当てるかと一緒に hook の本文か skill・agent の説明文に置き、md の中の「読む」の指示の先にだけ置かないことを書く。
- R3: 変えた後の repo の root の CLAUDE.md の「## 開発ルール」は、観測した失敗から検査（テスト・lint・hook）を足すとき、その失敗の実例（記録から再現した入力）で直す前に落ちることを確かめ、PR 本文に実例の出どころを書くことを書く。

## 非目標
- no-waiting.md の中身（自走では人に確認しない・待ちは同時に 1 本・await を止めない・何もしないで起きた回は 1 行の報告）を、hook の判定や別のファイルに移すこと（親の非目標のとおり、読まれずに守られていたので移さずに外す。C の頭の文は、聞かないこと・timer の張り方と止め方を今も書いている）
- R3 を hook・lint で検査すること（親の非目標のとおり、観測した失敗がまだ無い）
- 原則を skill の説明文として置き直すこと（今は置く原則が無い。R2 は今後の置き場の決まりだけ）
- CLAUDE.md の原則の節の行を増やすこと（見出しを含め 5 行以内のテストがある。既存の行に足す）
- 過去の spec・ADR・map.md の記録を書き換えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/references/principles/no-waiting.md（全体）
  - メモ: 消す。ディレクトリも空になって無くなる
- 変える: plugins/spec-autopilot/references/stages/c-build.md:5（全体）
  - メモ: 先頭の「原則の `references/principles/no-waiting.md` に従う。」の 1 文だけを消す。文の残りは変えない
- 変える: plugins/spec-autopilot/scripts/transcript.py:430（done_usage）
  - メモ: docstring から no-waiting.md のパスを外す（「何もしないで起きた回を含む」は残す）
- 変える: plugins/spec-autopilot/tests/context-budget.json:2（全体）
  - メモ: CLAUDE.md の上限を、足した後の字数まで上げる（PR 本文に理由を書く）
- 変える: plugins/spec-autopilot/tests/context-budget.json:34（全体）
  - メモ: no-waiting.md のキーを外す
- 変える: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py:110-121（test_no_confirmation_sentence_lives_only_in_no_waiting_md_and_c_build_points_to_it）
  - メモ: 消す。no-waiting.md の 1 行目と C の頭の文の有無を確かめるテストで、消すファイルの存在を前提にする。段のファイルが指す references の md の実在は test_referenced_files_exist が確かめる
- 変える: plugins/spec-autopilot/tests/test_spec_command.py:37-51（test_every_commands_md_reference_in_commands_stages_and_principles_exists）
  - メモ: 集める先から references/principles を外し、名前・docstring・メッセージを commands と stages に合わせる
- 変える: CLAUDE.md:7（全体）
  - メモ: R2 の決まりを、「要るときに読む構造を保つ」の行に足す
- 変える: CLAUDE.md:13（全体）
  - メモ: R3 の決まりを、TDD の行に足す
- 呼び出し元: なし
- 同じ入力: なし
- 手本: CLAUDE.md:5（原則の節で、決まりと理由を 1 行に書く行）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py plugins/spec-autopilot/tests/test_spec_command.py plugins/spec-autopilot/tests/test_context_budget.py plugins/spec-autopilot/tests/test_handbook_router.py plugins/spec-autopilot/tests/test_main_usage.py -q

## 変えない挙動
- 段のファイルが指す references の md が実在する: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_referenced_files_exist
- 振り分け役の段の見出しと、phase ごとの次に読む段のファイル: plugins/spec-autopilot/tests/test_handbook_router.py::test_router_phase_table_covers_six_phases_and_light_and_every_path_exists
- 文書の字数が上限の中にある: plugins/spec-autopilot/tests/test_context_budget.py::test_every_document_is_within_its_limit
- 字数の上限のキーと対象の md がそろう: plugins/spec-autopilot/tests/test_context_budget.py::test_limits_json_and_targets_have_the_same_names
- CLAUDE.md が原則の節で始まり、5 行以内: plugins/spec-autopilot/tests/test_context_budget.py::test_claude_md_opens_with_a_principles_section_of_at_most_five_lines

## 前提
- 目的に届く: この子で no-waiting.md が消え、`references/principles/` が無くなり、CLAUDE.md に 2 点が入る。子 1〜3 とあわせて親の R1〜R5 に届く。消える中身（待ちは同時に 1 本・await を止めない・何もしないで起きた回は 1 行の報告）は plugin の文から消える（親の ADR の失うもの）
- 運用: main は C の頭の文（聞かない・timer の張り方と止め方）と Stop hook に従って待つ。この repo で plugin を直す人は、毎回の起動で読み込まれる CLAUDE.md の原則と開発ルールで、規則の置き場と検査の足し方を決める。この子は親の最後の子なので、マージの後の /autopilot の 5 本を、この repo の main（利用者が頼んだとき）が runs.jsonl と transcript で読み、待ちの異常（transcript.anomalies）と Stop hook の問いの押し返しの件数を外す前の 5 本と比べる。増えたら、外したファイルを戻す revert の PR を出し、マージは人が決める（親の運用の写し）
  - path: docs/specs/2026-12-05-principles-removal/spec.md:67（親の運用: マージ後の 5 本で比べ、増えたら revert）
  - path: docs/adr/2026-12-05-principles-removal.md:26（Decision）
  - path: plugins/spec-autopilot/references/stages/c-build.md:5（C の頭の文）
  - path: docs/adr/2026-12-05-principles-removal.md:35（Consequences: main は振り分け役と段のファイルだけを読む）
  - 人の発言: 「読むのが前提のフローだったらマズいし 読まなくても想定通り動くのなら無駄」
  - 人の発言: 「2 点も入れて」
- 普通のやり方: 同じ種類の plugin の pstack は、原則を毎回見える skill の一覧に置き、教訓を検査にするときは過去の実際の誤りで落ちることを示させる（親の spec の前提に出典の URL）
- 前提: 親の ADR は選択肢 1（原則のファイルを消し、中身を移さない）を選んだ
  - path: docs/adr/2026-12-05-principles-removal.md:26
- 過去: no-waiting.md は handbook-router の hr-6-principles で手順書から分けて作った（`git log -- plugins/spec-autopilot/references/principles/no-waiting.md` で確かめた）
- 前提: no-waiting.md・`references/principles/` を名指しするのは、c-build.md の 5 行目・transcript.py の 430 行目・context-budget.json の 34 行目・wiring のテスト 2 行・spec_command のテスト 3 行だけ
  - コマンド: `git grep -n -E "no-waiting|references/principles|principles/" -- plugins CLAUDE.md README.md` → c-build 1・transcript 1・budget 1・wiring 2・spec_command 3 の 8 行
- 前提: CLAUDE.md の原則の節は見出しを含め 5 行で、テストの上限に達している。字数は上限 4,283 字に対して 4,267 字
  - path: plugins/spec-autopilot/tests/test_context_budget.py:68-76
  - path: plugins/spec-autopilot/tests/context-budget.json:2
  - コマンド: `python3 -c "print(len(open('CLAUDE.md').read()))"` → 4267

## 作り方
no-waiting.md を消す。c-build.md の 5 行目から先頭の no-waiting.md を指す 1 文だけを消し、transcript.py の done_usage の docstring からパスを外す。context-budget.json から no-waiting.md のキーを外す。wiring の no-waiting のテストは消し、spec_command のテストは集める先から references/principles を外して名前を合わせる。CLAUDE.md は、原則の節の 7 行目（要るときに読む構造を保つ）の末尾に「main に毎回効かせる規則は、いつ当てるかと一緒に hook の本文か skill・agent の説明文に置き、md の中の「読む」の指示の先にだけ置かない」を、13 行目（TDD）の末尾に「観測した失敗から検査（テスト・lint・hook）を足すときは、その失敗の実例（記録から再現した入力）で直す前に落ちることを確かめ、PR 本文に実例の出どころを書く」を足す。行は増やさない。字数が上限を超えるので、CLAUDE.md の上限を足した後の字数に上げ、PR 本文に理由（親の R4・R5 の 2 点を足すため）を書く。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | no-waiting.md を消し、C の頭・docstring・budget・テストの名指しを外す | 全部 |
| R2 | CLAUDE.md の 7 行目に置き場の決まりを足す | 全部 |
| R3 | CLAUDE.md の 13 行目に実例で落ちることを確かめる決まりを足す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | `ls plugins/spec-autopilot/references` と `git grep -n -E "no-waiting\|references/principles" -- plugins CLAUDE.md README.md` を回し、回帰テストのコマンドを回す | principles のディレクトリが無く、grep が 0 件で、テストが全部通る |
| R2 | 手元で実物 | CLAUDE.md の原則の節を読む | 毎回効かせる規則を、いつ当てるかと一緒に hook の本文か skill・agent の説明文に置き、md の「読む」の指示の先にだけ置かないことが書かれている |
| R3 | 手元で実物 | CLAUDE.md の開発ルールを読む | 観測した失敗から足す検査は実例で直す前に落ちることを確かめ、PR 本文に実例の出どころを書くことが書かれている |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: なし（文書の整理と repo の決まりで、機能・不具合・IaC・外部サービス・コードの構造のどれでもない）
- 親 spec: 2026-12-05-principles-removal
- 親の要件: R1、R3、R4、R5
- 想定する脅威: 事故だけ（C の頭の文の残りまで消して、自走の待ち方の決まりが消える）

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境:
- QA の書き込み先:
- デプロイの起動:
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: なし
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
