# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->

- [x] T1: R1・R2 のテストを先に書き、落ちることを確かめる [R1, R2]
  - メモ: test_lineup.py:1280-1297 の 2 本と test_origin_wording.py:24-31・56-65 の 2 本を、block せずに着手し `NOTE: 着手の時点の照合: ` の行（起点の commit の sha と「依る spec の先端」を含み、末尾が「（依る spec の先端と合わない。tasks.md のタスクのメモに写す）」）を出す形に直す。`- 新規:` の path が先端にもうある形も R1 のテストに入れる。R2 は、起点の言い方を含む ERROR と含まない ERROR が両方あるとき block になり、理由に含まない ERROR だけが並ぶことを確かめる
- [x] T2: lineup.py の start を直し、文書をそろえる [R1, R2]
  - メモ: 依る spec の着手（`dep is not None`）のとき、`premises.origin(<着手の start>, premises.ORIGIN_TIP)` の全文を含む ERROR を NOTE に回し、残りがあれば残りだけで block。依る spec の無い着手は今のまま
  - メモ: CLAUDE.md:17 の「影響範囲に書いたテストの名前は依る spec の先端への着手で lint に止められ」を、着手では NOTE になることに合わせて直す（版数を spec に書かない規則そのものは変えない）。existing-repo.md:7 と prepare-a.md:42 も直す。tests/context-budget.json の上限は、CLAUDE.md（2 行目）・existing-repo.md（29 行目）・prepare-a.md（40 行目）のうち字数が増えたものだけ、増えた字数だけ上げる（PR 本文に理由を書く）
- [x] T3: 評価役の high を直す（`- 変える:` の path がどれも先端に無いと「行を書く」の ERROR が足され、着手が止まる） [R1]
  - メモ: autopilot.py の `_path_row` で、`- 変える:` の行は照合の起点に path が無くても `decl["paths"]` に入れる（書いた行は書き漏れに数えない）。autopilot.py の行数は増やさない。評価役の再現（inputs/R1.md の 1 行目: b の `- 変える:` が `src/lines.js:1（countLines）` だけで、a は src/lines.js を作らずに done）をテストにし、直す前に落ちることを確かめる。inputs/R1.md の 1 行目と 6 行目のテストの欄を埋める
  - メモ: 評価役の low: test_origin_wording.py の R2 のテストで、reason を読む前に `assert state(b)["phase"] == "blocked"` を置く
- [x] T4: CI の失敗を直す（plugins/spec-autopilot/tests/test_autopilot_equivalence.py::test_impact_matches_the_original[changed_path_missing-True]） [R1]
  - メモ: T3 で `_path_row` が起点に無い `- 変える:` の path も `decl["paths"]` に入れるようにしたので、複雑度を下げる前の写し（tests/autopilot_before.py の impact）と戻り値が合わなくなった。前例（commit 7cd5c1f2）と同じく、挙動を意図して変えたので写しの impact も同じに直す。main が先に ec506f68 で写しを直したが、実装役の手で確かめ直す（同じ直しなら、その commit を残したまま確かめて閉じてよい）。test_autopilot_equivalence.py と test_autopilot_r3_equivalence.py を回す
