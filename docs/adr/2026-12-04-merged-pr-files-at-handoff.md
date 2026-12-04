# ADR: この spec が変えたファイルは、統合先に入る前の handoff で記録し、done の後の merged はその記録を読む

- 日付: 2026-12-04
- 状態: Accepted
- spec: docs/specs/2026-12-04-merged-pr-files
- 前の ADR: docs/adr/2026-12-04-merged-pr-files.md

## Context
R1 が評価役のレビューで 3 巡続けて high になった。1 巡目は `main_only` がマージ・fetch の後に spec 自身のファイルを外した。2 巡目は `git log --no-merges` が merge で取り込んだ既定のブランチの側を辿った。3 巡目は `--first-parent` を足しても、rebase で載せ替えた既定のブランチの commit が一本の線に乗って数えられた。行き詰まりを生んだ前提は「この spec が変えたファイルを、マージの後に git の履歴から引き直せる」で、これが崩れている。マージの後は、spec 自身の commit と、取り込んだ・載せ替えた既定のブランチの commit を、履歴の形からは見分けられない（統合先がもう spec を含むため）。

## 選択肢
1. spec が統合先に入る前に、この spec が変えたファイルを記録しておき、done の後の merged は記録を読む。記録するのは `overnight.py handoff`（評価役の commit は必ず handoff が今の HEAD で閉じた後に作られる）で、その時点の HEAD について `git diff --name-only <start か空の木>..HEAD` から `autopilot.main_only`（取り込んだ・載せ替えた既定のブランチだけが変えたファイル）を除いた集合を、handoffs の行に sha と一緒に残す。merged は、評価役の sha と同じ sha の handoffs の行の記録を使う。記録が無ければ断る: 得るもの: main_only がまだ正しく働く時点（統合先に入る前）で引くので、merge・rebase・squash のどの取り込みでも spec 自身のファイルだけになる。直しは overnight.py の中で済む。失うもの: この版より前に done にした spec は記録が無く、merged を断る（前の版の見分け方に戻す互換の枝は足さない）
2. merged の時点で、PR のマージ直前の base（`mergeCommit^1`）を統合先として main_only を引く: 得るもの: 記録を足さない。失うもの: rebase でマージした PR では mergeCommit の親が spec 自身の commit になり、正しい PR を断る。マージの commit を手元に fetch する前提が増える

## Decision
1 を選ぶ。行き詰まりの前提（マージの後に履歴から引き直す）に頼らない唯一の案で、2 は同じ前提の上の継ぎ足しになる。

- 直し方: 設計を変える
- 退けた: 要らなくする（見分けを外すと #285 の取り違えがどの PR でも起きる）
- 退けた: 入力の約束を変える（「spec のブランチを rebase しない」と約束すると、手順書が building の中で認める rebase〔c-build.md の C の 3〕と食い違う）
- 価値観で退けた: 記録の無い spec を前の版の見分け方で受ける互換の枝（循環的複雑度を増やす互換レイヤーは足さない。利用者の CLAUDE.md の設計原則）
