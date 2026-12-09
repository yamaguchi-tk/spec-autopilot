# #300 見回り役の watch-report.md を main の git が 2 件追っていて、実行の記録に数えるかが決まっていない

## 何が起きるか

見回り役（アプリの再起動で止まったセッションを起こし直す、セッションの外のスクリプト）が spec のディレクトリに書く `watch-report.md` を、main の git がまだ 2 件追っている。

- `docs/specs/2026-12-01-batch-approval-texts/watch-report.md`
- `docs/specs/2026-12-01-batch-wait-readers/watch-report.md`

`docs/specs/.gitignore` が無視する実行の記録は 3 種類（state.json・awaits.jsonl・handoff.md）だけで、`watch-report.md` は入っていない。`autopilot.py init` の NOTE も、この 3 種類しか数えない。

## 再現の手順

```bash
git ls-files 'docs/specs/*/watch-report.md'
```

2 件が出る。

## 今の害

SessionStart の hook がこの報告を読むのは、その spec の state.json がある worktree だけ。state.json は git が追わないので、新しい worktree では読まれず、今は害が出ていない。

## 決めること

`watch-report.md` を実行の記録に数えるか。数えるなら、.gitignore と init の glob に足し、2 件を index から外す。数えないなら、このまま閉じる。

## 見つけた経緯

PR 294（faster-runs の state.json を git の追跡から外す）の評価で low として挙がった。PR 294 の spec は .gitignore を変えることを非目標にしたので、そこでは直していない。

