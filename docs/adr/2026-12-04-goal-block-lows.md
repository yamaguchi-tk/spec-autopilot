# ADR: CLI の入口の断り方を 1 つの関数にまとめ、相談役が否を返した子にも親を写す

- 日付: 2026-12-04
- 状態: Accepted
- spec: docs/specs/2026-12-04-goal-block-lows

## Context
PR 296（spec 2026-12-04-goal-block-continue）で直さずに残した low を直す。人の発言は「lowも修正して」。

- spec.md の無い spec のディレクトリに `light.py approve`・`lineup.py hold` を打つと FileNotFoundError の traceback になる。autopilot.py・overnight.py の入口の断り方（state.detached_error）が、light.py・lineup.py の入口には無い
- 権限の無い spec のディレクトリ（chmod 0）に overnight.py・light.py・lineup.py を打つと PermissionError の traceback になる。autopilot.py の main にだけ 1 行にする処理がある。detached_error は os.path.isfile で見るので、読めない state.json は「無い」と見て断らない
- 相談役が否を返して承認されなかった子は、state.json に親が写らない。その子の spec.md を commit してからブランチを切り替えると、その子の要件が子の無い要件に見える
- 作り直しの ADR（2026-12-04-goal-block-continue-detached）の Consequences の「lineup.py は spec のディレクトリを 1 つずつ受け取る入口でない」は、`lineup.py hold <dir>` について正しくない
- test_goal_block.py の overnight.py の断る側の一覧に applied が無い

## 選択肢
1. state.py に、入口の 2 つの断り方（spec.md の無い spec のディレクトリと、PermissionError）をまとめた 1 つの関数を置き、autopilot.py・overnight.py・light.py・lineup.py の main がそれを通してサブコマンドを呼ぶ。相談役の否で子の承認を断るときは、子の spec.md が親と親の要件を読める形なら、state.json に親を写してから断る
2. light.py・lineup.py の main に、autopilot.py と同じ try と detached_error の呼び出しを写す（同じ 4 行が 4 か所に並ぶ）
3. 否の子は、手順で spec.md を commit させない（今の手順の約束のまま。破ると子の無い要件に見える）

## Decision
1 を選ぶ。入口の断り方が 1 か所になり、新しい CLI を足しても同じ関数を通せば同じに断る。autopilot.py の main は同じ関数を使って短くなる（1500 行を超えるファイルを増やさない）。否の子に親を写すのは、goal の受け持ちの表と同じ記録（state.json の parent）を、承認の成否によらず残すためで、承認の判定は変えない。

- 直し方: 設計を変える
- 退けた: 要らなくする（spec のディレクトリに CLI を打つ入口は無くせない）
- 退けた: 入力の約束を変える（3。手順の約束は守られないことがある。今の low はその場合の穴）
- 価値観で退けた: 2（同じ処理の写しが 4 か所。DRY）

## Consequences
spec.md の無い spec のディレクトリと権限の無い spec のディレクトリには、4 つの CLI のどのサブコマンドも 1 行の ERROR で終わる（autopilot.py の status・goal と、spec.md 無しで動く lineup.py next は、spec.md が無くても動く）。否の子の state.json には親が写るが、phase は discovery のまま。
