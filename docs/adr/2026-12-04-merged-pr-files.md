# ADR: done の後の merged は、head の形ではなく PR が変えたファイルでこの spec の PR かを見分ける

- 日付: 2026-12-04
- 状態: Superseded（docs/adr/2026-12-04-merged-pr-files-at-handoff.md）
- spec: docs/specs/2026-12-04-merged-pr-files

## Context
範囲が「PR まで」の spec の done の後の merged は、head が評価役の commit を含むか、spec の置き場の外が評価役の commit と同じかで、この spec の PR かを決めている。後に積んだ別の spec の PR の head も評価役の commit を含むので受けてしまい（Issue #285）、stacked PR の最後でない PR の head はどちらにも当たらないので、いつも断る（Issue #279）。head の形は「どの commit の上にあるか」を言うだけで、「その PR が何を変えたか」を言わないのが共通の原因である。Update branch で既定のブランチを取り込んだ head は、評価役の commit からの差分に既定のブランチの変更を含むので、head と評価役の commit の差分で線を引くと、正しい PR を断る。

## 選択肢
1. GitHub が返す PR の変えたファイルの一覧を、この spec が起点から評価役の commit までに変えたファイルと比べる。外の code のファイルがあるか、重なりが無ければ断り、PR の code のファイルの中身が評価役の commit と違えば unreviewed の印を付ける: 得るもの: #285 と #279 を 1 つの判定で直し、今の 2 つの見分け（含むか・置き場の外が同じか）を外せる。Update branch の head も正しく扱う。失うもの: gh の一覧は 100 件で切れるので、100 を超えるファイルの PR は記録できない。この spec のファイルだけを変える別の spec の PR は見分けられない
2. head と評価役の commit の差分が、置き場・テスト・文書の外に及べば断る（#285 の案）と、ERROR の文に「最後の PR だけを記録する」と書く（#279 の案）: 得るもの: gh の呼び出しを変えない。失うもの: Update branch の head を断る。stacked PR は最後の 1 本しか記録できず、判定が 3 つに増える

## Decision
1 を選ぶ。判定を足さずに置き換えるので、仕組みが減る。100 件の上限は、spec の大きさの上限（400 行）では当たりにくく、当たったら断って人に知らせる。

- 直し方: 設計を変える
- 退けた: 要らなくする（done の後の merged の見分けを外すと、#285 の取り違えがどの PR でも起きる。記録の正しさが目的なので外せない）
- 退けた: 入力の約束を変える（「最後の PR だけを渡す」と約束しても、別の spec の PR を渡し違える #285 は防げない）
- 価値観で退けた: gh api のページ送りで全部のファイルを取る（観測した失敗が無い。YAGNI）

## 実装で変えたこと
- この spec が変えたファイルは、spec の作り方の `main_only` ではなく、`git log --no-merges --format= --name-only <start>..<評価役の sha>` で引く。`main_only` は、spec がもう統合先に入った後（人がマージして fetch した後。done の後の merged はいつもこの形）に spec 自身のファイルも外すので、正しい PR を R1 で断った（評価役の high）。`--first-parent` を足して、取り込みの merge commit と、取り込んだ既定のブランチの側の commit を辿らない（足さないと、取り込んだ x.js を変える別の spec の PR を R1 で断れなかった。評価役の 2 巡目の high）
