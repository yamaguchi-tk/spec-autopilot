# ADR: 着手の lint の前に統合先を取り寄せ、統合先にマージ済みの変更を数えない

- 日付: 2026-12-01
- 状態: Accepted
- spec: docs/specs/2026-12-01-cna-8-fetch-before-start
- 親の ADR: docs/adr/2026-12-01-cut-needless-approvals.md

## Context

目的の spec（docs/specs/2026-12-01-cut-needless-approvals）の R7 を受け持つ子である。

- 着手の lint と大きさは、state.json の start から数え、手元の refs/remotes/origin/HEAD だけが変えたファイル（main_only）を除く（plugins/spec-autopilot/scripts/autopilot.py:391-406）
- 着手（plugins/spec-autopilot/scripts/lineup.py の start）は fetch しない。fetch するのは、依る spec の先端を手元に持たないときの put_on だけである（lineup.py:84-90）
- 手元の origin/HEAD が前の子のマージより古いと、前の子の変更まで数えて block になり、人が承認し直す。同じ症状の別のセッションでは、手で fetch すると検査が通った（親の ADR の「足した決定」）

## 選択肢

1. 着手（start）で、lint の前に put_on と同じ打ち方で統合先を fetch する。数え方（main_only）は変えない。fetch できなければ block の理由に書く
   - 得るもの: 前の子のマージを数えない。変えるのは start の 1 か所
   - 失うもの: 着手のたびに 1 回 fetch する
2. 着手が block になったら、人が手で fetch して承認し直す（今の道）
   - 得るもの: コードを変えない
   - 失うもの: 目的の「無駄な承認」が残る
3. 数え方（main_only）を変え、統合先の最新を remote に問い合わせて数える
   - 得るもの: 手元の ref に頼らない
   - 失うもの: lint の大きさの検査と、ほかの子が使う数え方に響く

## Decision

1 を選ぶ。

- 直し方: 局所の継ぎ足し
- 退けた: 要らなくする（着手の前に人や main が手で fetch するやり方は（手順書に定めは無く、観測では手で fetch して検査が通った）、子と着手を main と script が人に聞かずに進める流れ〔lineup.py next〕の中に打つ所が無く、手で打つ人がいない夜の間は block のまま朝まで止まる。目的の「無駄な承認」が減らない）
- 退けた: 入力の約束を変える（着手の数え方は script が手元の origin/HEAD で決めるので、spec や block の理由の書き方を決めても古い origin/HEAD は直らない）
- 退けた: 設計を変える（remote に問い合わせて統合先の変更を数える数え方に作り直しても、着手の時点で remote に届かなければ数えられないのは fetch と同じで、目的に届く範囲は増えない。数え方には統合先だけが変えたファイルを除く仕組み〔main_only〕が既にあり、足りないのは手元の ref を新しくすることだけである）

## Consequences

- 着手は lint の前に統合先を fetch する。統合先にマージ済みの変更は、手元の origin が古くても数えない
- fetch できないときは今のとおり数え、block の理由に fetch できなかったことが残る
