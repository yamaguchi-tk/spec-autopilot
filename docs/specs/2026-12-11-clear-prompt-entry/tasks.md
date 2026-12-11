# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: R1〜R4 の再現を落ちるテストにして先に commit する（一時の設定の置き場に origin つきの transcript を置き、CLAUDE_CONFIG_DIR で指す） [R1, R2, R3, R4]
  - メモ: base で落ちることを確かめてから commit する
- [x] T2: heard.py に、原文が人の発言にあるか（このセッションの transcript と、行の `（session: <id>）` が名指しした transcript の origin が human の行）を確かめ、見つかった transcript のファイル名を返す関数を足す [R1, R2]
  - メモ: 相談役の指摘。origin が human の行の本文には host が差し込む system-reminder の塊が入るので、塊を外してから照合する。T1 に「原文が system-reminder の中にだけある transcript は ERROR」のテストを足す
- [x] T5: heard.py に CLI（`heard.py <dir>`）を足し、`## 依頼の許可` の名指しした親の transcript の人の発言を said.collect で集め、said.py と同じ置き場のファイルに書いてパスを出す。b-agree.md の B の 3 に、said.py の次にこれを回し、出力を照合役と相談役 2 段に渡すと書く [R4]
- [x] T3: light_rules.first_errors に照合の関数を引数で渡し、`## 依頼の許可` の行のうち照合が通った種類の ERROR を外す。通らない行は ERROR の文に書く。autopilot.advisor_gate_errors から渡し、行を増やさない。approve の出力に外した種類と transcript のファイル名の NOTE を出す [R1, R2, R3]
- [x] T4: templates/spec.md に `## 依頼の許可` の書き方をコメントで足し、references/stages/b-agree.md の B の 4 に、依頼文の許可を原文で引けば最初の承認で人の返事が要らないことを書く。同じ項に、親セッションから受けた依頼の原文を引くときは行の末尾に親の session id（親の CLAUDE_CODE_SESSION_ID）を足し、依頼文に無ければ親セッションに 1 回聞くことを書く [R1, R2]
- [x] T6: 評価役の high を直す。(1) 人の発言の行の本文から、system-reminder に加えて bash-stdout・bash-stderr・local-command-stdout の塊も外してから照合する（bash-stdout にだけある原文は ERROR。inputs/R2.md）。(2) heard.py の CLI が said.py と同じく、壊れた行の数と読めない理由を出力の行に出す（inputs/R4.md）。low も直す: 外す ERROR が無い種類では照合も NOTE もしない。matcher で読めなかった・壊れた行の数を notes に足す [R2, R3, R4]
- [x] T7: 評価役 2 巡目の high（R2）を、形を 1 つずつ塞がずに直す。外す塊を列挙する（否定のリスト）のをやめ、人の発言として読む部分を許可リストにする: (1) bash-input・bash-stdout・bash-stderr・local-command-stdout・local-command-stderr のどれかを含む行は、行ごと人の発言に数えない（bash モードの行は許可の文ではない）。(2) 本文が list なら、system-reminder で始まる text の塊を除いた text の塊だけを読む。文字列なら、最初の system-reminder の開きタグより前だけを読む。閉じタグの文字列が本文に入っていても後ろを読まない。inputs/R2.md の閉じタグの行をテストに足す [R2]
  - メモ: 前の巡で bash-stdout を足し、この巡で閉じタグの形が出た。同じ部品に 2 巡続けて high なので、否定のリストを許可リストに作り直す
- [x] T8: 評価役 3 巡目の low を直す。(1) transcript._spoken で、本文が list のときも各 text の塊に文字列と同じく最初の system-reminder の開きタグより前だけを読む。(2) heard.py <dir> は spec.md を読めないとき、said.py と同じ形で理由を出して rc=0 で終わる [R2, R4]
  - メモ: 原文の短さ（「よい」でも通る）は、意味の照合を相談役 2 段に任せる非目標のとおり直さず、PR 本文の限界に書く
- [x] T9: 評価役 4 巡目の high（R2）を直す。原文は、人の発言の断片ではなく、文か行のまとまりで引かせる: 原文（前後の空白を除く）が人の発言の中で、始まりと終わりがどちらも文の切れ目（本文の頭と終わり、改行、。・！・？・!・? の直後）に当たるときだけ通す。空白・句読点だけの原文は通さない。字数の下限は置かない（「マージしてよい」のような短い許可を落とさないため）。あわせて low: `## 依頼の許可` の節の `- ` の行のうち形に当たらない行を、ERROR に名指しする [R2]
  - メモ: 3 巡目では短い原文を非目標（意味は相談役 2 段）として low にしたが、断片（「て」）は人の許可の文ではないので、R2 の「人の発言に見つからない」に当たる。spec の要件の文は変えない
