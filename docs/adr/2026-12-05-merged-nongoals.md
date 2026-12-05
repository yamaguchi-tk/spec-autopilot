# ADR: 既定のブランチを見分けられない残りの形で、handoff と merged を止める

- 日付: 2026-12-05
- 状態: Accepted
- spec: docs/specs/2026-12-05-merged-nongoals

## Context
handoff は、この spec が変えたファイルから既定のブランチを取り込んだだけのファイルを `main_only` で除いて記録し、done の後の merged はその記録で PR を見分ける。PR #330 は origin/HEAD を引けない repo の handoff を止めたが、origin/HEAD が spec のブランチを指す repo、remote の名前が origin でない repo、PR #330 より前の版の記録の 3 つでは、見分けられないまま記録し、または読む。

## 選択肢
1. 3 つとも止める側に倒す（1・2 は handoff で直し方を案内して止め、3 は記録に main_head の欄を足して、欄の無い古い記録を merged が断る）: 得るもの: 見分けられない記録が残らず、読まれない。直す場所はマージの前の handoff で、main か人が直せる。失うもの: origin 以外の名前の remote を使う repo は rename が要る。古い記録の spec のマージは記録できない
2. 2 で origin の代わりに今のブランチの upstream の remote から既定のブランチを読む: 得るもの: rename が要らない。失うもの: main_only・lint・着手の fetch も同じ読み替えが要り、読む先が 2 通りになる
3. 3 で古い記録を、merged のときの origin/HEAD で除き直す: 得るもの: 古い記録の spec も記録できる。失うもの: マージの後の origin/HEAD は spec 自身を含むので、spec のファイルも除いて見分けられない

## Decision
1 を選ぶ。どの形も、見分けられないときに止める側へ倒し、止める場所を直せる時点に置く。

- 直し方: 入力の約束を変える
- メモ: handoff の前提に「origin という remote があり、origin/HEAD が spec のブランチでない」を置き、記録に除きの起点を残す
- 退けた: 要らなくする（main_only の除きを外すと、取り込んだファイルが常に記録に入り、#285 の見分けが崩れる）
- 価値観で退けた: upstream の remote を読む代わりの経路（利用者の CLAUDE.md の「後方互換のための互換レイヤーやフォールバック処理は追加しない」）
