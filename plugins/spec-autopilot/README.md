# spec-autopilot

人と合意するのは、目的・課題・期待する動作・QA 方法・自走の範囲と、後から直しにくいか影響が大きい設計だけ。残り（要件・受入テスト・実装・設計）は AI が決めて PR ごとに書き換え、期待する動作が全部 QA で確かめられるまで PR を続けるハーネスです。出口は LLM ではなく `autopilot.py check` と `qa` が決め、承認済みで未完了の spec は、Stop hook が、その spec を進めている会話（命令を最後に打った会話）の turn を終えさせません（commit も state.json も変わらないままの 2 回目は放します）。

## 使い方

```
/autopilot ブラウザで遊べる落ち物パズルを作りたい
/spec 障害調査が賢くなるようにしたい
```

合意の節が書かれていない依頼は、`/spec` の速い往復の壁打ちで始まります。

1. **spec**: `docs/specs/<日付>-<slug>/spec.md`。合意の節（要点・目的・課題・期待する動作 `- B<n>:`・QA 方法・先に決めること `- D<n>:`・自走の範囲）と、AI が決める節（要件 `- R<n>:`・物差し）。人の作業と要る許可は自走の範囲の `- 人の作業:` に書き、承認の前に 1 回で頼む（無いと承認できない）。`autopilot.py lint` が節と番号を確かめる
2. **承認**: 合意の節の sha に結ぶ。人の返事の後に `approve --by human`。依頼に合意の節と許す範囲がそろっていれば、fable-advisor の `承認: 可`（`advisor.md`）で `--by-advisor`。不可なら、AI が決めてよい部分は直して見せ直し、人しか決められないことだけ人に聞く。人が承認した合意の節の変更は、人だけが承認し直せる
3. **lock**: 受入テストを commit し、`lock` が HEAD で落ちることを確かめて、守るファイルとコマンドを記録する。打ち直しは fable-advisor の可が要る（不可なら所見に沿って直して見せ直す）
4. **実装と評価**: 実装役（Sonnet 5.5・high）と評価役（Opus・high）。同じ原因の high が続くなら、直し方ではなく設計を変える。迷えば fable-advisor に相談できる（check は可を求めない）
5. **check**: 受入テスト・守るファイル・逃げ道・評価・CI を見て green を記録する
6. **マージと QA**: 範囲が「マージまで」以上なら `merge`。マージの後に評価役が QA で `qa.md`（`- B<n>: 満たす`）を書き、`qa` が全部満たしたときだけ done にする。残りがあれば、次の PR の要件と受入テストを書いて `lock`

人に戻した spec（`block`）は、人の返事の後に `resume` で続きから進みます。合意の節を変えたときだけ承認し直します。

`state.json`・`qa.md`・`advisor.md` は git に入れません（`/spec-autopilot:setup`）。承認・done・block・再開・マージと、承認の後に人が発言した時刻（文の中身は残さない）は `runs.jsonl`（`SPEC_AUTOPILOT_HOME`、既定 `~/.claude/spec-autopilot`）に残り、`autopilot.py runs` が、spec ごとの分数・人に戻した回数と理由・人の発言の数を出します。費用・日数・PR の本数の上限はありません。

## 更新の前に承認した spec

前の形の spec を読む互換は無い。進行中の spec は、新しい節（課題・期待する動作・QA 方法・先に決めること）を足し、承認し直す。`## 物差し` が無い 0.1.x の spec は、0.1.55 の tag（`v0.1.55`）で終えるか、書き直す。

## 変更点（0.2.0）

0.1 系の夜の見回り役の launchd のジョブを入れていたら、1 回だけ `launchctl bootout gui/$(id -u)/com.spec-autopilot.watch` で外し、`~/Library/LaunchAgents/com.spec-autopilot.watch.plist` を消す。0.1.55 に戻すときは、marketplace の追加し直しで ref に tag `v0.1.55` を指定して入れ直し、走っているセッションで `/reload-plugins` を回す。

## 前提と制限

- Python 3.9 以上が要ります（標準ライブラリだけ）。git（2.40 以上。lock の後に既定のブランチを取り込んで守るファイルが変わったときに `git merge-tree --merge-base` を使う。古い git では、そのとき検査が「読めない」で止まる）と、PR の CI とマージに使う `gh` も要ります
- Fable を使えず fable-advisor の起動が model の利用不可で失敗したときは、同じ役を Opus（`model: opus`）で起動し、その可で承認と lock の打ち直しが通る。確認の質は変わりうる
- 利用者の CLAUDE.md が PR のマージを 1 回ずつ確認させていると、承認した spec でもマージの前で止まりうる。足せる例外の文例は `/spec-autopilot:setup`。足すかは本人が決め、AI は CLAUDE.md を書き換えない
- 想定する脅威は事故と手抜き。state.json・spec.md・advisor.md・qa.md を agent が意図して書き換える攻撃は考えない
- `approve --by human` と `resume` は、会話の記録に、spec.md の最後の変更（resume は block）より後の人の普通の文があるかを見る。予約・agent の報告・スラッシュコマンドだけの返事・headless（`claude -p`）の入力は数えない（headless は `--by-advisor`）。要 Claude Code 2.1.204 以降。人に示して返事を受けてから打つ
- 字数の上限は `tests/context-budget.json`。設計の ADR は `docs/adr/2026-12-16-agree-on-goal-only.md`、`docs/adr/2026-12-16-keep-going-without-human.md`
