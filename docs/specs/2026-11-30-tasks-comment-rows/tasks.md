# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2]
  - メモ: base で落ちることを確かめてから commit する
- [x] T2: 根本の原因を直す [R1, R2, R3]
  - メモ: 否定された仮説から足したコードは戻す
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1, R2]
  - メモ: 洗い出し: TASK で tasks.md を読むのは checked_tasks・task_rows・check の _task_problems の 3 か所。前の 2 つは T2 で直した。check は非目標（書式の検査を変えない）なので当てない。example_hint は元から COMMENT_BLOCK で読む。watch.py・session_start.py・out.py は tasks.md の中身を読まない
- [x] T4: 評価役の high を直す（morning._qa_rows も qa.md の複数行のコメントを外してから読む） [R2]
  - メモ: deploy.stage_failures の同じ形は、この PR が変えていないファイルなので Issue にする
- [x] T5: 評価役の high を直す（外すのは行の頭から始まり行の終わりで閉じるコメントだけにし、checked_tasks・task_rows・_qa_rows の 3 か所をそろえる） [R3]
- [ ] T6: 評価役の high を直す（改行を含むコメントは行の中の位置によらず外し、1 行で閉じる行の途中のコメントは残す。3 か所をそろえる） [R1, R2]
