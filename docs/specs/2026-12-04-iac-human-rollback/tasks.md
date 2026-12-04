# タスク

- [ ] T1: deploy.py に `手順:` の形と、agent が戻せないかを決める関数を足し、SHAPE_CHECKS・scope_lint（iac かつ範囲がマージ以上なら手順を求める）・production_errors の文を直す。test_deploy_equivalence の bad_rollback の期待値を更新する [R1, R2, R4]
- [ ] T2: overnight.py の ready_rollback・cmd_merged の --rollback・declared_rollback が、戻しを断る spec で断るようにする [R3]
- [ ] T3: references/playbooks/iac.md に取り込みの spec の節、templates/spec.md と references/after-pr.md の 5 に手順の形を足し、tests/context-budget.json の上限を直した後の字数に上げる [R5]
