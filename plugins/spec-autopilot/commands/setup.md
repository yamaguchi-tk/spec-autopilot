---
description: 利用する repo に、spec-autopilot 0.2.0 が要る設定を整える。state.json を git の追跡から外し、PR の CI を読める gh の状態を確かめる。1 回だけ打つ。
---

# /spec-autopilot:setup

1. 利用する repo の root で、spec の記録（state.json とそのロックファイル、fable-advisor の advisor.md、QA の qa.md）を git の追跡から外す。qa.md が新しいかは更新時刻で見るので、commit しない。

```
printf '%s\n' 'docs/specs/*/state.json' 'docs/specs/*/.state.json.*' 'docs/specs/*/advisor.md' 'docs/specs/*/qa.md' >> "$(git rev-parse --git-path info/exclude)"
```

2. PR の CI を読める状態か確かめる（`autopilot.py check` は `gh pr checks` が全部 pass のときだけ通り、`merge` は `gh pr merge` を打つ）。

```
gh auth status
```

3. repo の CI（GitHub Actions など）が、PR で受入テストと同じ検査を回すことを確かめる。無ければ、先に作る（check は CI の結果を見る）。

承認と lock は spec ごとに `/autopilot` が行う。実装役の model（sonnet・high）と評価役の model（opus・high）は agent の定義に固定してあり、ここでは選ばない。
