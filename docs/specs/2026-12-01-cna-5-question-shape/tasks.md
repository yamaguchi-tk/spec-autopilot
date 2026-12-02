# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1]
  - メモ: base で落ちることを確かめてから commit する。QA の方向性の 5 通りと、押し返し 0・1・2 行、壁打ち中・block の後・記録のファイルの無いセッションを置く
- [x] T2: 根本の原因を直す [R1]
  - メモ: 否定された仮説から足したコードは戻す。作り方 1〜7
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1]
  - メモ: 当てた: hooks/stop.py の goal_demand の文（子を 2 段で承認せよと求める）に、両方の起動の prompt へ `spec のディレクトリ:` の行を 1 本書くと足した（cna-5 の作り方 7 と同じ種類。書かないと承認を可にも否にも数えない）。テスト: plugins/spec-autopilot/tests/test_question_shape.py::test_goal_demand_tells_to_write_the_spec_directory_line_in_both_advisor_prompts
  - メモ: 当てない: scripts/outside.py の block_guidance・status_line（承認し直しの案内に `spec のディレクトリ:` の行の要件と、人に 1 通で示すときの問いの 3 行が無い）。cna-3 の評価役の low の指摘と同じ種類だが、この PR が変えたファイルの外なので当てない。別の直しで、block_guidance の 2 文と status_line の guide に当てる
  - メモ: 当てない: scripts/autopilot.py の wait の出力「確認を人に 1 通で示す」。問いの形は Stop hook が止めて直させ、WAIT_OUT（transcript.py）が行頭の文字列で読むので、文言を変えない
