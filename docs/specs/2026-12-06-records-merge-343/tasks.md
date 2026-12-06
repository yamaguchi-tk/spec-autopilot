# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2]
  - メモ: base で落ちることを確かめてから commit する
- [x] T2: 根本の原因を直す [R1, R2]
  - メモ: 否定された仮説から足したコードは戻す
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R2]
  - メモ: merges[-1] を読む箇所（deploy.py・overnight.py・lineup.py・review_rules.py・carry.py）を、デプロイの確かめか、それ以外かに分け、それ以外は変えない理由をメモに書く

- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2]
  - メモ: base で落ちることを確かめてから commit する。偽の gh で、実装の PR のマージとそのデプロイの成功を記録し、続けて記録だけの PR をマージして check が落ちる形。docs/specs だけの PR・コードを含む PR・コードを docs/specs へ移した PR（changeType が RENAMED）・files が changedFiles より少ない PR の merged の記録も確かめる
- [x] T2: 根本の原因を直す [R1, R2]
  - メモ: cmd_merged が記録だけかを決めて merges の記録に records_only を足す。deploy.py に記録だけでない最後のマージを返す関数を足し、deploy_target・deploys_of_last_merge・deploy_view・stage_errors（デプロイの段がある spec だけ）・exempt_kinds（待ちの上限の sha と deploy の park の比べ方）で使う。_merge_events と going_back は記録だけのマージを数えない。今の HEAD を含むかの確かめ・no_deploy の QA の起点・merge と qa の park は merges[-1] のまま
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R2]
  - メモ: merges[-1] を読む箇所を、デプロイの確かめか、それ以外かに分け、それ以外は変えない理由をメモに書く
  - メモ: T3 の結果: merges[-1] を読む箇所のうち、デプロイの確かめ（deploy_target・deploys_of_last_merge・deploy_view・stage_errors・exempt_kinds の deploy・deploy_parked）は直した。変えない箇所と理由: _merge_confirmed（今の HEAD を含むかなので記録の PR も数える）、qa_origins の no_deploy（QA の起点は最後のマージ）、carry.py（持ち越しは最後のマージの head と戻しの印）、lineup.py（依る spec の先端は記録の PR を含む最後のマージ）、review_rules.py（戻しのマージの head）、cmd_park の数（merge・qa の park は最後のマージの後）、fresh_evidence_mtime・cmd_qa・apply の床（記録の PR の後に書いた証拠だけ通すのは安全側）
- [x] T4: 評価役の high を直す [R2]
  - メモ: (1) deploy.py の _check_events で、deploy の park が指すマージを、merges[:p["merges"]] の中の記録だけでない最後のマージにする（last_deploy_position と同じ数え方）。(2) _merge_events の `n in parked` を、各 park の merges を記録だけでない最後のマージの位置に読み替えてから比べる。(3) 失敗のデプロイ・記録だけのマージ・deploy の park・smoke の形と、起動がコマンドの spec で記録だけのマージの後に積んだ形を、check の入口から通すテストを、デプロイ後の要件がある spec で足す（記録だけのマージが無い対照も）
