# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1]
  - メモ: base で落ちることを確かめてから commit する
- [x] T2: 根本の原因を直す [R1]
  - メモ: 否定された仮説から足したコードは戻す
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1]
  - メモ: 洗い出した所は、承認の巡ごとの記録を消す begin の 1 か所。wait から block した後の承認し直しで wait の記録が残り、次の `block --outside` の resume が building でなく古い wait に戻していたので、begin で wait も消した。ほかは当てない: outside_blocks と blocked の印は begin が消す・移す（承認は approve・advisor・light・lineup の全部が begin を通る）、wait の resume は cmd_resume と lineup.resume のどちらも wait=None にする、carry.py の持ち越しは block の後の承認し直しだけを見て resume は state を動かさないので影響しない、transcript.py の RESUME_OUT は wait に戻る行を数えないので wait の間の人の返事を問いに数えない向きのまま
