# ADR: 実行の記録は docs/specs/.gitignore で外し、goal は作業ツリーだけを読む

- 日付: 2026-12-01
- 状態: Accepted
- spec: docs/specs/2026-12-01-ignore-run-records

## Context
state.json・awaits.jsonl は自走の実行の記録で、Stop hook・SessionStart・check・lineup は作業ツリーのファイルを読む。done の記録はマージの後にブランチへ commit するので main に載らず、main の作業ツリーには古い state.json が残る。子を同じ worktree でブランチを切り替えて回すと、追っている state.json はブランチの版に戻るので、goal は子のブランチを `git show` で読む merged_child.py を足して補っていた。人は「不要ならignoreでいい ADRとSpecは管理したい」と言った。

## 選択肢
1. init が docs/specs を追う repo の `docs/specs/.gitignore` に `*/state.json`・`*/awaits.jsonl` を足し、追っている記録は NOTE で外し方を示す。goal は作業ツリーだけを読み、merged_child.py を消す。この repo は記録を `git rm --cached` で外す
2. この repo の root の .gitignore だけで外し、plugin は今のまま: 利用する repo では state.json を追ったままで、ブランチを切り替えると子の done が消えるので merged_child.py を消せない
3. init が追っている記録を自分で `git rm --cached` する: init が利用する repo の index を黙って変える
- 価値観で退けた: done の記録を main に載せる仕組みを足す（マージの後にもう 1 本 PR を出すなど。人が要らないと言った記録のために仕組みを増やす。YAGNI）

## Decision
1 を選ぶ。

- 直し方: 要らなくする
- 退けた: 入力の約束を変える（記録を repo の外の置き場に移すと、spec のディレクトリで記録を探す部品を全部変えることになり、ignore で目的に届く）

## Consequences
- 実行の記録は作業ツリーにだけ残り、ブランチを切り替えても消えない。worktree を消すと記録も消える（runs.jsonl は repo の外にあり残る）
- ほかの worktree で進んでいる spec は、この変更を取り込むと、変えていない state.json が作業ツリーから消える。取り込む前に控える
- 利用する repo では、R2 の NOTE を見た人が外すまで、追っている記録が残る
