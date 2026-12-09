# deploy の確かめを表示名で書くと、表示名の同じ別の workflow の run でも await が通る

## 何が起きるか

\`- デプロイの確かめ:\` に workflow の表示名（\`name:\` の値）を書いた spec で、同じ表示名を持つ workflow ファイルが 2 つ以上あると、\`overnight.py await --kind deploy\` はどちらのファイルの run でも成功として数える。

## 再現手順

1. \`.github/workflows/apply-stg.yaml\` と \`.github/workflows/apply-prd.yaml\` の両方に \`name: apply\` を書く
2. spec の \`- デプロイの確かめ: apply\` で承認する（lint の \`workflow_names\` は名前を set に入れるので通る）
3. マージの commit で apply-stg.yaml だけが走って成功する（apply-prd.yaml は paths で走らない）
4. \`await --kind deploy\` が success を記録する

## 期待

表示名が 1 つの workflow に決まらないときは、承認の lint で止めるか、await で待たずに止める。

## 関連

- ファイル名（\`apply.yaml\`）で書いた spec は、await の始めに workflow の ID に決めて照らすようにした PR で閉じた。表示名で書いた spec のこの形は、その PR の前からある。
- lint（\`deploy.py\` の \`deploy_check_lint\`）は、ファイル名を拒み「await は gh の workflowName で照らす」と書くが、その PR の後の await はファイル名も受ける。lint の文と受ける名前の集合も合わせて見直す。
