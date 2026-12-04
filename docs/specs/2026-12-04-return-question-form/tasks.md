# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1]
  - メモ: 文書に語があるかだけを assert するテストは書かない（repo の CLAUDE.md）。再現は評価役が QA の方向性のとおり question_demand に通して確かめるので、repo にテストを足さない
- [x] T2: 根本の原因を直す（return.md の段落を、承認の前の試作の差分のとおりに直して commit する） [R1, R2]
  - メモ: 否定された仮説から足したコードは戻す
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1]
  - メモ: 当てない。人に 1 通を示す箇所は 5 つ。blocked と wait の phase は、scripts/handbook.py:26 と振り分け役の commands/autopilot.md:29 が return.md を指す（直した）。prepare-a.md の A の 2 は asking.md を指し、asking.md:21 が「問いの書き方」を指す。commands/spec.md:27 は壁打ち・草案・return.md の 1 通・wait の確認文を対象に挙げる。b-agree.md の B の 4（草案を示す）は「問いの書き方」の 1・6 を名指しするが、7 は名指しせず、承認の問いを 7 に当てる文は spec.md の 7 にある（SessionStart の hook も同じ節を毎回渡す）。c-after-done.md の done の後は spec.md が対象外と定める。return.md だけが、箇条を並べて節への道が無かった。b-agree の B の 4 に 7 を足すのは、spec の影響範囲（return.md:24 だけ）の外で、押し返しを観測していないので、観測してから別の Issue にする
