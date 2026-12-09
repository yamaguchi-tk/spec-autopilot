# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3]
  - メモ: base で落ちることを確かめてから commit する。R2 は approve --by-advisor の入口で競合を作るテスト（tests/test_type_names_404.py の R4 の入口のテストと同じ形）と、reply_errors を直に呼ぶテストの両方にする
- [x] T2: 根本の原因を直す [R1, R2, R3]
  - メモ: 否定された仮説から足したコードは戻す
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R2, R3]
  - メモ: 変えるファイル（goal.py・advisor_approval.py）の中で、load_state の直後に object を確かめずに .get を呼ぶ箇所を探す。変えないファイルの箇所は Issue にする候補として挙げる
  - メモ: 相談役が挙げた goal.py の候補: 47（record）・130（approve）・164（parent_facts）・181（child_link）・208（last_sibling_queued_at）・278（unreverted）・288（remaining）。70（approved_at）は TypeError を受けるので当たらない。期待する倒れ方が箇所ごとに違う（None・continue・False・上へ投げる）ので、直すなら箇所ごとに落ちるテストを先に書く
  - メモ: goal.py:288 の remaining は Stop hook（hooks/stop.py:527）から呼ばれる。直す前に stop.py の受け口を読み、hook の倒れ方（止める・通す）が変わるなら直さずに理由をメモに書く（hook の判定を変えるのはこの spec の外）
  - メモ: 同じ 2 行を goal.py に 3 か所以上足すなら、goal.py の中の小さな関数 1 つにまとめる（挙動を変えない別の commit で）
  - メモ: 変えないファイルの箇所は、箇所ごとの Issue にせず「load_state で object を確かめる」1 本の Issue の材料として、ファイルと行を最後の報告に並べる（Issue は main が作る）
