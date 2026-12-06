# 読まれず結果も変えない原則のファイルを外し、原則の置き場と検査の足し方を決める

- ADR: docs/adr/2026-12-05-principles-removal.md

## 目的
/autopilot の振り分け役は「人に問う・示す・待つ・規則を足す・セッションを分ける前に原則の索引を読む」と書き、段のファイルも原則のファイルを指している。しかし 12/03 以降に段のファイルを読んだ 23 本のうち、索引を開いたのは 10 本、no-waiting.md は 1 本だけだった。それでも想定どおりに動いているのは、要る中身の多く（人に問う範囲・問いの形・自走中に人に確認しないこと・待つときの timer）を、SessionStart の hook の本文と Stop hook がすでに担っているからである。hook が担っていないもの（待ちは同時に 1 本・`overnight.py await` を止めない・何もしないで起きた回は 1 行の報告、セッションを分ける 5 つの場合、判定は CLI と hook の文に従う）は、外すと plugin の文から消える。これらも読まれていなかった（no-waiting.md・sessions.md・rules-as-code.md を開いたのは各 1 本）。人の発言「読むのが前提のフローだったらマズいし 読まなくても想定通り動くのなら無駄」のとおり、読まれても読まれなくても結果が変わらないファイルを外し、手順書の読む量と写しのずれを減らす。あわせて、pstack との比較で見つけた 2 点（人の発言「2 点も入れて」）を、この repo を直すときの決まりにする。1 つは、毎回効かせる規則を md の奥ではなく毎回見える場所に置くこと。もう 1 つは、観測した失敗から足す検査が、その失敗の実例で落ちることを確かめること。

## 要件
- R1: 変えた後の plugin に `references/principles/` のディレクトリは無く、plugin・repo の root の CLAUDE.md・README.md（docs/specs・docs/adr の過去の記録を除く）に、消した 4 本（index.md・no-waiting.md・rules-as-code.md・sessions.md）と `references/principles/` の名指しが 0 件である。
- R2: 変えた後も、asking.md の「(c) の例外: 守りの側に強めるだけの直し」の節の本文は変わらずに plugin に残り、SessionStart の hook が出す相談役の規則・C の頭・plugin の README が (c) の例外の置き場として指すパスは、どれも実在してその節を持つ。
- R3: 変えた後の手順書（振り分け役と段のファイル）は、原則の索引を読む指示と、消したファイルを指す文を持たず、人に問う範囲を指すときは SessionStart の相談役の規則を指す。
- R4: repo の root の CLAUDE.md の「## 原則」は、main に毎回効かせる規則を、いつ当てるかと一緒に hook の本文か skill・agent の説明文に置き、md の中の「読む」の指示の先にだけ置かないことを書く。
- R5: repo の root の CLAUDE.md の「## 開発ルール」は、観測した失敗から検査（テスト・lint・hook）を足すとき、その失敗の実例（記録から再現した入力）で直す前に落ちることを確かめ、PR 本文に実例の出どころを書くことを書く。

## 非目標
- SessionStart の相談役の規則の本文（(a)(b)(c) の範囲・相談の決め方）と、Stop hook の判定を変えること
- `commands/spec.md` の「## 問いの書き方」と `references/advisor-rule.md` の中身を変えること
- 消した原則の中身（待ちの決まり・セッションの分け方）を、hook の判定や別のファイルに移すこと（読まれずに守られていたので、移さずに外す）
- 原則を skill の説明文として置き直すこと（今は置く原則が無い。R4 は今後の置き場の決まりだけ）
- 原則の名指し（返事でどの原則を当てたかを書かせる決まり）を足すこと
- R5 を hook・lint で検査すること（観測した失敗がまだ無い）
- 過去の spec・ADR・map.md の記録を書き換えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/references/principles/index.md（全体）
  - メモ: 消す
- 変える: plugins/spec-autopilot/references/principles/no-waiting.md（全体）
  - メモ: 消す
- 変える: plugins/spec-autopilot/references/principles/rules-as-code.md（全体）
  - メモ: 消す
- 変える: plugins/spec-autopilot/references/principles/sessions.md（全体）
  - メモ: 消す
- 変える: plugins/spec-autopilot/references/principles/asking.md（全体）
  - メモ: 7〜17 行目の節を c-exception.md へ移し、ファイルを消す
- 新規: plugins/spec-autopilot/references/c-exception.md
- 変える: plugins/spec-autopilot/hooks/session_start.py:28（ASKING_FILE）
- 変える: plugins/spec-autopilot/commands/autopilot.md:32（全体）
- 変える: plugins/spec-autopilot/references/stages/prepare-a.md:30（全体）
- 変える: plugins/spec-autopilot/references/stages/return.md:24（全体）
- 変える: plugins/spec-autopilot/references/stages/c-build.md:5（全体）
- 変える: plugins/spec-autopilot/scripts/transcript.py:430（全体）
- 変える: plugins/spec-autopilot/tests/context-budget.json:33-37（全体）
- 変える: plugins/spec-autopilot/tests/test_handbook_router.py:39-66（test_router_keeps_the_stage_headings_and_the_index_line、test_every_stage_and_principle_file_is_named_by_the_router_or_the_index、test_principles_index_points_at_five_existing_targets、test_rules_as_code_points_at_the_repo_map_that_exists）
- 変える: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py:117-155（test_asking_range_sentence_lives_only_in_asking_md_and_a2_and_return_point_to_it、test_no_confirmation_sentence_lives_only_in_no_waiting_md_and_c_build_points_to_it、test_map_has_a_row_for_each_moved_hr6_sentence_with_an_existing_destination）
- 変える: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py:281-287（test_session_start_points_to_the_asking_file_with_the_c_exception）
- 変える: plugins/spec-autopilot/tests/test_spec_command.py:37-48（test_every_commands_md_reference_in_commands_stages_and_principles_exists）
- 変える: plugins/spec-autopilot/README.md:43（全体）
  - メモ: (c) の例外の指し先を新しい置き場に替える
- 変える: CLAUDE.md:5-8（全体）
- 変える: CLAUDE.md:13（全体）
- 呼び出し元: plugins/spec-autopilot/hooks/session_start.py:36
  - メモ: ADVISE の本文が ASKING_FILE のパスを埋め込む
- 同じ入力: なし
- 手本: plugins/spec-autopilot/references/advisor-rule.md:1（references の直下に置く、hook が名指しする手順のファイル）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_handbook_router.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py plugins/spec-autopilot/tests/test_spec_command.py plugins/spec-autopilot/tests/test_context_budget.py plugins/spec-autopilot/tests/test_ladder_setup.py -q

## 変えない挙動
- 振り分け役の段の見出しと、phase ごとの次に読む段のファイル: plugins/spec-autopilot/tests/test_handbook_router.py::test_router_phase_table_covers_six_phases_and_light_and_every_path_exists
- commands/・references/stages/ の md が書く `commands/<x>.md` の参照が実在する: plugins/spec-autopilot/tests/test_spec_command.py::test_every_commands_md_reference_in_commands_stages_and_principles_exists
- hooks.json が指すスクリプトが実在する: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_hooks_json_points_to_existing_scripts
- 文書の字数が上限の中にある: plugins/spec-autopilot/tests/test_context_budget.py::test_every_document_is_within_its_limit
- CLAUDE.md が原則の節で始まり、5 行以内: plugins/spec-autopilot/tests/test_context_budget.py::test_claude_md_opens_with_a_principles_section_of_at_most_five_lines

## 前提
- 目的に届く: 外すファイルは読まれた本数が少なく、要る中身の多くは hook と判定のコードに既にあるので、外しても main の振る舞いは変わらない見込み。hook が担っていない決まり（待ちは同時に 1 本・await を止めない・何もしないで起きた回は 1 行、セッションを分ける 5 つの場合、判定は CLI と hook の文に従う）は文から消える。振る舞いが変わらないかは、マージ後の run でしか分からない
- 運用: この repo で plugin を直す人（main を含む）が、CLAUDE.md の原則と開発ルールを読んで、規則の置き場と検査の足し方を決める。CLAUDE.md は毎回の起動で読み込まれる。外した後の確かめは、最後の子のマージの後の /autopilot の 5 本を、この repo の main（利用者が頼んだとき）が runs.jsonl と transcript で読み、待ちの異常（transcript.anomalies）と Stop hook の問いの押し返しの件数を外す前の 5 本と比べる。増えたら、外したファイルを戻す revert の PR を出し、マージは人が決める
  - path: docs/adr/2026-12-02-handbook-router.md:31（マージ後の 5 本で旧版と比べ、悪くなったときだけ戻す、の前例）
  - path: CLAUDE.md:31（runs.jsonl で最初の 5 本を読む進め方）
  - 人の発言: 「読むのが前提のフローだったらマズいし 読まなくても想定通り動くのなら無駄」
  - 人の発言: 「2 点も入れて」
- 普通のやり方: 同じ種類の plugin の pstack は、原則を毎回見える skill の一覧に置き、教訓を検査にするときは過去の実際の誤りで落ちることを示させる（下の前提に出典）
- 前提: pstack（Cursor 向けの pstack を Claude Code に移した michael-denyer/pstack-claude）は、原則を 1 つずつ skill にし、説明文に「Apply when …」を書いて、harness が毎回並べる skill の一覧で適用の条件を見せる。教訓を検査にする `/correct` は、足した検査が過去の実際の誤りで落ちることを示させる
  - URL: https://raw.githubusercontent.com/michael-denyer/pstack-claude/main/README.md
  - URL: https://deepwiki.com/michael-denyer/pstack-claude
- 過去: 原則のファイルは handbook-router の目的の spec（hr-6-principles・hr-6b-router）で手順書から分け、long-session-principle で sessions.md を足した。handbook-router の ADR は「マージ後の 5 本で旧版と比べ、悪くなったときだけ戻す」と決めた（`git log -- plugins/spec-autopilot/references/principles` と docs/adr/2026-12-02-handbook-router.md で確かめた）
- 前提: 12/03 以降の /autopilot の transcript で、段のファイルを開いたのは 23 本、原則の索引は 10 本、asking.md は 7 本、no-waiting.md・rules-as-code.md・sessions.md は各 1 本
  - コマンド: `python3（~/.claude/projects の 12/03 以降の transcript で、Read と cat・sed・head の Bash が開いた references/stages・references/principles の md をセッションごとに数える）` → 段 23・索引 10・asking 7・no-waiting 1・rules-as-code 1・sessions 1
- 前提: SessionStart の hook の相談役の規則は、人に問う 3 つの場合と問いの 3 行の形を毎回の起動で入れ、(c) の例外は asking.md のパスを直接指す
  - path: plugins/spec-autopilot/hooks/session_start.py:28（ASKING_FILE）、plugins/spec-autopilot/hooks/session_start.py:36（ADVISE の (c) の例外の文）
- 前提: Stop hook は、自走中は完了の検査が通るか確認待ちにするまで turn を終えさせず、background の agent を待つときは生きている timer を求め、問いの行には 3 行の形を求める
  - path: plugins/spec-autopilot/hooks/stop.py:1-27（docstring の止める・放す条件）
- 前提: (c) の例外は、ADR と spec に使った記録が 0 件
  - コマンド: `git grep -c "(c) の例外: " origin/main -- docs/adr docs/specs` → 0 件
- 前提: CLAUDE.md の字数は上限 4,283 字に対して 4,267 字
  - path: plugins/spec-autopilot/tests/context-budget.json:2
  - コマンド: `python3 -c "print(len(open('CLAUDE.md').read()))"` → 4267

## 作り方
索引と、待ち・規則は仕組み・セッションの 3 本の原則のファイルを消す。asking.md は、hook が指す「(c) の例外」の節だけを `references/c-exception.md` に本文を変えずに移して消し、hook の ASKING_FILE・c-build.md の C の頭・plugin の README の (c) の例外の指し先をその path に替える。振り分け役の索引の行と、c-build.md の no-waiting.md を指す文を消し、prepare-a.md と return.md の人に問う範囲の指し先を SessionStart の相談役の規則にする。asking.md のほかの節（人に問う範囲・問う文の書き方の指し先）は、hook の本文と `commands/spec.md` の写しなので移さない。消したファイルを名指しするテストは、消したファイルの存在を前提にする部分を外し、R1・R2 を確かめる形（plugin の md・py に `references/principles/` の名指しが無い、hook が指す c-exception.md が実在する）に置き換える。CLAUDE.md は、原則の節の「要るときに読む構造を保つ」の行に毎回効かせる規則の置き場を足し、TDD の行に実例で落ちることを確かめる決まりを足す。字数の上限に収まらなければ上限を上げ、PR 本文に理由を書く。

変えるファイルが 13 本で大きさ L になるので、目的の spec として 1 回承認し、承認の後に M の子 3 本に分ける（見込み: (1) (c) の例外の節を c-exception.md へ移し、hook・C の頭・README の指し先を替える〔R2。変える 5 本〕、(2) asking.md と索引を消し、振り分け役・A の 2・人に戻るときの指し先を直す〔R1・R3 の一部。変える 5 本〕、(3) no-waiting.md・rules-as-code.md・sessions.md を消し、transcript.py の docstring と CLAUDE.md を直す〔R1 の残り・R4・R5。変える 5 本〕）。子は 1 本ずつマージしてから次を書く。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 4 本と asking.md を消し、名指しする md・py・json・テストを直し、名指しが無いことをテストで確かめる | 全部 |
| R2 | (c) の例外の節を c-exception.md へ本文を変えずに移し、hook・C の頭・README の指し先を替え、実在をテストで確かめる | 全部 |
| R3 | 振り分け役の索引の行と c-build.md の文を消し、prepare-a.md・return.md の指し先を相談役の規則に替える | 全部 |
| R4 | CLAUDE.md の原則の節の 3 行目に置き場の決まりを足す | 全部 |
| R5 | CLAUDE.md の TDD の行に、実例で落ちることを確かめ PR 本文に出どころを書く決まりを足す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | `ls plugins/spec-autopilot/references` と、`git grep -n -E "references/principles\|principles/(index\|no-waiting\|rules-as-code\|sessions\|asking)" -- plugins CLAUDE.md README.md` を回す | principles のディレクトリが無く、grep が 0 件 |
| R2 | 手元で実物 | SessionStart の hook を手元の repo で起動して出力を取り、相談役の規則・c-build.md・plugin の README が (c) の例外として指すパスを `ls` し、そのファイルの節と base の asking.md の (c) の例外の節を diff する | 指すパスがどれも実在し、節の本文の差分が 0 |
| R3 | 手元で実物 | 振り分け役・prepare-a.md・return.md・c-build.md の該当の行を読み、回帰テストのコマンドを回す | 索引の行と原則を指す文が無く、A の 2 と人に戻るときが相談役の規則を指し、テストが全部通る |
| R4 | 手元で実物 | CLAUDE.md の原則の節を読む | 毎回効かせる規則を、いつ当てるかと一緒に hook の本文か skill・agent の説明文に置き、md の「読む」の指示の先にだけ置かないことが書かれている |
| R5 | 手元で実物 | CLAUDE.md の開発ルールを読む | 観測した失敗から足す検査は実例で直す前に落ちることを確かめ、PR 本文に実例の出どころを書くことが書かれている |

- 目的の確かめ: R1

## 制約
- 予算: 90 分
- 大きさ: L
- playbook: なし（文書と hook が指すパスの整理で、機能・不具合・IaC・外部サービス・コードの構造のどれでもない）
- 想定する脅威: 事故だけ（原則を外すことで、hook と判定のコードが担っていない規則が黙って消える）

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
