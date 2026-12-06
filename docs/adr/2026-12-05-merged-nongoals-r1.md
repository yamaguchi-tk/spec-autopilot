# ADR: R1 は、マージを記録していない実装役の commit が origin/HEAD に入っているかで止める

- 日付: 2026-12-05
- 状態: Accepted
- spec: docs/specs/2026-12-05-merged-nongoals
- 前の ADR: docs/adr/2026-12-05-merged-nongoals.md（R1 の作り方だけを置き換える）

## Context
R1（origin/HEAD がこの spec の commit を含む repo で handoff を止める）は、評価役の 3 巡で 3 回 high になった。1 巡目はブランチの名前で比べて、既定と同じ名前のブランチで止めすぎた。2 巡目は起点から HEAD までの first-parent の線を spec の commit とみなし、早送り・rebase で取り込んだ既定のブランチの commit でも止めた。3 巡目は dispatch ごとの最後の commit を見たが、spec の PR を merge commit でマージした後の後続の PR（references/after-pr.md の 6）で、マージ済みの前の dispatch の tip が origin/HEAD に入って止まった。行き詰まりを生んだ前提は「この spec の実装役の commit が origin/HEAD に入るのは、見分けられない形のときだけ」で、PR をマージした後は正しく入る。

## 選択肢
1. dispatch ごとの最後の commit のうち、state.json の merges に記録したマージの head の祖先であるもの（マージ済み）を除き、残りのどれかが origin/HEAD に入っているときだけ止める: 得るもの: マージを記録した後の後続の PR は止まらず、マージを記録する前に spec の commit が既定に入った形は止まる。失うもの: merge commit か早送りでマージしたのに merged を記録していない間に打った handoff は止まる（止める側。squash・Rebase and merge でマージしたときは、dispatch の tip の sha が origin/HEAD に入らないので止まらない）
2. 最後の dispatch の commit（今の HEAD）だけを見る: 得るもの: 判定が単純。失うもの: 前の dispatch の commit を既定に push した後に、まだ push していない commit を積んだ形を見逃す

## Decision
1 を選ぶ。マージを記録した commit は既定に入っていて正しいので除き、記録していない commit が既定に入る形だけを止める。2 は前の dispatch の分を見逃す。

- 直し方: 設計を変える
- 退けた: 要らなくする（R1 の止めを外すと、spec の commit を既定に入れた repo で記録が空になり、merged がこの spec の PR を断る）
- 退けた: 入力の約束を変える（「spec の commit を既定に入れない」は handoff の前提に置けない。マージの後の後続の PR では、前の commit が既定に入るのが正しい形）
