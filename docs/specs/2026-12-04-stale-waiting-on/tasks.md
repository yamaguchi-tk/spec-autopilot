# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 指標を測る道具のコマンドで、変える前の値を測り、コマンドと結果を記録する [R4]
  - メモ: 測定: `wc -l plugins/spec-autopilot/scripts/autopilot.py` → 1511、`grep -l "pairs_file()" plugins/spec-autopilot/scripts/*.py` → autopilot.py・after.py の 2 件（前提と合う）
  - メモ: 前提に書いた値と合うことを確かめる。合わなければ、前提を測った値に直す
- [x] T2: 構造を直す（take_over を waits.py へ、remember を after.py へ移す。挙動を変えない commit にする） [R4, R5]
  - メモ: 既存のテストを書き換えて通さない。書き換えるのは test_import_layers.py の remember の置き場の行だけ
- [x] T3: 変えた後の値を同じコマンドで測り、前の値と比べる [R4]
  - メモ: 前後: autopilot.py 1511 → 1481 行（目安 1,500 以下）、pairs_file() を呼ぶファイル 2 → 1（after.py）、after.py 33 → 55 行、waits.py 新規 14 行（のち fix で 約 35 行）
  - メモ: 指標ごとに前と後を並べて書く。悪化したもの、目標に届かないものは、そのまま報告に書く
- [x] T4: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3]
  - メモ: base で落ちることを確かめてから commit する
- [x] T5: 根本の原因を直す（take_over の後に、対の記録で後の spec を引いて waiting_on を消す） [R1, R2, R3]
  - メモ: 否定された仮説から足したコードは戻す
- [x] T6: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R2, R3]
  - メモ: 洗い出し: block から戻す道（cmd_approve の building・queued、--by-advisor、外の原因の resume、light.py の approve）は全部 take_over を通り、同じ 1 か所で直る。begin を呼ぶ lineup.start は queued から着手する道で block から戻らない。goal.approve は begin も take_over も通らず、block から戻さない。ほかに当てる箇所は無い
