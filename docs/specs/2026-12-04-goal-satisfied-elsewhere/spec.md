# 目的の spec の要件を、別の PR で満たしたと記録して親を done にする

- ADR: docs/adr/2026-12-04-goal-satisfied-elsewhere.md

## 目的
Issue #247。目的の spec（`approve --goal` で承認した親）は、`autopilot.py goal <親>` で、親の要件ごとに受け持つ子が全部 done なら done になる。子の中身が別の spec の PR で先に main に入るなど、人が子を進めないと決めたとき、`goal` にはそれを記録する道が無く、ERROR で止まる。cut-needless-approvals では、R7 の子 cna-8 が別の spec の PR 229 と同じ中身だった。人が「cna-8 は main に入ったから取り下げて」「R7 は PR 229 で満たしたとして親を done にして」と決めたが、main は `goal` と同じ判定を手で当て、state.json に `satisfied_elsewhere` を手で書き、セッションの記録から外し、runs.jsonl に手で記録して done にした（docs/adr/2026-12-01-cut-needless-approvals.md の「親を done にした経緯」）。手で写すと、判定や記録の抜け（runs.jsonl・区切りのメモの後始末）が起きうる。人が決めたときに、`goal` 自身がその決定を記録して親を done にできるようにする。

## 要件
- R1: 人の発言の後に `autopilot.py goal <親> --satisfied R<n> --by "<どこで満たしたか>"` を打つとき、goal は R<n> を受け持つ子が done でなくても（R<n> を受け持つ子が無くても）R<n> を ERROR にせず、ほかの要件を今までどおり判定し、通れば親を done にし、別の PR で満たした要件と `--by` の文を親の記録に残し、受け持ちの表の R<n> の行に「別の PR で満たした（<--by の文>）」を出す。`--satisfied` は何本でも並べられる。
- R2: R1 で親を done にするとき、受け持つ親の要件が全部 `--satisfied` に挙がった、done でない子（取り下げる子）を、このセッションの spec の記録から外し、取り下げた子の名前を出力に出す（子の spec・state.json は消さない）。親を done にしないときは、記録から何も外さない。
- R3: `--satisfied` を付けた goal を、目的の承認（`approve --goal`）の後に人の発言が無いときに打つと、goal は何も書かずに止まり、人に示して返事を受けてから打つよう言う。
- R4: `--satisfied` に親の `## 要件` に無い番号を渡すと、goal は ERROR にして何も書かない。`--satisfied` を付けて `--by` が無いと、引数の誤りで止まる。
- R5: `--satisfied` を付けずに、子が done でない要件で goal が ERROR になるとき、ERROR の文に、人が別の PR で満たしたと決めたなら `--satisfied R<n> --by "<どこで満たしたか>"` を付けて打ち直す道を添える。

## 非目標
- 子の取り下げだけを記録する別のコマンド（取り下げは、受け持つ要件を全部 `--satisfied` に挙げたときだけ起きる）
- ほかのセッションの記録から子を外すこと
- 取り下げた子に依る（`- 依る spec:`）後の子の扱い（目的の spec の子は、範囲がマージ以上なら依る spec の行を書かない）
- 手順書（prepare-a.md の目的の spec の項）の文を変えること（道は R5 の ERROR の文で示す）
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/goal.py:275-326（cmd）
  - メモ: --satisfied の要件を ERROR から外し、satisfied_elsewhere を残し、取り下げる子を記録から外す。子が done でない ERROR の文に道を添える
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1433-1487（main）
  - メモ: goal の引数に --satisfied（何本でも）と --by を足し、--satisfied があれば目的の承認の後の人の発言を require_user_after で確かめてから goal.cmd を呼ぶ（goal.py は autopilot.py を import しない決まりがテストにある）
- 変える: plugins/spec-autopilot/tests/test_autopilot_r3_equivalence.py:76-80（test_main_dispatches_each_subcommand_like_before）
  - メモ: 前の main と引数を比べるときに外す引数に、goal の satisfied（None が既定）と by を足す（意図して足した引数。lint の goal・queue と同じ扱い）
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1481
- 別の実装: plugins/spec-autopilot/scripts/goal.py:256-272
  - メモ: 親が done になれば対象の外になるので変えない
- 同じ入力: satisfied_elsewhere
- 手本: plugins/spec-autopilot/scripts/autopilot.py:231-260（require_user_after。人の発言の門）
- 手本: plugins/spec-autopilot/scripts/session.py:58-73（release。セッションの記録から外す）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_goal_done.py plugins/spec-autopilot/tests/test_goal_command.py plugins/spec-autopilot/tests/test_goal_block.py plugins/spec-autopilot/tests/test_goal_stop.py plugins/spec-autopilot/tests/test_goal.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_autopilot_r3_equivalence.py -q -n auto

## 変えない挙動
- 要件が全部 done の子を持てば親を done にする: plugins/spec-autopilot/tests/test_goal_done.py::test_goal_marks_the_parent_done_when_every_requirement_has_a_done_child
- --satisfied が無ければ、done でない子を挙げて止める: plugins/spec-autopilot/tests/test_goal_done.py::test_goal_refuses_while_a_child_is_not_done_and_names_it
- --satisfied が無ければ、子の無い要件で止める: plugins/spec-autopilot/tests/test_goal_done.py::test_goal_refuses_a_requirement_no_child_takes
- 手順書の goal の呼び出しが argparse で読める: plugins/spec-autopilot/tests/test_goal_command.py::test_goal_procedure_invocations_parse_with_the_real_argparse

## 前提
- 目的に届く: 人が別の PR で満たしたと決めた要件は、goal が記録して親を done にし、受け持つ子をこのセッションの行列から外す。ほかのセッションの記録に残る子と、取り下げた子に依る後の子は扱わない（非目標）
- 運用: main は、goal の ERROR の文（R5）で道を知り、人に「別の PR で満たしたとするか」を問い、人の返事の後に --satisfied を付けて打つ
  - path: docs/adr/2026-12-01-cut-needless-approvals.md:61（人が「cna-8 は main に入ったから取り下げて」「R7 は PR 229 で満たしたとして親を done にして」と決めた記録）
- 普通のやり方: 課題管理の親子（GitHub の sub-issue など）は、子を「not planned」で閉じても親を閉じられ、閉じた理由を残す（https://docs.github.com/en/issues/tracking-your-work-with-issues/administering-issues/closing-an-issue）
- 過去: 手で done にした事例が 1 件（cut-needless-approvals の R7。docs/adr/2026-12-01-cut-needless-approvals.md:58-63）。`gh pr list --state all --search 247` は 0 件、全 ref の spec.md の git grep は、goal-block-continue の非目標が #247 に触れる 1 行だけ（直す spec ではない）
- 前提: goal は、親の要件ごとに子が無いか、done でない子があれば ERROR にし、done にしない
  - path: plugins/spec-autopilot/scripts/goal.py:300-309
  - コマンド: `python3 plugins/spec-autopilot/scripts/autopilot.py goal --help` → 引数は dir だけ（--satisfied に当たる引数が無い。origin/main の bef5d66f）
- 前提: goal.py は autopilot.py を import しない決まりがテストにあり、人の発言の門（require_user_after）は autopilot.py にある
  - path: plugins/spec-autopilot/tests/test_import_layers.py:220-226、plugins/spec-autopilot/scripts/autopilot.py:231
- 前提: 目的の承認の時刻は、親の state.json の goal の at にある
  - path: plugins/spec-autopilot/scripts/goal.py:38-44（record）
- 前提: release は、このセッションの記録から spec を外し、外せなければ NOTE を出して続ける
  - path: plugins/spec-autopilot/scripts/session.py:58-73
- 前提: autopilot.py は 1,487 行で、利用者の規則の目安 1,500 行の中にある。足すのは goal の引数 2 行と、--satisfied のときだけ人の発言を確かめてから goal.cmd を呼ぶ関数 5 行ほどで、1,500 行の中に収まる見込み
  - コマンド: `wc -l plugins/spec-autopilot/scripts/autopilot.py` → 1487

## 作り方
goal の引数に `--satisfied R<n>`（何本でも）と `--by "<どこで満たしたか>"` を足す。`--satisfied` があれば、autopilot.py が目的の承認の後の人の発言を確かめてから goal.cmd を呼ぶ。goal.cmd は、`--satisfied` の要件を子の判定から外し、ほかの要件が今までどおり通れば、親の state.json の `satisfied_elsewhere` に要件・`--by` の文（承認の要約と同じく stages.masked で手元のパスを伏せる）・時刻を残して done にし、受け持つ要件が全部 `--satisfied` に挙がった done でない子を、このセッションの記録から外す。`--satisfied` が無いときの子が done でない ERROR の文に、この道を添える。autopilot.py が 1,500 行を超えそうなら、足す関数を goal.py の側に寄せ、autopilot.py には人の発言の門を呼ぶ行だけを置く。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | goal.cmd が --satisfied の要件を子の判定から外し、satisfied_elsewhere を残し、表の行に出す | 全部 |
| R2 | 親を done にした後に、受け持つ要件が全部 --satisfied の done でない子を release で外して名前を出す | 全部 |
| R3 | autopilot.py が --satisfied のときだけ require_user_after を目的の承認の時刻で当てる | 全部 |
| R4 | 親の要件に無い番号を ERROR にし、--by を argparse で --satisfied と組にする | 全部 |
| R5 | done でない子の ERROR の文に --satisfied の道を添える | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 子 2 本（R1 done・R2 queued）の親に、人の発言の後で goal --satisfied R2 --by "PR 1" を打つ自動テスト。子の無い要件でも打つ | base で落ち、tip で通る（親が done、satisfied_elsewhere に R2 と PR 1、表に「別の PR で満たした（PR 1）」） |
| R2 | 手元で実物 | R1 と同じ形で、queued の子がセッションの記録から外れ、spec と state.json が残るかを見る自動テスト。R1 も受け持つ子は外れないこと、ほかの要件の ERROR で止まったときは外れないことも見る | base で落ち、tip で通る |
| R3 | 手元で実物 | 目的の承認の後に人の発言が無いまま goal --satisfied を打つ自動テスト | 止まり、親の state.json が変わらない |
| R4 | 手元で実物 | 親に無い R9 を --satisfied に渡す、--by を付けない、の 2 つの自動テスト | 止まり、親の state.json が変わらない |
| R5 | 手元で実物 | --satisfied を付けずに、done でない子のある親に goal を打つ自動テスト | ERROR の文に `--satisfied` と `--by` が出る |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: feature
- 想定する脅威: main が、人の決定なしに要件を「別の PR で満たした」として親を done にし、子の作業を飛ばす（R3 の人の発言の門で止める。門は、目的の承認の後に人の発言が 1 つでもあれば通り、その発言が要件を満たしたと決めた発言かは見ない。approve の承認の門と同じ強さで、対話のセッションでは、人に問わずに打つ main を止めきれない）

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
