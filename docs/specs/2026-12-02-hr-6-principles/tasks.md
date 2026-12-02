# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 原則へ動かす文の場所と、変える前の 3 本の段のファイルの行数とバイト数を記録する [R1, R2, R3]
  - メモ: 場所（base 5934010、plugins/spec-autopilot/）: `grep -n -o` で、A の 2 の「人に問うのは、(a) …」は references/stages/prepare-a.md:30、人に戻るときの「この 1 通で人に問うのは、(a) …」は references/stages/return.md:24、C の頭の「ここからは人に確認しない。」は references/stages/c-build.md:5
  - メモ: `wc -l -c` → prepare-a.md 49 行・20157 バイト、c-build.md 24 行・23412 バイト、return.md 34 行・9366 バイト
  - メモ: 前提との差: 影響範囲の行（prepare-a.md:1-60・c-build.md:1-40・return.md:1-30）は前の子が作った後の行数と違うが、どれもファイル全体を指すので、見出しと上の grep の行で進める
- [x] T2: A の 2 の人に問う範囲の文を references/principles/asking.md へ中身を変えずに動かして、A の 2 と人に戻るときの 2 か所から asking.md を指し、C の頭の「ここからは人に確認しない。」を references/principles/no-waiting.md へ動かして c-build.md から指し、親の対応表に動かした文と消した文ごとの行を書く [R1, R2, R3]
  - メモ: 作り方の 2〜5 の文のとおりに置く。原則のファイルの頭には、原則のファイルで、どの段のファイルから指されるかの 1 行を書く。既存のテストを書き換えて通さない
- [ ] T3: 旧版の 3 本と新版を突き合わせ、段から消えた文がどれも原則のファイルにあることと、grep の件数を記録する [R1, R2, R3]
