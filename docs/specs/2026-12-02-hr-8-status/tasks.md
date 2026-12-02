# タスク

<!-- `- [ ] T1: <やること> [R1, R2]` の形。終えたら [x]。すべての要件をどれかのタスクが受け持つ -->
- [x] T1: 着手の時点の autopilot.py の行数・status の範囲・残りの名指し・import の数を記録する [R1, R2, R4]
  - メモ: 測定（base bf85136、plugins/spec-autopilot/）: `wc -l scripts/autopilot.py` → 1500 行。status は scripts/autopilot.py:1234-1270（cmd_status が 1271）。tests/test_import_layers.py:169 は 21
  - メモ: `grep -rn 'commands/autopilot.md' agents scripts hooks references commands` → scripts/transcript.py:8・scripts/advisor_approval.py:37 と、段と原則のファイルの 1 行目（振り分け役そのものを指す）だけ。agents/autopilot-reviewer-xhigh.md:11 は hr-7-names（PR 274）が直し済みで、名指しは 0 件。影響範囲の xhigh:11 の行は直す中身が無い
- [x] T2: scripts/handbook.py に phase と段のファイルの対応を置き（TDD）、status の phase ごとの行の後に `次に読む: <絶対パス>` の 1 行を足し、status の続け方の行を handbook に寄せて autopilot.py を 1,496 行以下にする。CLI の使い方（autopilot.py:16）に「次に読む」を足す。test_handbook.py に、handbook の行き先が振り分け役の phase の表（commands/autopilot.md）の行と同じかを突き合わせるテストを足す。scripts/transcript.py:8・scripts/advisor_approval.py:37・tests/test_advisor_approval.py:28-30 の名指しを段のファイル（段をまたぐ手順全体は振り分け役）に直す。test_import_layers.py:169 の数を直す。親の対応表 map.md を旧版の項と突き合わせて欠けた行を足し、この子の行を書く [R1, R2, R4]
  - メモ: phase に当たらない値の枝は振り分け役 commands/autopilot.md を指す。`light` が真の wait・blocked は return.md、done は c-after-done.md。行数は行の連結で稼がず、phase ごとの続け方の行をまとまりで handbook.py に寄せる。map.md の節は hr-6 の節の前に置く（hr-6 の対応表のテストが hr-6 の見出しから末尾までを数えるため）
- [x] T3: マージの前に、新版の plugin だけで使い捨ての repo に小さい CLI を作る S の spec を、軽量フローを使わずに壁打ち・合意・自走で done まで回し、transcript の Read を数えて evidence に残す（spec の作り方の 5。main が回す） [R3]
  - メモ: 実走の結果（evidence/R3.txt）: 発言 3 通（壁打ちの依頼・「固めて」・「OK」）で、S の spec（word-count-cli、範囲は PR まで）が done まで届いた。入れ子の main の transcript に prepare-a.md・b-agree.md・c-build.md の Read がある。利用者の runs.jsonl に実走の行は 0 件、実走の SPEC_AUTOPILOT_HOME に 1 行
  - メモ: 先に 1 回、許した Bash（git・python3）が通るかを `claude -p` で確かめ、拒否 0 件だった。実走の間に、許していない sed などのコマンドが 6 件拒まれ、入れ子の main は Edit など許した道具で回り道をした
  - メモ: 利用者の手元の別の plugin（Snyk）の Stop hook が入れ子の claude にも読み込まれ、外部のスキャンの許可を求めて turn の終わりを止めた。試験用の repo なので許可せず、spec は done まで届いた。done の後も hook は止め続けるが、spec-autopilot の判定ではない
- [x] T4: 変えた後の autopilot.py の行数・名指しの数・対応表の行の数を測って記録する [R1, R2, R4]
  - メモ: 測定（base 06b828a、plugins/spec-autopilot/）: `wc -l scripts/autopilot.py` → 1487 行（前 1500 行。1,496 行以下）
  - メモ: `grep -rn 'commands/autopilot.md' agents scripts hooks commands references` から、段と原則のファイルの 1 行目（振り分け役そのものを指す行）を除くと 0 件
  - メモ: 実装役の報告: 旧版 771acd80 の commands/autopilot.md の項は 79 件（番号つき 32、`- ` 47）で、対応表の hr-2〜hr-5 の表の項の行は 79 行、行き先が空の行は 0 件。map.md は 254 行
