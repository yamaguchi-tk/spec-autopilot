---
description: 利用する repo に、spec-autopilot 0.2.0 が要る設定を整える。state.json を git の追跡から外し、PR の CI を読める gh の状態を確かめる。1 回だけ打つ。
---

# /spec-autopilot:setup

1. 利用する repo の root で、spec の記録（state.json とそのロックファイル、fable-advisor の advisor.md、QA の qa.md）を git の追跡から外す。qa.md が新しいかは更新時刻で見るので、commit しない。

```
printf '%s\n' 'docs/specs/*/state.json' 'docs/specs/*/.state.json.*' 'docs/specs/*/advisor.md' 'docs/specs/*/qa.md' | while read -r p; do f="$(git rev-parse --git-path info/exclude)"; grep -qxF "$p" "$f" 2>/dev/null || printf '\n%s\n' "$p" >> "$f"; done
```

2. PR の CI を読める状態か確かめる（`autopilot.py check` は `gh pr checks` が全部 pass のときだけ通り、`merge` は `gh pr merge` を打つ）。

```
gh auth status
```

3. repo の CI（GitHub Actions など）が、PR で受入テストと同じ検査を回すことを確かめる。無ければ、先に作る（check は CI の結果を見る）。

4. 利用者の CLAUDE.md が PR のマージを 1 操作ごとに確認させていると、承認した spec でも `merge` の前で止まりうる。止めたくなければ、次のような例外を CLAUDE.md に足す。足すかは本人が決める。AI は CLAUDE.md を書き換えない。

```
spec-autopilot（`/autopilot`）の次のタスクでは、PR のマージは 1 操作ごとの確認なしに実行してよい。
- 人が承認した spec で、spec の `- 範囲:` にある PR のマージ
- fable-advisor の `承認: 可` で承認した spec で、同じ範囲にある PR のマージ
`terraform apply` など 1 操作ごとの確認が要る操作と、範囲の外の操作は、この例外に入れない。
```

承認と lock は spec ごとに `/autopilot` が行う。実装役の model（sonnet・high）と評価役の model（opus・high）は agent の定義に固定してあり、ここでは選ばない。
