# 人が承認した目的の spec の子も、spec.md が消えた後に親とのつながりを読める

- ADR: docs/adr/2026-12-07-goal-parent-376.md

## 目的
Issue #376 を直す。目的の spec の子の state.json に親とのつながり（`parent`）を残すのは、相談役 2 段で承認した子だけで、人が `approve --queue` で承認した子は、spec.md が作業ツリーから消える（既定のブランチへ切り替える）と親とのつながりを失う。その子が block の後なら、Stop hook が「子の無い親の要件」として子を作る求めを出し、「本番を戻していない block の間は子を作らない」の判定も素通りする。承認の道を問わず、子の親とのつながりが spec.md の無い作業ツリーでも読めるようにする。人の依頼は「先に #376 を直す」（PR 377 のマージより前に直す）。

## 要件
- R1: 人が `approve --queue`（`--by-advisor` 無し）で承認した子が、本番を戻していない block の記録を持ち、spec.md が作業ツリーから消えたとき、Stop hook は子を作る求めを出さない。
- R2: 人が `approve --queue` で承認した子が done になり、spec.md が作業ツリーから消えたとき、`autopilot.py goal <親>` はその子を、子の `- 親の要件:` の要件の受け持ちとして表に載せ、Stop hook はその要件を子の無い要件として求めない。
- R3: 相談役に断られて state.json に parent を残した子の `- 親の要件:` を直した後に、人が承認したとき、spec.md が消えた後の `autopilot.py goal <親>` は、その子を直した後の要件の受け持ちとして載せ、直す前の要件の受け持ちとしては載せない。
- R4: `light.py approve` で始めた子の spec.md が作業ツリーから消えたとき、`autopilot.py goal <親>` はその子を、子の `- 親の要件:` の要件の受け持ちとして表に載せる。
- R5: block の後に子の `- 親の要件:` を直して `--queue` 無しで承認し直したとき（`approve --by` と `approve --by-advisor` の両方）、spec.md が消えた後の `autopilot.py goal <親>` は、その子を直した後の要件の受け持ちとして載せ、直す前の要件の受け持ちとしては載せない。

## 非目標
- この版より前に承認され、state.json に parent の無い子の移行（spec.md のあるブランチに切り替えれば、今のとおり spec.md から読む）
- `goal.remaining` の、読めない子を飛ばす既定を、止める向きに変えること（ADR に退けた理由を書く）
- PR 377 が足した、Stop hook の goal_demand の queued の条件を狭めること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1089-1117（cmd_approve）
  - メモ: 1107 行目の断った子の道と、1112 行目の child の条件を、承認の道を問わない形にする
- 変える: plugins/spec-autopilot/scripts/light.py:51-89（cmd_approve）
- 変える: plugins/spec-autopilot/scripts/goal.py:187-199（parent_record、remember_parent）
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1458
  - メモ: approve の parser
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1501
  - メモ: main が cmd_approve を名前で引く
- 呼び出し元: plugins/spec-autopilot/scripts/light.py:99
  - メモ: main が cmd_approve を呼ぶ
- 別の実装: plugins/spec-autopilot/scripts/goal.py:172-184
  - メモ: state.json の parent を読む側。変えない
- 同じ入力: parent、PARENT、PARENT_REQS
- 手本: plugins/spec-autopilot/tests/test_goal_block.py:98-102（本番を戻していない block の間は求めない）
- 手本: plugins/spec-autopilot/tests/test_goal_block.py:319-327（断られた子の spec.md が消えた後も受け持ちに数える）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_goal_child.py plugins/spec-autopilot/tests/test_goal_block.py plugins/spec-autopilot/tests/test_goal_stop.py plugins/spec-autopilot/tests/test_goal_command.py plugins/spec-autopilot/tests/test_light.py -q -n auto

## 変えない挙動
- 相談役 2 段で承認した子の spec.md が消えた後も、次の子の承認が通る: plugins/spec-autopilot/tests/test_goal_block.py::test_second_child_needs_its_own_consultation_after_the_first_child_spec_md_is_gone
- 断られた子の spec.md が消えた後も、その子を受け持ちに数える: plugins/spec-autopilot/tests/test_goal_block.py::test_goal_command_counts_the_child_the_advisor_refused_as_the_owner_of_its_requirement_after_its_spec_md_is_gone
- 本番を戻した block の後は、子を作る求めを出す: plugins/spec-autopilot/tests/test_goal_block.py::test_stop_does_not_demand_a_child_while_a_blocked_child_left_production_unreverted
- spec.md が読める子は spec.md から親を読む: plugins/spec-autopilot/tests/test_goal_stop.py::test_stop_does_not_demand_when_every_requirement_has_a_done_or_blocked_child

## 前提
- 目的に届く: 要件を全部満たすと、この版より後に承認した子は、承認の道を問わず spec.md の無い作業ツリーでも親とのつながりを読める。この版より前に承認した子は届かない（非目標）
- 運用: 目的の spec を回す main が、子を `approve --queue`・`approve --queue --by-advisor`・`light.py approve` のどれで承認しても、承認が parent を書く。人の手順は変わらない
  - 人の発言: 「先に #376 を直す」
  - path: plugins/spec-autopilot/scripts/autopilot.py:1112（今は child の条件の承認だけが parent を書く）
- 普通のやり方: 作業ツリーを切り替えても消えてはいけない実行の記録は、git が追わない場所に置く（この repo でも state.json を追わない）
- 過去: commit 55e4d3b5（Issue #290・#292、spec docs/specs/2026-12-04-goal-block-continue）が parent の記録を足し、相談役 2 段の子の道にだけ入れた。人の承認の子は、Issue #370 の直しの PR の独立レビューが見つけ、#376 に残した（`git log -S parent_record` と gh issue view 376 で確かめた）
- 前提: 子の親とのつながりは、spec.md があれば spec.md から、無ければ state.json の parent から読む
  - path: plugins/spec-autopilot/scripts/goal.py:172-184
- 前提: 受け持ちの表と残りは、親とのつながりが読めない子を飛ばす
  - path: plugins/spec-autopilot/scripts/goal.py:262-264
- 前提: state.json は git が追わないので、ブランチを切り替えても作業ツリーに残る
  - path: docs/specs/.gitignore:1
- 前提: Stop hook の子を作る求めは goal.remaining の子の無い要件から出る
  - path: plugins/spec-autopilot/hooks/stop.py:486
- 前提: 人の承認の子は、spec.md が消えると parent を持たない（parent を書くのは相談役 2 段の子の承認と断った子の道だけ）
  - path: plugins/spec-autopilot/scripts/autopilot.py:1100（child の条件は --by-advisor と --queue の両方）
  - path: plugins/spec-autopilot/scripts/autopilot.py:1107
  - path: plugins/spec-autopilot/scripts/autopilot.py:1112

## 作り方
承認の全部の道（`approve` の child の道・人の `--queue` つきと `--queue` 無しの承認・block の後の承認し直し〔`--by` と `--by-advisor`〕・断られた子の道、`light.py approve`）で、子の spec.md の `- 親 spec:`（1 行）と `- 親の要件:`（`R1、R2` の形の 1 行）が読めれば state.json の parent をその値で書き直し、読めなければ parent を消す。goal.py の parent_record と remember_parent を、この 1 つの関数にまとめる（書き込みは呼ぶ側の save に任せ、断られた子の道だけ自分で save する）。読む側（child_link・cover・remaining）は変えない。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 人の承認の道でも parent を書くので、spec.md が消えた後も cover が子を表に載せ、unreverted の判定が子を見る | 全部 |
| R2 | 人の承認の道でも parent を書くので、cover が done の子を受け持ちに載せる | 全部 |
| R3 | 承認のたびに spec.md の今の値で parent を書き直すので、断られたときの古い要件が残らない | 全部 |
| R4 | light.py approve でも同じ関数で parent を書く | 全部 |
| R5 | cmd_approve の書き込みを `--queue` の分かれ道より前に置くので、承認し直しでも spec.md の今の値で書き直す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の repo で目的の spec と子を作り、子を人の `approve --queue` で承認し、block（本番を戻していない記録つき）にし、spec.md を消して Stop hook を回す。テストにも足す | Stop hook の decision が block でない |
| R2 | 手元で実物 | 同じく子を done にし、spec.md を消して `autopilot.py goal <親>` と Stop hook を回す | 表に `R1: <子>（done）` が出て、`R1: 子なし` が出ない。Stop hook が R1 を求めない |
| R3 | 手元で実物 | 子を相談役に断らせ（`- 親の要件: R1`）、`R2` に直して人が承認し、spec.md を消して `autopilot.py goal <親>` を回す | 表の R2 にその子が載り、R1 には載らない |
| R4 | 手元で実物 | 子を `light.py approve` で始め、spec.md を消して `autopilot.py goal <親>` を回す | 表の子の要件にその子が載る |
| R5 | 手元で実物 | 子を承認して block にし、`- 親の要件:` を R1 から R2 に直して `approve --by` で承認し直し、spec.md を消して `autopilot.py goal <親>` を回す（`--by-advisor` はテストで確かめる） | 表の R2 にその子が載り、R1 には載らない |

- 目的の確かめ: R1

## 制約
- 予算: 90 分
- 大きさ: M
- playbook: bug-fix

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境:
- QA の書き込み先:
- デプロイの起動: なし（マージした commit で QA）
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
