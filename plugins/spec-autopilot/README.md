# spec-autopilot

要件を人と詰めて spec 1 枚を承認したら、受入テストを lock し、実装役 1 体が実装し、決定論の check と評価役 1 回で確かめて、PR（範囲が「マージまで」ならマージ）まで人に聞かずに進めるハーネスです。出口は LLM ではなく `autopilot.py check` が決め、承認済みで未完了の spec は、今の HEAD で check が通るまで Stop hook が turn を終えさせません（commit も state.json も変わらないままの 2 回目は放します）。

## 使い方

```
/autopilot ブラウザで遊べる落ち物パズルを作りたい
/spec 障害調査が賢くなるようにしたい
```

要件と完了条件が書かれていない依頼は、`/spec` の速い往復の壁打ちで始まります。

1. **spec**: `docs/specs/<日付>-<slug>/spec.md` に 要点・目的・要件（`- R<n>:`）・物差し・自走の範囲 を書く。物差しは要件ごとに受入テストのコマンド（か `なし（理由）`）と、書き換えさせないファイルの glob（`- 守る:`）、skip などの逃げ道の許可（`- 逃げ道の許可:`）。`autopilot.py lint` が節と番号を確かめる
2. **承認**: 人の返事の後に `autopilot.py approve <dir> --by human`。人が返事を出せない自走では、fable-advisor の `承認: 可` を `advisor.md` に残して `--by-advisor`
3. **lock**: 受入テストを commit し、`autopilot.py lock <dir>` が、テストが HEAD で落ちることを確かめて、守るファイルの中身とコマンドを記録する
4. **実装と評価**: 実装役（Sonnet 5.5・high）が実装し、評価役（Opus・high）が 1 回、要件ごとに動かして確かめる。`autopilot.py review <dir> --high <件数>` で記録し、high が 2 回目になると blocked（人に戻す）
5. **check**: `autopilot.py check <dir>` が、受入テストを HEAD で回し、守るファイルの変化・逃げ道の文字列の増加・評価の記録・PR の CI（`gh pr checks`）を見る。通れば HEAD の sha と一緒に green を記録する
6. **マージ**: 範囲が「マージまで」なら `autopilot.py merge <dir>` が、今の HEAD の green があるときだけ `gh pr merge` を打つ

done・block・merged は `runs.jsonl`（`SPEC_AUTOPILOT_HOME`、無ければ `~/.claude/spec-autopilot`）に、版数・承認の時刻・承認からの分数つきで残る。`autopilot.py runs` が、最初の 5 本の分数・block・予算超えを数える。`/spec-autopilot:setup` で、state.json を git の追跡から外す。

## 変更点（0.2.0）

LLM の工程と手順を足し続けて遅く・止まりやすくなったので、必要なものだけに作り直した。

- 外したもの: 照合役・advice-checker・評価役の梯子（段の切り替え）・変異テスト・反証探し役（Stop hook の counter-evidence）・軽量フロー・大きさの判定・playbook・park・夜の見回り・段ごとの手順の md の大半・実装役と評価役の model 違いの定義。agent は実装役・評価役・fable-advisor の 3 体、hook は Stop・UserPromptSubmit・SessionStart の 3 つだけ
- 残したもの: 受入テストと守るファイルの lock、check が決める出口、評価役 1 回（物差しの spec でも本物の欠陥 2 件を見つけた）
- 0.1 系で夜の見回りの launchd のジョブを入れていたら、1 回だけ `launchctl bootout gui/$(id -u)/com.spec-autopilot.watch` で外し、`~/Library/LaunchAgents/com.spec-autopilot.watch.plist` を消す
- 字数: commands・agents・references の md は 1 本 4,000 字・合計 16,000 字、SessionStart の文は 800 字まで（`tests/test_context_budget.py` が守る）

### 0.1.55 に戻す方法

0.1.55 は git の tag `v0.1.55` で凍結してある。marketplace の追加し直しで ref に tag `v0.1.55` を指定して plugin を入れ直す。走っているセッションでは `/reload-plugins` を回す。

### 旧形式の spec の扱い

`## 物差し` の節が無い spec（0.1.x で承認した spec）は、0.2.0 の `lint`・`approve`・`check` が「0.1.55 の tag で終えるか、新しい形で書き直す」と断る。読み込む互換の層は無い。進行中の spec は 0.1.55 で終えるか、要件に対応する物差しの行を足して書き直し、承認し直す。

## 前提と制限

- Python 3.9 以上が要ります（標準ライブラリだけ）。git と、PR の CI とマージに使う `gh` も要ります
- 想定する脅威は事故と手抜き（実装役が受入テストを書き換える・skip や lint の抑止を足す・テストを先に落とさずに実装する）。state.json や spec.md を agent が意図して書き換える攻撃は考えない
- `approve --by human` は、UserPromptSubmit hook の記録（セッションごと）の時刻が spec.md の最後の変更より後かだけを見る。background の知らせや subagent の報告で hook が動くので、人に示して返事を受けてから打つ（transcript で出どころは確かめない）
- 設計の ADR は `docs/adr/2026-12-12-minimal-harness.md`
