# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [ ] T1: R1〜R4 の再現を落ちるテストにして先に commit する（一時の設定の置き場に origin つきの transcript を置き、CLAUDE_CONFIG_DIR で指す） [R1, R2, R3, R4]
  - メモ: base で落ちることを確かめてから commit する
- [ ] T2: heard.py に、原文が人の発言にあるか（このセッションの transcript と、行の `（session: <id>）` が名指しした transcript の origin が human の行）を確かめ、見つかった transcript のファイル名を返す関数を足す [R1, R2]
  - メモ: 相談役の指摘。origin が human の行の本文には host が差し込む system-reminder の塊が入るので、塊を外してから照合する。T1 に「原文が system-reminder の中にだけある transcript は ERROR」のテストを足す
- [ ] T5: heard.py に CLI（`heard.py <dir>`）を足し、`## 依頼の許可` の名指しした親の transcript の人の発言を said.collect で集め、said.py と同じ置き場のファイルに書いてパスを出す。b-agree.md の B の 3 に、said.py の次にこれを回し、出力を照合役と相談役 2 段に渡すと書く [R4]
- [ ] T3: light_rules.first_errors に照合の関数を引数で渡し、`## 依頼の許可` の行のうち照合が通った種類の ERROR を外す。通らない行は ERROR の文に書く。autopilot.advisor_gate_errors から渡し、行を増やさない。approve の出力に外した種類と transcript のファイル名の NOTE を出す [R1, R2, R3]
- [ ] T4: templates/spec.md に `## 依頼の許可` の書き方をコメントで足し、references/stages/b-agree.md の B の 4 に、依頼文の許可を原文で引けば最初の承認で人の返事が要らないことを書く。同じ項に、親セッションから受けた依頼の原文を引くときは行の末尾に親の session id（親の CLAUDE_CODE_SESSION_ID）を足し、依頼文に無ければ親セッションに 1 回聞くことを書く [R1, R2]
