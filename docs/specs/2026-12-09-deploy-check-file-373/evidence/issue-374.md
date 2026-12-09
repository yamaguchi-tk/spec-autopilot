# deploy の確かめの lint がファイル名を拒み、await のファイル名の照合（workflow の ID）に届かない

## 何が起きるか

`overnight.py await --kind deploy` は、`- デプロイの確かめ:` に `.yml`/`.yaml` で終わる名前（ファイル名かパス）を書くと、`gh workflow list` でその workflow の ID を決め、run を `workflowDatabaseId` で照らすようになった（PR は claude/await-deploy-workflow-file のもの）。

一方、lint（`scripts/deploy.py` の `deploy_check_lint`）は、spec の repo に `.github/workflows` があると、名前を workflow の表示名（`name:` の値）の集合とだけ比べる。そのため `apply.yaml` のようなファイル名は ERROR になり、案内は表示名（`apply`）へ誘導する。

結果として、ファイル名の照合は、lint がこの検査をしなかった spec（repo の root に `.github/workflows` が無いなど）にしか届かない。lint が勧める表示名は、同じ表示名の別のファイルの run にも当たる（#373 の形）。

## 再現

1. `.github/workflows/apply.yaml`（`name: apply`）がある repo で、spec に `- デプロイの確かめ: apply.yaml` と書く
2. `autopilot.py lint <dir>` を回す
3. 「`apply.yaml` は .github/workflows の workflow の名前に無い（await は gh の workflowName〔`name:` の値〕で照らす）。ファイル apply.yaml の workflow の名前は `apply`」の ERROR になる

## 文言のずれ

次の文は、await がファイル名を ID で照らすようになった後は事実でない。

- `scripts/deploy.py` の `deploy_check_lint` の docstring と誤りの文の「await は gh の workflowName で照らす」
- `tests/test_overnight.py` の lint のテストのコメント「ファイル名を書くと await が照合できず」
- `tests/test_deploy_equivalence.py` が誤りの文を逐語で固定している

## 直し方の案

- lint で、`.yml`/`.yaml` の名前が `.github/workflows` のファイル名か `.github/workflows/<file>` と一致すれば受け入れ、案内もファイル名を勧める形にする
- 表示名が 2 つ以上のファイルで重なるときは ERROR にする（#373 と合わせて閉じられる）

lint の判定を変えるので、CLAUDE.md の 3 段目（`/autopilot`）で回す。
