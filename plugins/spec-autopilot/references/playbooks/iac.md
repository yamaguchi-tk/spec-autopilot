# playbook: iac（Terraform などで環境を作る・変える）

選ぶとき: Terraform などで AWS・GCP の資源を作る・変える・消す spec。権限を絞る変更もここ。

## spec を書くとき（A・B）

- QA の方向性に、対象のアカウントでの plan（`terraform plan -lock=false`。state を書かない）を確かめ方に書く。作業ディレクトリ・backend の設定・`-var-file` か workspace・認証の profile か role と、対象のアカウント ID を書く
- 合格基準は「エラーが無く、作る <n>・変える <n>・消す <n>（消す・置き換えは 0 か、列挙したものだけ）」の形で数を書く。`terraform validate`・`fmt` だけを証拠にしない（plan も apply も回さずに done にした spec が、新しいアカウントの初回の apply で落ちる指摘を 10 件受けた）
- plan を回す認証が手元に無いなら、合意の前に人に聞く。人が、plan を CI で回す・対象のアカウントがまだ無いなどと答えたときだけ、合格基準に `unverified（<人の答えの要約。CI の workflow のパスか、対象のアカウントが無い理由>）` と書き、QA の方向性に `- unverified の承認: R<n>（同じ理由）` を書く（人に聞かずに書かない。承認のときは先頭に示す）
- マージで CI が apply する repo（tfaction など）では、`- デプロイの起動: マージで自動`、`- デプロイの確かめ:` にその apply の workflow を書く。agent は apply を打たない（`references/stages/c-build.md` の C の頭の安全規則）
- 権限の案は、最小の権限だけでなく運用の手間（人が毎回付け外しするか、ロールの切り替えで済むか）で比べ、推奨を選ぶ（運用の手間から権限の案を出し直させた事例が 3 件ある）
- 使う資源・引数が入った provider の版を、provider の CHANGELOG で調べ、repo が固定する版（`.terraform.lock.hcl` など）と比べる。結果は「## 前提」に確認日と出典の URL の行つきで残す（URL の行には URL だけを書き、後ろに文字を書かない）。固定の版が古ければ、版を上げることも要件に含めるかを書く。利用者の手元に最新を調べる skill があれば、それに従ってよい

  ```
  - 前提: <資源>の <引数>は provider <版> で入り、repo の固定は <版>（確認日 2026-11-26）
    - URL: https://github.com/hashicorp/terraform-provider-aws/blob/main/CHANGELOG.md
  ```

- 道具の版は repo の aqua などで固定したものを前提にする（手元に入っている版を前提にしない）
- `- AWS の profile:` と plan の認証を、対象のアカウントのものにする。前提に `aws sts get-caller-identity` の結果を書く
- 既存の資源を取り込む spec（import ブロック）は、範囲を「PR まで」にし、ロールバックを「`- ロールバック: 手順: removed ブロックで state から外す PR をマージする`」と書く（removed ブロックは `lifecycle { destroy = false }` にする）。丸ごと revert すると resource ブロックと `prevent_destroy` が消え、マージで destroy の plan が apply される。範囲がマージ以上では agent が夜の間に revert をマージしうるので使わない（目的の spec の子は、この `手順:` の行だけ親と違ってよい）

## 自走のタスク（A の 0 で選んだらすぐ tasks.md の先頭に写す）

- 種類に固有のタスクは無い。plan は評価役が QA の方向性のとおりに回す

## 評価役の観点

- 前の子（依る spec）が apply 済みの state に積む spec では、plan を空の state ではなく前の子の apply 後の state の写しの上で回し、prd と stg を並べる（空の state で順に回すより数倍速かった）。手順は 1 回の Bash で通す（shell の変数は呼び出しをまたがない）
  1. `dir=$(mktemp -d); trap 'kill $(jobs -p) 2>/dev/null; rm -rf "$dir"' EXIT; trap 'exit 130' INT TERM HUP`（権限 700。repo の外。SIGKILL では trap が走らず写しが残りうるので、次に始めるときに前の写しが残っていないか見る）。相対パスの module と `-var-file` が解けるよう、環境ごとに repo の木ごと写す: `mkdir "$dir/<env>" && git -C <repo の root> archive HEAD | tar -x -C "$dir/<env>"`
  2. 環境ごとに subshell で、写しの中の同じ相対パスの作業ディレクトリに入り、`export TF_DATA_DIR="$dir/<env>.pull"` の後に、実の backend のまま `terraform init -input=false && terraform state pull > "$dir/<env>.tfstate"` を回す（workspace で分ける repo は `TF_WORKSPACE` も export する）。読むだけで、`state push` はしない
  3. 同じ作業ディレクトリの backend を `backend "local" { path = "<$dir/<env>.tfstate>" }` に書き換え、subshell で `export TF_DATA_DIR="$dir/<env>.d"` の後に `terraform init -reconfigure -input=false && terraform plan -lock=false -input=false` を回す（`-migrate-state` は使わない）。git に載らない `-var-file`（秘密の tfvars など）は写しに無いので、元のパスを絶対パスで渡す。repo の作業ディレクトリと評価役の共有の data dir には触れない
  4. prd と stg は `( cd …; export TF_DATA_DIR=…; terraform init … && terraform plan … ) > "$dir/<env>.out" 2>&1 & pid_<env>=$!` で並べ、`wait $pid_<env>; rc_<env>=$?` で終了コードを取る。証拠は環境ごとに `<env>: <Plan の行> rc=<n>` の形で残す（写しには秘密の値が入るので、plan の数の行と終了コードだけ）
  5. 写しを消すのは 1 の trap に任せる。前提: removed ブロックは Terraform 1.7 以上（repo の固定の版を確かめる）
- 初回の apply と権限（plan が通っても初回の apply で落ちる型は、評価役の定義の 9 の表が、playbook の選びによらず差分の IaC に当てる）
