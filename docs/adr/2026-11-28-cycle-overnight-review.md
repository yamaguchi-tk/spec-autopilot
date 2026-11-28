# ADR: overnight.py の review の前提の判定を下の層の review_rules.py に出し、overnight の分を 2 本の子に分ける

- 日付: 2026-11-28
- 状態: Accepted
- spec: docs/specs/2026-11-28-cycle-overnight-review

## Context
import の輪は autopilot・lineup・overnight の 3 つで残る。autopilot.py は overnight.py の review_errors・review_gate・report・notify を呼び、overnight.py は autopilot.py を import するので輪になる。lineup が輪に残るのは overnight.py:325 が lineup.after_name を呼ぶため。親の spec は、autopilot.py が呼ぶ overnight の関数のうち autopilot.py に依らないものを下の層に出し、hooks/agent_gate.py が使う review_gate を動かすなら hooks も向け直すと決めた。全部を 1 本の子で移すと、変えるコードのファイルが autopilot・overnight・stages・agent_gate と新しい下の層 2 つ、呼び出し元の lineup で 6 を超え、L になる。

## 選択肢
1. 2 本に分け、1 本目で review の前提の判定（overnight.py:55-195）を review_rules.py に出し、SPEC_FILES・TASK を stages.py に移し、hook を向け直し、325 を after に向ける。2 本目で report・notify・task_rows を朝の報告のモジュールに出す。review_rules.py は 2 つの塊で LCOM4 2。1 本目は変えるコードのファイル 5 で M
2. 1 本にまとめる: 6 を超えて L になり、1 本の子で承認できない
3. 下の層を 1 つにまとめる（review の前提と朝の報告を同じモジュールに置く）: 呼び合わない塊が 3 つになり、LCOM4 3 で悪化になる
4. evidence_problem・EVIDENCE_* も下の層に出す: review_errors から届かず要らない。tests/test_import_layers.py が evidence_items を autopilot.py の中に定義されていると期待するので、期待を変えることになる
- 価値観で退けた: overnight.py が review_gate を import し直して hook は変えない（hook が入口のモジュールから下の層の判定を引き続け、親の spec が hooks の向け直しを求める文と食い違う）

## Decision
1 を選ぶ。中身は変えずに移す。TASK は 2 本目の子が使うが、stages.py を 1 本目で開くので一緒に出す（2 本目で stages.py を開き直さず、2 本目の変えるファイルを 4 に抑える）。

- 直し方: 設計を変える
- 退けた: 要らなくする（review の前提の判定は check・評価役の起動の門・handoff がこれからも使う。消せない）
- 退けた: 入力の約束を変える（state.json や tasks.md の形を変えても、review を記録できるかを判定する依存は残る）

## Consequences
- 輪は autopilot・overnight の 2 つになり、lineup は輪から出る
- autopilot.py の fan-out は 19 から 20 に上がる（親の R5 のただし書きで数えない）
- 2 本目の子で report を移すとき、指標の道具が関数を名前で突き合わせるので、同じ名前の report がほかのファイルにある report は新しい関数として扱われ、複雑度の悪化と出る。2 本目の spec で report を補助に分けてから移すことを前提に書く
