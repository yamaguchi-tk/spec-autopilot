# spec-autopilot

spec-autopilot は、Claude Code の plugin です。依頼を 1 つ渡すと、計画への合意を待たずに、実装・評価・PR（許可があればマージ）まで進めます（`/autopilot`）。マージの前に、作った経緯を知らない評価役が、依頼の原文から終わりの条件を書き出し、本物を動かして確かめます。

使い方・前提と制限は [plugins/spec-autopilot/README.md](plugins/spec-autopilot/README.md) にあります。設計の判断は [docs/adr/](docs/adr/) にあります。

## 導入（Claude Code）

```text
/plugin marketplace add yamaguchi-tk/spec-autopilot
/plugin install spec-autopilot@spec-autopilot
```

## この repo の履歴

この repo は、作者の private repo から spec-autopilot だけを切り出して、1 commit で始めています。文書の中の `#NNN` は、切り出す前の private repo の PR 番号で、この repo の Issue・PR とは別のものです。

この repo 自身の開発ルールは [CLAUDE.md](CLAUDE.md) にあります。

## ライセンス

[MIT](LICENSE)
