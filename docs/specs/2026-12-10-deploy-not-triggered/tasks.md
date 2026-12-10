# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 落ちるテストを書く（マージで自動の spec で、マージから 10 分・commit の run が全部終わって 5 分を過ぎて run の無い workflow を起動しなかったとし、起動したものが全部通れば success、全部起動しなかったなら success と朝の報告の語。条件の前・コマンドの spec・前の failure・終わりの時刻が読めない run は待つ） [R1, R2, R3, R4, R6]
- [x] T2: poll・await_round・deploy_target と deploy_view を直し、usage・docstring・after-pr.md の文を合わせる [R1, R2, R3, R4, R6]
- [x] T3: ci・review の待ちの判定が変わらないことを、今のテストと実物の gh pr checks の答えで確かめる [R5]
