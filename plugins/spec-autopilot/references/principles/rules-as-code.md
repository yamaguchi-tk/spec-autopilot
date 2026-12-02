原則のファイル。原則の索引 `references/principles/index.md` から読まれる。

## 規則は仕組みにする

script・hook が止める・通すを判定している規則は、判定のコード（plugin の `scripts/`・`hooks/`）が正本で、この手順書には写さない。main は、CLI と hook が出す ERROR・NOTE の文に従う。

この repo で手順書を直す人向け: どの規則がどこで判定されるかの対応表は `docs/specs/2026-12-02-handbook-router/map.md` にある（plugin の外にあるので、plugin だけを入れた repo では読めない）。
