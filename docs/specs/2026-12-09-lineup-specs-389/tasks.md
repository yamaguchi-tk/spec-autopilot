# タスク

- [x] T1: 再現の手順を、落ちる自動テストにして先に commit する [R1, R2, R3, R4, R5]
  - メモ: base で落ちることを確かめてから commit する。R1 は Stop hook（state.json を消した spec と、壊した spec の 2 つ）、R2 は見回り役が起こすこと、R3 は approve --queue と lint --queue、R4 は承認の問い合わせの間に state.json を消したレビュー待ち、R5 は深い入れ子の lineup-after.json と依る spec・後の spec の state.json（json.loads が RecursionError を上げない版では差し替える）。R1 は飛ばした spec の名前の知らせも見る。tests/test_lineup.py:512-552 の形を借りる
- [x] T2: 根本の原因を直す [R1, R2, R3, R4, R5]
  - メモ: state.py に、ディレクトリの一覧から「state の組・state.json の無い spec・読めない spec」を返す関数を置き、MISSING を移す。lineup.specs・stop.py の decide・lineup_demand・goal_demand・autopilot.ahead_minutes をそこに寄せる。ahead_minutes は読めない spec で 1 行の ERROR で断る。load_state と after.pairs が読めない形を ValueError に包む（包むのは OSError でも ValueError でもない例外〔RecursionError など〕だけ。MISSING の判定と、JSONDecodeError の型名を出す今の文〔tests/test_goal_done.py:130〕を変えない。文に元の型名を入れる）。R3 の ERROR は lint --queue でも traceback にしない（cmd_lint は OSError しか受けない。autopilot.py:980）。cmd_next のレビュー待ちの再開は直前に読み直し、新しい state で review_wait を確かめ直してから、その新しい state を resume に渡す（古い s で書かない）。読めなければ ERROR で止まる。autopilot.py は行数を増やさない。否定された仮説から足したコードは戻す
- [x] T3: 同じ種類の箇所を洗い出し、同じ直しを当てる（当てないなら理由をメモに書く） [R1]
  - メモ: stop.py の anomaly_notice は同じ関数に寄せ、無い・読めない spec だけを飛ばす。記録した spec を自分で読むほかの読み手（hooks/session_start.py:92、hooks/agent_gate.py:119・134、scripts/watch.py:161-168・203・226、goal_demand の先の goal.remaining）を確かめ、当てない理由をメモに残す
  - 確かめ（当てない理由）: hooks/session_start.py:92 の describe・hooks/agent_gate.py:119・134・scripts/watch.py:203 の signature・226 の report は、1 本の spec ごとに try/except Exception で受け、無い・読めない spec はその spec だけを飛ばすか知らせる（ほかの spec を止めない・落とさない）ので当てない。watch.py:161-168 の reasons は spec ごとに except で飛ばし、行列の求めは stop.lineup_demand を使い回すので R1 の直しで足りる。goal_demand の先の goal.remaining は、記録した spec ではなく目的の親を読む（親が読めないのは目的の記録の誤りで、decide が「目的の spec の記録を読めない」と言う今の扱いのまま）。記録した spec の一覧は readable_rows に寄せた
- [ ] T4: Stop hook の「判定できない（…）」の文の型名を、load_state が包む前の元の型名に戻す（state.why を使う） [R1]
  - メモ: 評価役の low（hooks/stop.py:448。tip は「判定できない（ValueError）」、base は「（RecursionError）」）。waits.py:18・26 の同じ形は変えていないファイルなので Issue にする

## 評価役の観点

- 同じ種類の箇所
