# asking.md を消し、A の 2 と人に戻るときの問う範囲の指し先を SessionStart の相談役の規則にする

- ADR: docs/adr/2026-12-05-principles-removal.md

## 目的
目的の spec（2026-12-05-principles-removal）は、読まれず結果も変えない原則のファイルを外す。子 1（PR #345）で、hook が指す (c) の例外の節は `references/c-exception.md` に移った。asking.md に残る中身は、人に問う範囲（SessionStart の hook の相談役の規則の (a)(b)(c) と、句 1 つを除いて同じ文）と、問う文の書き方の指し先（`commands/spec.md`）だけで、どちらも hook の本文と spec.md の写しである。この子は asking.md を消し、A の 2 と人に戻るときが人に問う範囲として SessionStart の相談役の規則を指すようにする（人の発言「読むのが前提のフローだったらマズいし 読まなくても想定通り動くのなら無駄」）。

## 要件
- R1: 変えた後の plugin に `references/principles/asking.md` は無く、plugin・repo の root の CLAUDE.md・README.md（docs/specs・docs/adr を除く）に `principles/asking.md` の名指しが 0 件である。
- R2: 変えた後の A の 2（prepare-a.md）と人に戻るとき（return.md）は、人に問う範囲を指すとき SessionStart の相談役の規則を指し、消したファイルを指さない。

## 非目標
- 原則の索引（index.md）を消すこと・振り分け役の索引の行を消すこと（次の子で扱う。この子では索引から asking.md の行だけを外す）
- no-waiting.md・rules-as-code.md・sessions.md と、それを指す文を変えること（後の子で扱う）
- SessionStart の相談役の規則の本文と、`commands/spec.md` の「## 問いの書き方」を変えること
- asking.md の中身を別のファイルに移すこと（(c) の例外の節は子 1 で移した。残りは hook と spec.md の写し）。asking.md にだけある句「答えで作るものが変わる問いに限る」は hook に足さずに消える（hook は 3 つの種類に当たらない問いは問わずに進むと書いており、asking.md を開いたのは 23 本中 7 本だった）
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/references/principles/asking.md（全体）
  - メモ: 消す
- 変える: plugins/spec-autopilot/references/principles/index.md:5（全体）
  - メモ: asking.md の行だけを消す
- 変える: plugins/spec-autopilot/references/stages/prepare-a.md:30（全体）
  - メモ: 「人に問う範囲は原則の `references/principles/asking.md` に従う」を SessionStart の相談役の規則を指す文にする
- 変える: plugins/spec-autopilot/references/stages/return.md:24（全体）
  - メモ: 「原則の `references/principles/asking.md` の範囲」を SessionStart の相談役の規則を指す文にする
- 変える: plugins/spec-autopilot/tests/context-budget.json:34（全体）
  - メモ: asking.md のキーを消す
- 変える: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py:117-127（test_asking_range_sentence_lives_only_in_asking_md_and_a2_and_return_point_to_it）
- 変える: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py:144-154（test_map_has_a_row_for_each_moved_hr6_sentence_with_an_existing_destination）
  - メモ: 消す。過去の記録の map.md の行き先（principles/asking.md・no-waiting.md）を、行き先のファイルの実在で確かめるテストで、行き先を消すと必ず落ちる。map.md は書き換えない
- 変える: plugins/spec-autopilot/tests/test_handbook_router.py:54-60（test_principles_index_points_at_five_existing_targets）
- 呼び出し元: なし
- 同じ入力: なし
- 手本: plugins/spec-autopilot/references/stages/b-agree.md:16（SessionStart の相談役の規則を名指しで指す段のファイルの文）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py plugins/spec-autopilot/tests/test_context_budget.py plugins/spec-autopilot/tests/test_handbook_router.py plugins/spec-autopilot/tests/test_spec_command.py -q

## 変えない挙動
- 振り分け役の段の見出しと、phase ごとの次に読む段のファイル: plugins/spec-autopilot/tests/test_handbook_router.py::test_router_phase_table_covers_six_phases_and_light_and_every_path_exists
- 段と原則のファイルが振り分け役か索引に名指しされる: plugins/spec-autopilot/tests/test_handbook_router.py::test_every_stage_and_principle_file_is_named_by_the_router_or_the_index
- commands/・references/stages/・principles の md が書く `commands/<x>.md` の参照が実在する: plugins/spec-autopilot/tests/test_spec_command.py::test_every_commands_md_reference_in_commands_stages_and_principles_exists
- 文書の字数が上限の中にある: plugins/spec-autopilot/tests/test_context_budget.py::test_every_document_is_within_its_limit
- 字数の上限のキーと対象の md がそろう: plugins/spec-autopilot/tests/test_context_budget.py::test_limits_json_and_targets_have_the_same_names
- hook が指す (c) の例外のファイルが実在して節を持つ: plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py::test_session_start_points_to_c_exception_file_with_the_c_exception

## 前提
- 目的に届く: この子で asking.md は消え、A の 2 と人に戻るときは hook の規則を指す。索引と残り 3 本の原則のファイルは後の子で消すので、親の目的にはこの子だけでは届かない
- 運用: SessionStart の hook が毎回の起動で、人に問う範囲（(a)(b)(c)）と問いの 3 行の形を相談役の規則として入れ、main は A の 2 と人に戻るときにそれに従う
  - path: plugins/spec-autopilot/hooks/session_start.py:36（ADVISE の人に問う範囲の文）
  - 人の発言: 「読むのが前提のフローだったらマズいし 読まなくても想定通り動くのなら無駄」
- 普通のやり方: 段のファイルは、hook が毎回入れる規則を「SessionStart の相談役の規則」と名指しして指す（b-agree.md の 16 行目と、prepare-a.md・return.md の同じ行の後半がすでにそう書いている。下の前提）
- 前提: prepare-a.md の 30 行目は、後半ですでに「SessionStart の相談役の規則の検証役」を名指ししている
  - path: plugins/spec-autopilot/references/stages/prepare-a.md:30
- 前提: return.md の 24 行目は、後半ですでに「SessionStart の相談役の規則で決める」と書いている
  - path: plugins/spec-autopilot/references/stages/return.md:24
- 過去: asking.md は handbook-router の hr-6-principles で手順書から分けて作り、子 1（PR #345）で (c) の例外の節を c-exception.md へ写した（`git log -- plugins/spec-autopilot/references/principles/asking.md` で確かめた）
- 前提: asking.md を名指しするのは、索引の 5 行目・prepare-a.md の 30 行目・return.md の 24 行目・context-budget.json の 34 行目・wiring のテスト 3 行だけ（handbook_router のテストは 57 行目で名前を "asking" から組み立てる）
  - コマンド: `git grep -n "asking\.md" -- plugins CLAUDE.md README.md` → index 1・prepare-a 1・return 1・budget 1・wiring 3 の 7 行
- 前提: asking.md の「## 人に問う範囲」の文は、SessionStart の hook の相談役の規則の (a)(b)(c) の文と、末尾の句「答えで作るものが変わる問いに限る」を除いて同じ中身である（hook は代わりに、spec を承認するかの問いが (c) に当たることを足している）
  - path: plugins/spec-autopilot/references/principles/asking.md:5
  - path: plugins/spec-autopilot/hooks/session_start.py:33-34

## 作り方
asking.md を消す。索引から asking.md の行を外す。prepare-a.md の 30 行目は「人に問う範囲は SessionStart の相談役の規則（(a)(b)(c)）に従う」に、return.md の 24 行目は「SessionStart の相談役の規則の (a)(b)(c) に当たる点だけにする」に、指し先だけを替える（文の残りは変えない）。context-budget.json から asking.md のキーを消す。wiring のテストは、asking.md を読む部分と使わなくなる定数 ASKING_SENTENCE を外し、段のファイルが書く `references/...md` のパスが全部実在することを突き合わせる形にする（語や文の有無だけを assert しない。「規則を指す」側は QA で読んで確かめる）。PR 本文には、asking.md にだけあった句が消えることと、map のテストを消した理由を 1 行ずつ書く。handbook_router の索引のテストは、期待する名指しから asking を外す。wiring の map のテスト（過去の記録の map.md の行き先の実在を確かめる）は、行き先を消すと必ず落ちるので消す（map.md は書き換えない）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | asking.md を消し、索引・budget・テストの名指しを外す | 全部 |
| R2 | prepare-a.md・return.md の指し先を SessionStart の相談役の規則に替え、wiring のテストで確かめる | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | `ls plugins/spec-autopilot/references/principles` と `git grep -n "principles/asking" -- plugins CLAUDE.md README.md` を回す | asking.md が無く、grep が 0 件 |
| R2 | 手元で実物 | prepare-a.md の 30 行目と return.md の 24 行目を読み、回帰テストのコマンドを回す | 2 行とも人に問う範囲として SessionStart の相談役の規則を指し、消したファイルを指さず、テストが全部通る |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: なし（文書の指し先の整理で、機能・不具合・IaC・外部サービス・コードの構造のどれでもない）
- 親 spec: 2026-12-05-principles-removal
- 親の要件: R3
- 想定する脅威: 事故だけ（指し先を替え損ねて、段のファイルが無いファイルを指す）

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
