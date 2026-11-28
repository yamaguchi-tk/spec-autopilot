# ADR: overnight.py の朝の報告と通知を下の層の morning.py に出す

- 日付: 2026-11-29
- 状態: Accepted
- spec: docs/specs/2026-11-29-cycle-overnight-morning

## Context
7 本目の子の後、import の輪は autopilot・overnight の 2 つで残る。autopilot.py が overnight.py の report・notify を呼び、overnight.py が autopilot.py を import するため。report・notify・task_rows は、autopilot.py の名前のうち state.py・stages.py にあるものだけを使う。report は循環的複雑度が警告の目安を超え、指標の道具は関数を名前で突き合わせる（同じ名前の report が out.py・watch.py にある）ので、そのまま新しいモジュールに移すと複雑度の悪化と出る。

## 選択肢
1. report・task_rows・notify を新しい morning.py に移し、report は呼ぶ順と行の文を変えずに ccn 10 以下の補助に分ける。morning.py は deploy・ladder・transcript・stages・state だけを import する。写しで測ると、輪 0、悪化 0、morning.py の LCOM4 1・fan-out 5
2. report を分けずにそのまま移す: 新しいモジュールの ccn の高い関数として悪化に数えられ、親の R5 に当たる
3. report・notify を既存の下の層（deploy.py・ladder.py）に置く: 置いた先の LCOM4 が上がり、役の違う関数が 1 つに入る
4. autopilot.py が report・notify を関数の引数で受け取る: 呼ぶ側の CLI の入口が autopilot.py なので、渡す側が無い
- 価値観で退けた: autopilot.py の done・block が朝の報告と通知を出すのをやめる（挙動を変える。親の spec の非目標）

## Decision
1 を選ぶ。task_rows・notify は中身を変えずに移し、report は補助に分ける。autopilot.py は `import morning` で morning.report・morning.notify を呼ぶ（`from morning import report` は out.report と名前がぶつかる）。overnight.py は morning から notify・report・task_rows を import するので、lineup.py とテストの overnight.notify はそのまま動く。

- 直し方: 設計を変える
- 退けた: 要らなくする（朝の報告と通知は done・block と overnight.py の CLI が使う。消せない）
- 退けた: 入力の約束を変える（state.json や qa.md の形を変えても、autopilot.py が報告を出す依存は残る）

## Consequences
- scripts の import の輪は 0 になる
- autopilot.py の fan-out は 20、LCOM4 は 8 のまま（親の R5 のただし書きで数えない値も変わらない）
- overnight.py は morning から import した notify を持ち、入口の名前として lineup.py とテストが使い続ける（autopilot.py 経由の出し直しではない）
