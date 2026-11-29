# ADR: 軽量フローの M の道を、手順と README の今の節に足す

- 日付: 2026-11-29
- 状態: Accepted
- spec: docs/specs/2026-11-29-light-advisor-docs

## Context
前の子で light.py が M を相談役 2 段で受ける。手順（commands/autopilot.md の L）と README は軽量フローを S だけと書く。

## 選択肢
1. L と README の今の節に、M の道と止まる条件を足す
2. M の道を別の節にする: L と同じ手順の大半を写すことになる
- 価値観で退けた: 手順を書かずに SessionStart の規則だけで伝える（L を読む main が S だけと読み、道を選べない）

## Decision
1 を選ぶ。

- 直し方: 局所の継ぎ足し
- 退けた: 要らなくする（手順に無い道は main が選べない）
- 退けた: 入力の約束を変える（approve の引数や spec の書き方を変えても、main が L を読んで S だけと受け取れば M の道を選ばない）
- 退けた: 設計を変える（M の道を別の節に組み直しても L の大半の写しになるだけで、L の S だけと読める文が残れば main の選び方は変わらない）

## Consequences
- main は L を読んで M の道を選べる
