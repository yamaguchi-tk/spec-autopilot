# spec-autopilot

依頼を 1 つ渡すと、実装から PR（許可があればマージ）まで進める Claude Code の plugin です。途中の進め方は決めません。決めているのは入口と出口と、種類ごとの注意だけです。

- 入口（`commands/autopilot.md`）: 依頼の原文に、原文より狭めた点・目的・終わりの条件・分かっていること・許可を足し、返事を待たずに進む。待つのは、目的が読み取れないか、人が決めること（権限を広げるなど）・人の操作（認証など）が要るとき
- 出口（`agents/autopilot-reviewer.md`、Opus・high）: 作った経緯を渡されない評価役が、本物を動かして終わりの条件を確かめる。直すべき重大な指摘（high）が 0 のときだけ、確かめた commit を指すマージのコマンドを返す
- 種類ごとの playbook（`references/`）: リファクタ・Import・IaC の依頼では、合う 1 本だけを、作る側と評価役の両方が読む

## 使い方

```
/autopilot ブラウザで遊べる落ち物パズルを作りたい
```

向くのは、通す・止めるの判定を変える、同じことに道がいくつもある、間違えたときの影響が大きい、のどれかに当たる変更です。簡単な依頼は、plugin を使わずに頼むほうが安く済みます（この repo の Issue 5 題の比較で、費用は plugin なしの約 3 倍、結果がはっきり良かったのは 2 題）。

どこまで進めてよいかが依頼に無ければ PR まで進め、マージの前に 1 回聞きます。利用者の CLAUDE.md がマージなどを 1 操作ごとに確認させているなら、そちらに従います。

## 前提と制限

- git と、PR とマージに使う `gh` が要ります
- 手順を守ったかを機械で検査しません。守るかは本文と評価役にかかります
- 想定する脅威は事故と手抜きです。agent が意図して規則を破ることは考えません

## 0.2 系から更新するとき

承認・lock・check などの命令、`state.json`、hook、`/spec`、`/spec-autopilot:setup` は無くなりました。0.2 系の spec は続けられません。進行中の spec を終えてから更新してください。戻すときは、marketplace の追加し直しで ref に tag `v0.2.16` を指定して入れ直し、走っているセッションで `/reload-plugins` を回します。理由は [ADR](../../docs/adr/2026-12-23-minimal-autopilot.md) にあります。

0.1 系の夜の見回り役（launchd のジョブ）を入れていたら、1 回だけ `launchctl bootout gui/$(id -u)/com.spec-autopilot.watch` で外し、`~/Library/LaunchAgents/com.spec-autopilot.watch.plist` を消します。
