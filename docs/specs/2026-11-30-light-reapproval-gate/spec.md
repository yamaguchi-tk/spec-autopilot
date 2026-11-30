# block した軽量フローの spec の承認し直しにも、軽量フローの入口と同じ大きさの判定を当て、承認し直しの対象の文言を直す

- ADR: docs/adr/2026-11-30-light-reapproval-gate.md

## 目的
人の発言:「まとめて対応できるものはまとめて対応して」「優先度が高いものを先に」。Issue 181 と 180 を直す。

観測: 軽量フローで承認した spec が block した後、spec.md の大きさを L に書き換えても、`autopilot.py approve --by-advisor` は相談役 2 本の記録だけで rc=0 になり、`light=True` のまま building に戻る（下の前提で再現した）。軽量フローの入口（light.py approve）は S か M だけを受け、M なら未確認の前提と QA の書き込み先を人に戻すが、承認し直しの門はこれを当て直さない。利用者の規則では、軽量フローの run は 1 操作ごとの確認なしにマージできる側なので、人が一度も見ていない L の spec が自走でマージまで進みうる。

あわせて、相談役の承認し直しの対象を「人が（一度）承認した spec の block の後」と書く文が残っている。判定が見るのは phase と自走の範囲のハッシュだけで、人の承認を一度も通っていない軽量フローの S の spec も対象になる（意図した動き。docs/adr/2026-11-29-light-advisor-m.md）ので、文と動きが食い違う（Issue 180）。

できあがったら、相談役だけで承認し直せる軽量フローの spec は、大きさと M の 2 行について、入口で受けたのと同じ形（S か、人に戻す 2 行の無い M）に限られる。外れたら人の返事を求める。

## 要件
- R1: 軽量フローで承認した spec が block し、spec.md の大きさを L に直して、相談役 2 本の記録をそろえて `approve --by-advisor` を打ったとき、approve は大きさの ERROR を出して rc=1 で終わり、state.json の phase は blocked のまま残る。
- R2: 軽量フローで承認した spec が block し、大きさを M にして「## 前提」に `  - 未確認:` の行を足すか `- QA の書き込み先:` を埋めて `approve --by-advisor` を打ったとき、approve はその行を挙げた ERROR を出して rc=1 で終わり、phase は blocked のまま残る。
- R3: 軽量フローの印の無い spec（人と合意した spec）が block し、大きさを L に直して `approve --by-advisor` を打ったとき、approve の判定は今と同じになる。
- R5: scripts と commands/autopilot.md を読むとき、相談役の承認し直しの対象は「承認を記録した spec（人の承認の無い軽量フローの spec を含む）の block の後」と書かれ、「人が（一度）承認した spec」の書き方は残らない。
- R4: light.py approve の入口に S・M 以外の大きさか、M の 2 行（未確認の前提・QA の書き込み先）のある spec を渡すとき、入口の ERROR の文と判定は今と同じになる。

## 非目標
- 人の返事で承認し直す（`--by` だけの）approve に、この判定を当てること（人が spec を見て返事をしている。軽量フローの印が外れないことは commands/autopilot.md の L の 4 のまま）
- 承認し直しで軽量フローの印を外すこと
- 段の上げ（raises）を承認し直しで空にすること（Issue 180 の問い。references/dead-end.md:5 がすでに「空にならず持ち越す」と決めているので変えない）
- agents の相談役の定義（fable-advisor・fable-advisor-high・fable-advisor-opus）の「人が一度承認した spec」の文を直すこと（相談役が `承認:` を書く場面の名指しで、変えるファイルが 6 つを超えて大きさが L になる。別の直しにする）
- 承認し直しで、依る spec の行と、デプロイ・ロールバックのコマンドと、保護 path を当て直すこと（コマンドと保護 path は承認の後の check が止める〔plugins/spec-autopilot/scripts/light_rules.py:118-130〕。依る spec のある spec は lineup が着手するもので、軽量フローの run の承認し直しの対象にならない）
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/light_rules.py（全体）
  - メモ: 大きさと M の 2 行を判定する関数を足す（light.py と autopilot.py の両方が import できる下の層）
- 変える: plugins/spec-autopilot/scripts/light.py:44-81（m_errors、cmd_approve）
  - メモ: 大きさと M の 2 行の判定を、light_rules の関数に向ける。相談役の記録の判定（reply_errors）は m_errors に残す
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1053-1069（cmd_approve）
  - メモ: `--by-advisor` で、state.json の light が真の spec に、light_rules の関数を当てる
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1042-1050（human_errors）
  - メモ: ERROR の文の対象を直す。tests/autopilot_r3_before.py の写しも同じ文に直す（tests/test_autopilot_r3_equivalence.py が突き合わせる）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:56（全体）
  - メモ: light_rules から足した関数を import する
- 変える: plugins/spec-autopilot/scripts/light.py:1-38（全体）
  - メモ: docstring の「block の後に approve --by-advisor で承認し直せる」に、大きさと M の 2 行の条件を足し、import の行に関数を足す
- 変える: plugins/spec-autopilot/commands/autopilot.md:154-168（全体）
  - メモ: 承認し直しが通らない形に、軽量フローの spec の大きさと M の 2 行を足し、162 の対象の文を直す
- 変える: plugins/spec-autopilot/scripts/advisor_approval.py:1-12（全体）
  - メモ: docstring の対象の文を直す
- 呼び出し元: なし
- 手本: plugins/spec-autopilot/tests/test_light.py:113（test_light_block_reapproved_by_advisor_keeps_the_light_mark）
- 手本: plugins/spec-autopilot/tests/test_light.py:259（test_light_approve_refuses_a_size_other_than_s_or_m）
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_autopilot_r3_equivalence.py -q -n auto
  - メモ: 全量は PR の CI が回す（CLAUDE.md:5）

## 変えない挙動
- 軽量フローの入口の判定: plugins/spec-autopilot/tests/test_light.py::test_light_approve_refuses_a_size_other_than_s_or_m
- 軽量フローの入口の M の 2 行の文: plugins/spec-autopilot/tests/test_light.py::test_m_approve_refuses_a_qa_write_target_and_shows_the_row
- 軽量フローの入口の未確認の前提の文: plugins/spec-autopilot/tests/test_light.py::test_m_approve_refuses_an_unconfirmed_premise_and_shows_the_row
- 軽量フローの spec の S のままの承認し直し: plugins/spec-autopilot/tests/test_light.py::test_light_block_reapproved_by_advisor_keeps_the_light_mark
- 範囲を変える承認し直しは人に戻す: plugins/spec-autopilot/tests/test_light.py::test_light_block_with_a_changed_scope_section_asks_the_human
- 人の返事での承認し直しは印を残す: plugins/spec-autopilot/tests/test_light.py::test_human_approval_after_a_light_block_keeps_the_light_mark
- import の層に輪が無い: plugins/spec-autopilot/tests/test_import_layers.py

## 前提
- 目的に届く: 相談役だけの承認し直しは、入口と同じ形に限られる。人の返事で承認し直した L の軽量フローの spec は、印を残したまま自走する（人が見ているので非目標）
- 運用: main が commands/autopilot.md の「人に戻るとき」の承認し直しの手順で `approve --by-advisor` を打ち、通らなければ人に 1 通で示す
  - path: plugins/spec-autopilot/commands/autopilot.md:162（block の後の承認し直しの手順）
- 普通のやり方: 入口と再入口で同じ条件を 1 つの関数で判定する（判定を 2 か所に書くと片方だけが古くなる。この Issue がその形）。この repo でも、デプロイ・ロールバックのコマンドの判定は、入口と check が light_rules の 1 つの関数を共用している
- 前提: デプロイ・ロールバックのコマンドの判定は、入口と check が light_rules.command_errors を共用する
  - path: plugins/spec-autopilot/scripts/light_rules.py:91
  - path: plugins/spec-autopilot/scripts/light.py:79
- 過去: 軽量フローの M を相談役 2 段で受ける変更（7eb4148）で m_errors を足し、LCOM4 を下げる変更（708c931）で human_errors を autopilot.py に移した。承認し直しの門は、どちらでも大きさを見ていない（`git log --oneline -5 -- plugins/spec-autopilot/scripts/light.py` で確かめた）
- 前提: 軽量フローの入口は、大きさが S か M でなければ止め、M なら m_errors を当てる
  - path: plugins/spec-autopilot/scripts/light.py:74-78
- 前提: 軽量フローの S の spec を block し、大きさを L に書き換え、相談役 2 本の記録をそろえて `approve --by-advisor` を打つと、rc=0 で通る
  - コマンド: `python3 -m pytest <test_light.py の補助関数で上の手順を書いた一時のテスト> -q -s` → `RC 0`（main の origin/main で回した）
- 前提: 承認し直しの門（human_errors）は phase と自走の範囲のハッシュだけを見て、大きさを見ない
  - path: plugins/spec-autopilot/scripts/autopilot.py:1042-1050（human_errors）
- 前提: lint は、phase が discovery か queued のときだけ L で止める
  - path: plugins/spec-autopilot/scripts/autopilot.py:601（first_agreement）
- 前提: 承認し直しの begin は、prev が discovery でないので light の印を残す
  - path: plugins/spec-autopilot/scripts/building.py:46（light・light_base を外すのは prev が discovery のときだけ）
- 前提: 「人が（一度）承認した spec」と書くのは、scripts・commands・tests の 4 か所と、テストの写しの 1 か所
  - コマンド: `grep -rn "人が一度承認した\|人が承認した spec" plugins/spec-autopilot/scripts plugins/spec-autopilot/commands plugins/spec-autopilot/tests` → advisor_approval.py:4・autopilot.py:1045・commands/autopilot.md:162・tests/autopilot_r3_before.py:38・tests/test_advisor_approval.py:2,50 ほか（test_consent.py:288 は「lint を回さずに人が承認した spec」の別の意味）
- 前提: 段の上げは承認し直しで空にせず持ち越すと決めてある
  - path: plugins/spec-autopilot/references/dead-end.md:5
- 前提: light_rules.py は stages・deploy のほかに scripts を import しない下の層で、autopilot.py はもう light_rules から import している
  - path: plugins/spec-autopilot/scripts/light_rules.py:1-9
  - path: plugins/spec-autopilot/scripts/autopilot.py:56

## 作り方
この spec の ADR のとおり、light_rules.py に、spec.md の本文から大きさ（S か M でなければ ERROR）と、M のときの 2 行（QA の書き込み先・未確認の前提）の ERROR を返す関数を足す。light.py の cmd_approve と m_errors はこの関数を呼び、相談役の記録の判定は m_errors に残す。autopilot.py の cmd_approve は、`--by-advisor` で state.json の light が真の spec に同じ関数を当て、ERROR があれば人の返事を求める文を添えて rc=1 で返す（phase は変えない）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | cmd_approve の `--by-advisor` で、light の spec に大きさの判定を当てて止める | 全部 |
| R2 | 同じ関数が M の 2 行を挙げて止める | 全部 |
| R3 | 判定を当てるのは light の印のある spec だけにする | 全部 |
| R5 | 4 か所の文（advisor_approval.py の docstring・human_errors の文と写し・commands/autopilot.md:162・tests の docstring）を直す | 全部 |
| R4 | light_rules に関数を 1 つ置き、入口と承認し直しが呼ぶ。入口の文はそのまま移し、L の ERROR の文を確かめるテストを移す前に足す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | test_light.py の補助関数で、S の軽量フローの spec を block し、L に直して相談役の記録をそろえ、`approve --by-advisor` を打つ | base で rc=0、tip で rc=1 と大きさの ERROR、phase が blocked |
| R2 | 手元で実物 | 同じ手順で M にし、未確認の前提か QA の書き込み先を足して打つ | tip で rc=1、ERROR にその行が出て、phase が blocked |
| R3 | 手元で実物 | 合意ありで承認した spec を block し、L に直して `approve --by-advisor` を打つ | base と tip で rc と出力が同じ |
| R5 | 手元で実物 | `grep -rn "人が一度承認した\|人が承認した spec" plugins/spec-autopilot/scripts plugins/spec-autopilot/commands plugins/spec-autopilot/tests` を回し、r3 の突き合わせのテストを回す | tip で 0 件、テストが通る |
| R4 | 手元で実物 | 回帰テストと、light.py approve に L・M の 2 行を渡して ERROR の文を確かめるテスト（L の文は直す前に足す）を回す | base と tip で入口のテストが期待を変えずに通り、import の層のテストが通る |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: bug-fix
- 想定する脅威: 事故（main が相談役 2 本の記録だけで、人の見ていない大きい spec を軽量フローのまま自走に戻すこと）。state.json や相談役の記録の偽造は守らない

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境:
- QA の書き込み先:
- デプロイの起動:
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: デスクトップ
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
