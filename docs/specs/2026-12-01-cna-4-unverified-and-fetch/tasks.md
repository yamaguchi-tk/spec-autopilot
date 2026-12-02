# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1]
  - メモ: base で落ちることを確かめてから commit する。QA の方向性の 7 つの場合（数えない 2 つ・断る 5 つ）と、朝の報告の行、軽量フローの M が入口で断られることを、検証役の記録の fixture で置く
- [x] T2: 根本の原因を直す [R1]
  - メモ: 否定された仮説から足したコードは戻す。作り方 1〜5（reply_verdict・reply_errors(session, since, d) が (errors, excused) を返す・child_errors・cmd_approve の excused_unverified・morning.py の _head_lines・advisor_approval.py の冒頭の決め）
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1]
  - メモ: 洗い出しの結果、同じ直しを足す箇所は無かった。確かめた箇所と理由:
  - メモ: 検証役の返答の `判定:`・確かめられないを読む箇所は advisor_approval.py の reply_verdict 1 か所だけ（scripts・hooks を `判定:`・`確かめられない`・`reply_errors` で grep。3 つの呼び出し元 cmd_approve・child_errors・m_errors は T2 で直し済み）
  - メモ: light.py の m_errors は excused を捨てるが、size_errors の UNCONFIRMED（`  - 未確認:` を前提の節のコメントを除いた全行から拾う）が premise_blocks（同じ節の `- 前提:` の下の行だけ）を含むので、excused が出る spec は入口で先に断られ、捨てても朝の報告から落ちない（当てない）
  - メモ: goal.approve（--goal）は --by-advisor と一緒に使えない（goal.refuse_mix）ので excused を持たない。record_approval は承認のたびに excused_unverified へ足す（前の承認の主張は残り、同じ組は 1 件）ので、goal.approve が承認で書かなくても前の主張は消えない（当てない）
  - メモ: morning.notify のデスクトップ・DM 以外の 1 行は、block・着手待ち以外の人の判断を待つものも載せない要約なので、数えなかった主張も足さない。DM は report(d)[1:] なので _head_lines の行が入る（当てない）
  - メモ: autopilot.py の status（1239 行）は朝の報告ではなく、autopilot.py が 1,500 行の上限なので足さない（当てない）
  - メモ: 文書の commands/autopilot.md:155・167・README.md:87・light.py:7 は spec の作り方 5 に従い変えない（cna-3・cna-7 が直す）
