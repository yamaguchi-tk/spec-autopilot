# ADR: 依る spec を block から戻したら、後の spec の古い待ちの記録を消す

- 日付: 2026-12-04
- 状態: Accepted
- spec: docs/specs/2026-12-04-stale-waiting-on

## Context
後の spec B の waiting_on（依る spec A が block）は、lineup.py next が B に着手するときか、B が着手できない形のときにだけ消える。A を approve・resume で block から戻しても B に触れないので、次の next まで status・朝の報告・通知が古い理由を出す（Issue #248）。

## 選択肢
1. A を block から戻す道が全部通る take_over（セッションの記録に足す処理）で、依る spec との対の記録（lineup-after.json）から A に依る queued の spec を引き、その waiting_on を消す
2. status（handbook.py）と朝の報告（morning.py）が waiting_on を読むときに、依る spec の今の phase を引き、block でなければ出さない
3. waiting_on を保存せず、読むたびに lineup.py の判定で理由を作り直す

## Decision
1 を選ぶ。状態を変えた側が導いた記録を捨てる形で、書く・消す側（lineup.py と take_over）だけが waiting_on を扱い、読む側は今のままにできる。A がまた待たせる状態なら、次の next が今のまま書き直す。

- 直し方: 設計を変える
- 退けた: 要らなくする（案 3。既存の手順の lineup.py next は、A が building に戻った間は「自走中の spec がある」で先に終わり B の記録に届かないので、今の手順では A を戻した時点に古い記録を消せない。waiting_on を外して読むたびに作り直すと、同じ理由の知らせを繰り返さない記録も失い、next のたびに知らせが出る）
- 退けた: 入力の約束を変える（待ちの記録を読む側が依る spec の phase を渡す約束にしても、朝の報告の層は依る spec を引けない）
- 価値観で退けた: 2（morning.py は deploy・transcript・stages・state だけを import する下の層で、依る spec を引くには lineup の層の記録と対を読む必要があり、層の決まりに反する）
- 価値観で退けた: take_over を autopilot.py に置いたまま行を足す（autopilot.py は 1,511 行で、利用者の規則の目安 1,500 行を超えた既存ファイルは行を増やさない。新しい waits.py へ移してから足す）
- 価値観で退けた: 同じセッションの記録だけから後の spec を引く（人が A を戻すのは B を承認した夜のセッションと別のことが多く、目的の主な場面を外す。対の記録はセッションによらない）
- 価値観で退けた: take_over と消す処理を session.py か after.py に置く（両方とも scripts のうち stages だけを import する層の決まりがテストにあり、state を読むと崩れる）

- リファクタ: 人の発言「リファクタを入れて」で、take_over を waits.py へ、対の記録を書く remember を対の記録を読む after.py へ移し、autopilot.py を 1,500 行の目安の中に戻す（take_over だけでは 1,502 行で届かない）
- 承認の後の人の決定（2026-12-04）: R5 で書き換えてよいテストに、tests/test_import_layers.py::test_autopilot_imports_twenty_two_scripts_modules の数（autopilot.py が waits を import するので 23 から 24）を含める。人の発言「OK」（構造を確かめるテストで挙動は変えない、という推奨への返事）

## Consequences
承認のときに対の記録を書いた後の spec は、どのセッションで A を戻しても、その時点で待ちの行が消える。対を持たない後の spec は、その spec の次の next まで残る。B の理由が「依る spec を名前で 1 本に決められない」で、同じ名前の spec を承認し直したときも消え、次の next が書き直して 1 回知らせ直す。take_over は新しい waits.py（state・session・after だけを import する）に移り、light.py は waits.take_over を呼ぶ。
