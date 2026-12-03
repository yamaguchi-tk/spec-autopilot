# playbook: iac-import（既にある資源を Terraform に取り込む）

選ぶとき: 手で作った既存の資源を、import ブロックで Terraform の管理に取り込む spec。`iac` と並べて `- playbook: iac、iac-import` と書く（plan の書き方と認証は `iac` に従い、範囲・ロールバック・合格基準はこのファイルの形にする）。資源が多ければ、目的の spec にして子に分け、子は前の子に依る spec として順に積む。

## spec を書くとき（A・B）

- 範囲は「PR まで」にする。マージと apply は人が 1 つずつ確かめて打つ。lint は playbook に iac-import があれば、範囲とロールバックの形を見て止める（playbook に iac があって iac-import が無い spec は、lint が `- 取り込み: なし` の宣言を求め、評価役は差分に import ブロックがあれば plan の有無によらず high にして人に戻す。check も、変わった `.tf`・`.tofu`（`.json` を含む）の import ブロックと、シェル・Makefile・YAML の `terraform import` の行のうち、着手と統合先に無かったものがあれば止める。`$TF import` などは評価役だけが見る）
- ロールバックは「`- ロールバック: 手順: removed ブロックで state から外す PR をマージする`」と書く。removed ブロックは `lifecycle { destroy = false }` にする。丸ごと revert すると resource ブロックと `prevent_destroy` が消え、マージで destroy の plan が apply されて、取り込んだ本番の資源を消す。`手順:` の形は、範囲が「PR まで」のときだけ lint が受ける（agent はこの戻し方を打たない）
- 目的の spec の子は、`## 自走の範囲` のうち、この `手順:` のロールバックの行だけ親と違ってよい（ほかの行は親と同じでないと子の承認が通らない）
- 合格基準は「取り込む <自分の数>（まだ apply されていない前の子の数を足す）・作る 0・変える 0・消す 0」の形にする（取り込みで中身を変えない）。子は前の子の枝に積むので、前の子が未 apply なら前の子の import ブロックも plan に出る。夜の間は前の子の done で次の子に着手し、人の apply を待たないので、足す数は評価役が plan を回す時点の state で決める（spec に数を固定しない）
- 前提に、repo が固定する Terraform の版が 1.7 以上であること（removed ブロックと import ブロックの対応）を書く

## 自走のタスク（A の 0 で選んだらすぐ tasks.md の先頭に写す）

- 種類に固有のタスクは無い

## 評価役の観点

- **前の子の state の写しで plan**: 前の子に積む子では、plan を空の state ではなく、実の state の写しの上で、環境ごとに並べて回す（前の子が apply 済みならその分は取り込み済みになり、未 apply なら前の子の分も「取り込む」に出る。合格基準の「まだ apply されていない前の子の数を足す」は、この plan の時点の state で数える）。使えるのは workspace で環境を分けない repo だけで、workspace で分ける repo は `iac` の plan の手順で回す。手順は 1 回の Bash で通す（shell の変数は呼び出しをまたがない）
  1. `dir=$(mktemp -d "${TMPDIR:-/tmp}/autopilot-tfplan.XXXXXX") || exit 1; trap 'kill $(jobs -p) 2>/dev/null; rm -rf "$dir"' EXIT; trap 'exit 130' INT TERM HUP`（権限 700。repo の外。SIGKILL では trap が走らず写しが残る。ほかの回の写しは消さず、OS の一時ディレクトリの掃除に任せる）。相対パスの module と `-var-file` が解けるよう、環境ごとに repo の木ごと写す: `mkdir "$dir/<env>" && git -C <repo の root> archive HEAD | tar -x -C "$dir/<env>"`。`git archive` は submodule の中身と `export-ignore` のファイルを写さないので、それらに依る repo ではこの手順を使わず `iac` の plan の手順で回す
  2. 環境ごとに subshell で、写しの中の同じ相対パスの作業ディレクトリに入り、`export TF_DATA_DIR="$dir/<env>.pull"` の後に、実の backend のまま `terraform init -input=false -lockfile=readonly && terraform state pull > "$dir/<env>.tfstate"` を回す（環境ごとに `-backend-config` を分ける repo は、`iac` の plan の手順と同じ値を init に渡す）。読むだけで、`state push` はしない
  3. 同じ作業ディレクトリの backend を `backend "local" { path = "<$dir/<env>.tfstate>" }` に書き換え、subshell で `export TF_DATA_DIR="$dir/<env>.d"` の後に `terraform init -reconfigure -input=false -lockfile=readonly && terraform plan -lock=false -input=false` を回す（`-migrate-state` は使わない。lock ファイルが足りずに init が止まったら、評価役の plan の手順と同じく差分の中の fail にする）。git に載らない `-var-file`（秘密の tfvars など）は写しに無いので、元のパスを絶対パスで渡す。repo の作業ディレクトリと評価役の共有の data dir には触れない
  4. 環境ごとに `( cd …; export TF_DATA_DIR=…; terraform init … && terraform plan … ) > "$dir/<env>.out" 2>&1 & pid_<env>=$!` で並べ、`wait $pid_<env>; rc_<env>=$?` で終了コードを取る。証拠は環境ごとに `<env>: <Plan の行> rc=<n>` の形で残す（写しには秘密の値が入るので、plan の数の行と終了コードだけ）
  5. 写しを消すのは 1 の trap に任せる
