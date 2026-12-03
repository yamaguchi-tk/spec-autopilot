# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3, R4]
  - メモ: base で落ちることを確かめてから commit する。tests/test_goal_block.py に、一時の git repo で親・子の spec.md の無いブランチへ切り替えた後の子の承認・Stop hook・`CLI goal` と、no_rollback の block・wait の spec の Stop hook を書く
- [x] T2: 根本の原因を直す [R1, R2, R3, R4]
  - メモ: 否定された仮説から足したコードは戻す。goal.record に reqs、cmd_approve の子の道で子の state.json に parent、parent_facts・cover・last_sibling_queued_at は spec.md が無いときだけ記録を使う、remaining の no_rollback、goal_demand の wait
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R2]
  - メモ: goal.parent_lines を spec.md から読むほかの箇所（autopilot.py:533、goal.py の handoff_lines）を確かめる
- [x] T4: 手順書の目的の spec の項の (4) と c-after-done.md の範囲の終点を直し、字数の上限を合わせる [R5, R6, R7]
  - メモ: (4) に足す文では resume・承認し直しを `CLI ...` の code span にしない（test_goal_command.py が番号で読む）
- [x] T5: spec.md の無い spec のディレクトリを、autopilot.py と overnight.py の main で既定で断る（許すのは autopilot.py の status・goal だけ。判定は os.path.isfile） [R2]
  - メモ: 前提: 入口を 1 つずつ挙げて塞げば足りる → 崩れた（3 巡で status、resume・approve、overnight.py の report・notify・ready・agent が順に見つかった）
  - メモ: 前提: Path.is_file は権限の無いディレクトリで False を返す → 崩れた（python 3.12・3.13 は PermissionError を投げる。評価役の検査の節 7）
  - メモ: inputs/R2.md のテストの欄が `-` の行（overnight.py report・notify・ready・agent と権限の無い dir）を、足したテストで埋める
  - メモ: check が大きさ L（変えるファイル 8）と NOTE を出したが、PR は 1 本にした。plugins の差分は 345 行（テスト 244 行・コード約 100 行）で 400 行に収まり、2 つの塊のテストが同じ test_goal_block.py に入っていて、分けると切り分けの誤りが増えるため
