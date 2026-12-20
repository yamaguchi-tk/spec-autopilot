# spec-autopilot

人が判断するのは、目的・課題・期待する動作・QA 方法・自走の範囲と、技術選定・やり直すと高くつく設計だけ。残り（要件・受入テスト・実装・設計）は AI が決めて PR ごとに書き換え、期待する動作が全部 QA で確かめられるまで PR を続けるハーネスです。出口は LLM ではなく `autopilot.py check` と `qa` が決め、承認済みで未完了の spec は、Stop hook が、その spec を進めている会話（命令を最後に打った会話）の turn を終えさせません（進展の無い 2 回目は放します）。

## 使い方

```
/autopilot ブラウザで遊べる落ち物パズルを作りたい
/spec 障害調査が賢くなるようにしたい
```

1 本の PR で終わり、戻せる簡易な依頼は、spec なしで、手順を示して PR まで自走します（`/spec` の 0）。調査の報告に目的・期待する動作が書かれ、人が「やって」「全部」「進めて」と同意で答えたときは、その報告を依頼文に数え、fable-advisor の可で承認して進みます（範囲は報告か答えにあるものまで、無ければ「PR まで」）。人に聞くのは、報告の後に見つかった技術選定・やり直すと高くつく設計だけで、人の作業と許可は、その操作に着いたときに 1 回聞きます（「やって」と一緒に書いた許可は聞き直しません）。ほかは、合意の節が無ければ `/spec` の壁打ちで始まります。

流れは spec → 承認 → lock → 実装と評価（実装役は Sonnet 5.5・high、評価役は Opus・high）→ check → マージと QA。手順は `commands/autopilot.md` にあります。

人に戻した spec（`block`）は、人の返事の後に `resume` で続きから進みます。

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
- `approve --by human` と `resume` は、会話の記録に、spec.md の最後の変更（resume は block）より後の人の普通の文があるかを見る。予約・agent の報告・スラッシュコマンドだけの返事・headless（`claude -p`。`--by-advisor` で）は数えない。Claude Code 2.1.204 以降
- 字数の上限は `tests/context-budget.json`。設計の ADR は `docs/adr/2026-12-16-agree-on-goal-only.md`、`docs/adr/2026-12-16-keep-going-without-human.md`
