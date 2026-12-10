# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 大きさの判定（autopilot.py の size_errors・_existing_repo_lint・lint）を直し、L を NOTE にし、申告が小さいときの ERROR を phase が discovery の申告 S だけにする（使われなくなる SPLIT_L・GOAL_WAY・_goal_way・at_start の分岐は消して autopilot.py を純減にし、旧版の写し tests/autopilot_before.py はその 2 つを自分で定義する）。L・食い違いで止めることを固定している既存のテスト（test_size.py・test_goal.py・test_lineup.py・test_autopilot.py・test_autopilot_equivalence.py）を新しい挙動に書き換える。templates/spec.md の大きさの行のコメントの全体（申告が小さいときの ERROR の文、L の文、`<S|M>`）を R1〜R3 に合わせ、test_context_budget.py を回す [R1, R2, R3]
- [x] T2: building.sha と consent.content_sha から「## 制約」の `- 大きさ:` の行を外し（「## 制約」の節の SIZE_ANY に当たる行だけ）、大きさの行だけの書き換えで着手と check が止まらないテスト、ほかの行や予算の行の書き換えでは止まるテスト、block の前の相談役の記録が承認し直しで生き返らないテストを書く。autopilot.py の承認の後の変更の ERROR の文（「直してよいのは…」）に大きさの行を足す [R4]
  - メモ: check --stage pr が数えた大きさ L の NOTE（stacked PR に分ける）を出したが、PR は 1 本にした。L になったのは lineup.py の 1 行の直しで変えるファイルが 6 つになったためで、差分は scripts の +〜70 行と tests で計 +259/-150 行と小さい。分けると 1 つの要件の直しとそのテストが別の PR に割れる。人の「途中で細かく刻むのはエージェントの都合でしか無い」と、この spec の目的（大きさは目安で、止める理由にしない）に合わせた
