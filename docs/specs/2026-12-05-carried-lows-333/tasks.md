# タスク

- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2]
  - メモ: base で落ちることを確かめてから commit する。R1 は plugins/spec-autopilot/tests/test_goal_carried_lows.py の approve --goal の CLI のテスト（ロックの間に done を書く）の期待を、rc 1・goal を書き直さない・done と satisfied_elsewhere が残る、に変える。同じファイルの goal.record を直に呼ぶテストは、ロックの間に done を書かず別のキーを書き、discovery のまま goal と別のキーが両方残ることを見る形に変え、done のときに record が書かないことを見るテストを足す。R2 は、QUESTION_KINDS を差し替えると押し返しの文の値も変わることを見るテストを足す
- [x] T2: 根本の原因を直す [R1, R2]
  - メモ: 否定された仮説から足したコードは戻す。R1 は goal.record がロックの中で phase を読み直し、discovery でなければ書かずに知らせ、goal.approve がそれを受けて rc 1 で断る（文は「--goal は壁打ち中（discovery）の spec だけ受ける」）。R2 は hooks/stop.py の押し返しの文の値を "・".join(QUESTION_KINDS) で組む
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R2]
  - メモ: 結果: goal の記録を書く箇所は goal.record だけ（grep の結果）で直した。問いの種類の値の写し（return.md・commands/spec.md・session_start.py ADVISE）は既存のテストが stop.QUESTION_KINDS と突き合わせるので、当てる直しは無い
