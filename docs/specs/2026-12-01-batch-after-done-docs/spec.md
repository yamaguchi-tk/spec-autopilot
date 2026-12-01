# done の後の「推奨で」と、壊れた変異の patch の印の扱いを直す

- ADR: docs/adr/2026-12-01-batch-after-done-docs.md

## 目的
人の発言:「目的の spec でまとめて」「OK、承認」（目的の spec 2026-12-01-open-issues-batch の承認）。親の R11・R12（#165・#36）を受け持つ。

done の後、人が頼んだ直しの中で main が推奨つきで問うと、人の「推奨で」が相づちとして扱われ、作業が進まない。評価役が書いた壊れた変異の patch は一度も当たっていないのに、残った印で夜の自走が block する。できあがったら、人の答えで直しが進み、当たっていない印で止まらなくなる。

## 要件
- R1: commands/autopilot.md の C の 6 は、done の後の返事を、main が直前に出した文の種類で分ける。人が頼んだ直しの中で main が推奨つきの問いを 1 つ出したとき（直し方の選択、承認し直しの提示）は、「推奨で」「OK」をその問いへの答えとして推奨で進む。報告（問いの無い文）への「推奨で」「OK」は、今までどおり相づちとして作業しない。main は報告に頼まれていない作業の問いを付けない。
- R2: 評価役の定義 3 本（agents/autopilot-reviewer.md・autopilot-reviewer-fable.md・autopilot-reviewer-xhigh.md）の変異の手順では、当たらない patch は変異の印を残さず、「patch が当たらない」として扱う。
- R3: commands/autopilot.md の C の 3 は、戻せない変異の印のうち、patch が対象のファイルを 1 つ以上名指しし、そのどれにも HEAD との差分が無い（一度も当たっていない）ものを、印を消し、その巡の結果を使わずに評価役を回し直す。差分のあるファイルを名指しする印と、対象のファイルを 1 つも名指ししないか読めない印は、今までどおり block する。

## 非目標
- done の後の、人が頼んでいない作業の提案を「推奨で」で始めること
- 変異の patch そのものを直して当て直すこと
- 評価役の定義の frontmatter と出力の節を変えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/commands/autopilot.md（全体）
  - メモ: C の 3 の変異の印（104 行目、R3）、C の 6 と「done の後に直しを頼まれたとき」（113-126 行目、R1）
- 変える: plugins/spec-autopilot/agents/autopilot-reviewer.md（全体）
  - メモ: 本文の変異の手順（21 行目）だけ
- 変える: plugins/spec-autopilot/agents/autopilot-reviewer-fable.md（全体）
- 変える: plugins/spec-autopilot/agents/autopilot-reviewer-xhigh.md（全体）
- 呼び出し元: なし
- 同じ入力: applied
  - メモ: 評価役の変異の印のファイル
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_ladder.py plugins/spec-autopilot/tests/test_spec_autopilot_wiring.py plugins/spec-autopilot/tests/test_advisors.py -q -n auto
  - メモ: 文書だけの直し。評価役の段の本文が同じかを見るテスト（test_ladder.py）と、commands・agents を読むテストを回す。全量は締めに 1 回と PR の CI で回す（CLAUDE.md:5）

## 変えない挙動
- 評価役の定義 3 本の本文が同じ（段の写し）: plugins/spec-autopilot/tests/test_ladder.py::test_every_rung_has_an_agent_with_the_declared_model_and_the_same_body
- テストの全量: plugins/spec-autopilot/tests/

## 前提
- 目的に届く: 2 つの Issue の形は消える。どちらも文書の手順なので、main と評価役が手順に従うかは機械では止めない
- 運用: main が commands/autopilot.md の C の 3・C の 6 に従い、評価役が定義の変異の手順に従う
  - 人の発言: 「目的の spec でまとめて」
- 普通のやり方: なし（spec-autopilot に固有の手順の直しで、外に同じ種類のものが無い）
- 過去: #165 は、人への問いの書き方を足す PR で done の後の扱いを独立レビューで 9 巡見直し、C の 6 を変えると別の経路で食い違いが出続けたので対象から外したもの。#36 は夜の自走で実際に block になった
  - メモ: Issue 165・36 の本文
- 前提: commands/autopilot.md の C の 6 は、done の後の「OK」「推奨で」を一律に相づちとして扱う
  - path: plugins/spec-autopilot/commands/autopilot.md:113
- 前提: 評価役は変異の印を `git apply` の前に書き、C の 3 は `-R --check` が通らない印を一律に block する
  - path: plugins/spec-autopilot/agents/autopilot-reviewer.md:21、plugins/spec-autopilot/commands/autopilot.md:104
- 前提: hunk の見出しの行数が本文と合わない patch は、`git apply --check`・`git apply`・`git apply -R` のどれも corrupt patch で落ちる。評価役の手順は印を `git apply` の前に作り、戻しの `git apply -R` の後の `git diff --quiet` が通ったときだけ印を消すので、戻しが落ちると印が残る
  - コマンド: `git apply --check bad.patch; git apply bad.patch; git apply -R bad.patch` → 3 つとも corrupt patch で rc=128
  - メモ: 一時の repo で、見出しが 5 行・本文が 4 行の patch に当てた
  - path: plugins/spec-autopilot/agents/autopilot-reviewer.md:21（印を作ってから `git apply`、戻しの後の diff が通ったときだけ印を消す）
- 前提: `git diff --quiet HEAD -- <path>` は未追跡のファイルを見ない（未追跡のファイルを名指ししても rc=0）。評価役の変異は既存の追跡ファイルの書き換えだけに限られている
  - コマンド: `echo new > untracked.txt; git diff --quiet HEAD -- untracked.txt` → rc=0
  - メモ: 一時の repo で当てた
  - path: plugins/spec-autopilot/agents/autopilot-reviewer.md:20（`git apply --summary` に create・delete が出ない patch だけ）

## 作り方
この spec の ADR のとおり、文書の手順だけを直す。

- R1: C の 6 と「done の後に直しを頼まれたとき」の節に、返事を直前の文の種類で分ける文を書く
- R2: 評価役 3 本の変異の手順で、印を書く順を `git apply --check <patch>` が通った後にし、通らなければ印を書かない
- R3: C の 3 の変異の印の項で、`git apply -R --check` が通らない印のうち、patch の `+++ b/` の行が名指しするファイルが 1 つ以上あり、どれも `git diff --quiet HEAD --` を通るものを消して回し直す道を書く。名指しが 0 個・読めない・差分のある印の block を残す

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | C の 6 と done の後の節に、返事を直前の文の種類で分ける文を書く | 全部 |
| R2 | 評価役 3 本の印を書く順を `git apply --check` の後にする | 全部 |
| R3 | C の 3 に、`+++ b/` が名指しするファイルが 1 つ以上ありどれも差分の無い印を消して回し直す道を書き、ほかの印の block を残す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | commands/autopilot.md の差分を読む | C の 6 に、問いへの答えと報告への相づちの分け方があり、頼まれていない作業を問わない文が残る |
| R2 | 手元で実物 | 評価役 3 本の差分を読み、Issue 36 の壊れた patch の形を一時の repo で `git apply --check` に当てる | 3 本とも印を書くのが --check の後で、壊れた patch は --check で落ちる |
| R3 | 手元で実物 | commands/autopilot.md の差分を読む | C の 3 に差分の無い印を消して回し直す道と、名指しが 0 個・読めない・差分のある印の block がある |

- 目的の確かめ: R3

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: bug-fix
- 親 spec: 2026-12-01-open-issues-batch
- 親の要件: R11、R12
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
