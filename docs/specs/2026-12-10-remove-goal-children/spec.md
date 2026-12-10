# 目的の spec と子の spec の仕組みを外す

- ADR: docs/adr/2026-12-10-remove-goal-children.md

## 目的
人の方針は「人が出す要件には最終の形しかなく、途中で細かく刻むのはエージェントの都合」「pstack のように夜にできるだけ進められることが必須」で、人が承認するのは要件を書いた spec 1 本、分けるのは PR の単位だけにする。目的の spec を子の spec に分けて回す仕組みは、12/04 以降の done の blocks のうち約 10 件の元になっている（依る spec の連鎖・名前で決められない依る spec が 5 件、子を同じ worktree で順に回した HEAD・記録のずれと子のブランチでの承認し直しが 5 件）。仕組みを外し、この種の block が出ないようにする。

## 要件
- R1: `autopilot.py approve <dir> --goal` か `autopilot.py lint <dir> --goal` を打ったとき、autopilot.py は未知の引数として断り、state.json に `goal` を書かない。
- R2: `autopilot.py goal <dir>` を打ったとき、autopilot.py は未知のサブコマンドとして断る。
- R3: spec.md の「## 制約」に `- 親 spec:` の行がある spec を `approve --queue --by-advisor` で承認するとき、autopilot.py は親の記録を読まず、`- 親 spec:` の行の無い spec と同じ門（相談役 2 段の記録と人の発言の門）で判定する。
- R4: Stop hook が turn の終わりを判定するとき、stop.py は目的の spec の記録（goals.json と親の state.json）を読まず、目的の spec の残りの子を回すよう求めない。
- R5: `lineup.py next` と `autopilot.py status` が出力するとき、出力に目的の spec の引き継ぎメモ（handoff.md）の行を含めない。
- R6: plugin の scripts と hooks を読み込むとき、`scripts/goal.py` は無く、どのモジュールも goal を import しない。
- R7: `- 依る spec:` の行のある spec を `lint --queue`・`approve --queue` で承認し `lineup.py next` で着手するとき、autopilot.py と lineup.py は今と同じく依る spec の先端の上に載せ替え、依る spec が block なら待たせる。
- R8: 手順の文書（references・agents・hooks の案内文）を読むとき、目的の spec・子の spec・`--goal`・`親 spec`・`親の要件` を手順として名指しする文が無い。

## 非目標
- `- 依る spec:` とまとめて承認（`--queue`）を外すこと
- 大きさ L で止める判定を外すこと（別の spec one-spec-no-size-stop が行う）
- 手順の文書の、目的の spec を名指ししない文の書き直し（別の PR で行う）
- 進行中の目的の spec を、普通の spec に書き直すこと（手元の plugin を更新する前に人と行う）
- 古い state.json の `goal` を読む互換の仕組み

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/goal.py（全体）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:47（goal）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:530-533（_goal_way）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:970-978（cmd_lint）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1088-1113（cmd_approve）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1268（cmd_status）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1448-1504（main）
- 変える: plugins/spec-autopilot/hooks/stop.py:470-477（main）
- 変える: plugins/spec-autopilot/hooks/stop.py:509-553（goal_demand）
- 変える: plugins/spec-autopilot/scripts/lineup.py:29（goal）
- 変える: plugins/spec-autopilot/scripts/lineup.py:186（handoff_lines）
- 変える: plugins/spec-autopilot/scripts/light.py:34（goal）
- 変える: plugins/spec-autopilot/scripts/light.py:86（remember_parent）
- 変える: plugins/spec-autopilot/scripts/consent.py:51-65（phase_errors、refusals）
- 変える: plugins/spec-autopilot/scripts/preflight.py:32-45（check）
- 変える: plugins/spec-autopilot/hooks/session_start.py:43（ADVISE）
- 変える: plugins/spec-autopilot/references/stages/prepare-a.md:41-43（goal）
- 変える: plugins/spec-autopilot/references/stages/c-after-done.md:25（handoff.md）
- 変える: plugins/spec-autopilot/references/stages/b-agree.md:18（approve）
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1501
- 呼び出し元: plugins/spec-autopilot/hooks/stop.py:475
- 別の実装: なし
- 手本: plugins/spec-autopilot/scripts/after.py:12（依る spec の行。残す）
- 同じ入力: goal、goals.json、handoff.md
- 回帰テスト: `python3 -m pytest plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_consent.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_import_layers.py -q -n auto`

## 変えない挙動
- 依る spec の先端への載せ替えと待ち: plugins/spec-autopilot/tests/test_lineup.py
- 依る spec のある spec は --queue でしか承認できない門: plugins/spec-autopilot/tests/test_consent.py
- 普通の spec の承認の門（相談役 2 段と人の発言）: plugins/spec-autopilot/tests/test_advisor_unverified.py

## 前提
- 目的に届く: 子の仕組みが元の block は出なくなる。依る spec の連鎖の block は、まとめて承認を使うときには残る
- 運用: 外した版を手元に入れるのは人で、ほかの repo で回っている目的の spec の子が終わってから `claude plugin update` を打つ
  - 人の発言: 「それで進めて」
- 普通のやり方: なし（この plugin 固有の仕組みの削除で、外に比べる先が無い）
- 過去: 目的の spec は 2026-11-26-goal-split で入り、goal-block-continue・goal-satisfied-elsewhere・goals-record-407 などで継ぎ足した（runs.jsonl の done の行と docs/specs のディレクトリで確かめた）
- 前提: 依る spec の仕組み（after.py・lineup.py の載せ替え・consent.py の after_errors）は goal を import しない
  - path: plugins/spec-autopilot/scripts/after.py:12（AFTER）
  - path: plugins/spec-autopilot/scripts/consent.py:44（after_errors）
  - コマンド: `grep -n "import goal" plugins/spec-autopilot/scripts/*.py plugins/spec-autopilot/hooks/*.py` → autopilot.py・lineup.py・light.py の 3 つ（stop.py は関数の中で import）
- 前提: 子の承認は approve の --by-advisor の分岐で goal.child_errors に入る
  - path: plugins/spec-autopilot/scripts/autopilot.py:1104

## 作り方
goal.py と goal 専用のテストを消し、呼んでいる箇所を外す。`--by-advisor` は常に advisor_approval.reply_errors を通す。依る spec の仕組みには触らない。差分は削除が大半で約 2,700 行になるので、stacked PR に分ける（1 本目: scripts・hooks・テスト、2 本目: 手順の文書と agents）。spec は 1 本のまま。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | autopilot.py の lint・approve の parser から --goal を外し、goal.approve の呼び出しを消す | 全部 |
| R2 | goal サブコマンドの parser・門・cmds の項を消す | 全部 |
| R3 | cmd_approve の child の分岐と remember_parent を消し、--by-advisor は reply_errors だけを通す | 全部 |
| R4 | stop.py の goal_demand と呼び出しを消す | 全部 |
| R5 | lineup.py と autopilot.py の status から goal.handoff_lines を外す | 全部 |
| R6 | goal.py を消し、import と層の一覧のテストを直す | 全部 |
| R7 | after.py・lineup.py・consent.py の依る spec の部分に触らず、既存のテストを通す | 全部 |
| R8 | prepare-a.md・b-agree.md・c-after-done.md・session_start.py の案内・agents の目的の spec の文を消すか直す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 一時の repo で spec を init し `approve --goal` と `lint --goal` を打つ | rc が 0 でなく、state.json に goal が無い |
| R2 | 手元で実物 | `autopilot.py goal <dir>` を打つ | 未知のサブコマンドで rc 2 |
| R3 | 手元で実物 | `- 親 spec:` の行を書いた spec を相談役の記録つきで approve --queue --by-advisor | 親の記録が無くても普通の spec と同じ結果 |
| R4 | 手元で実物 | goals.json を置いたセッションで stop.py に payload を渡す | 目的の spec の求めを出さない |
| R5 | 手元で実物 | handoff.md のある spec で status を打つ | handoff の行が出ない |
| R6 | 手元で実物 | `grep -rn "goal" plugins/spec-autopilot/scripts plugins/spec-autopilot/hooks` と全量のテスト | goal.py が無く import が 0 件、全量が通る |
| R7 | 手元で実物 | 依る spec の 2 本を一時の repo で --queue 承認し lineup.py next | 依る spec の先端の上に着手する |
| R8 | 手元で実物 | references・agents・hooks を `--goal`・`親 spec`・`目的の spec` で grep | 手順として名指しする文が 0 件 |

- 目的の確かめ: マージ後（次の 5 本の run の blocks に、子の仕組みが元のものが出ないことを runs.jsonl で確かめる）

## 制約
- 予算: 180 分
- 大きさ: L
- playbook: refactor
- 想定する脅威: 事故（main が古い goal の記録に頼った手順を踏む）だけ。消した記録を読む攻撃は考えない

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
