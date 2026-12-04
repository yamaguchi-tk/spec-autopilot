# ADR: origin/HEAD を引けない repo では handoff を止める

- 日付: 2026-12-05
- 状態: Accepted
- spec: docs/specs/2026-12-05-merged-origin-head

## Context
handoff は、この spec が変えたファイルから、既定のブランチを取り込んだだけのファイルを `main_only` で除いて記録し、done の後の merged はその記録で PR を見分ける。`main_only` は `refs/remotes/origin/HEAD` を引けないと空を返すので、origin の remote があっても fetch をしていない repo では、取り込んだファイルが記録に入り、それだけを変える別の spec の PR を merged が通す。

## 選択肢
1. handoff で止め、`git remote set-head origin --auto` を案内する: 得るもの: 見分けられない記録が残らない。直し方が 1 コマンドで、main が打てる。失うもの: origin/HEAD の無い repo では handoff が 1 回止まる（手元の 39 本中 1 本）
2. handoff は通し、記録に「統合先を引けなかった」印を残して、merged がその記録では code の PR を断る: 得るもの: handoff は止まらない。失うもの: マージの後は直せないので、その spec のマージは記録できないまま残る。印を読む分岐が merged にも増える
3. origin/HEAD が無いとき origin/main・origin/master を統合先とみなす: 得るもの: 止まらない。失うもの: 既定のブランチの名前を推測する代わりの経路を足す（後方互換の代わりの経路を足さない設計原則に反する）

## Decision
1 を選ぶ。止まる場所を、直せる時点（マージの前の handoff）に置き、判定の分岐を 1 か所だけ足す。

- 直し方: 入力の約束を変える
- メモ: handoff の前提に origin/HEAD を置き、無ければ作らせる
- 退けた: 要らなくする（main_only の除きを外すと、取り込んだファイルが常に記録に入り、#285 の見分けが崩れる）
- 価値観で退けた: origin/main・origin/master を推測する代わりの経路（利用者の CLAUDE.md の「後方互換のための互換レイヤーやフォールバック処理は追加しない」）
