# 軽量フローの spec の承認し直しでも、入口と同じ形の判定を当てる

- ADR: docs/adr/2026-11-30-light-reapprove-shape.md

## 目的
Issue #181 を直す。軽量フローで承認した spec が block した後に、spec を軽量フローの入口で断られる形（大きさ L、M に未確認の前提や QA の書き込み先）へ変えても、相談役 2 本の記録だけで `light` の印を付けたまま自走に戻る。利用者の規則では light の run は 1 操作ごとの確認なしにマージできる側なので、人が一度も見ていない大きな spec がマージまで進みうる。直すと、入口で断られる形の spec は、承認し直しでも人の返事を待つ。一方で、文言を直しただけの block は、今までどおり相談役 2 本で承認し直せることも目的に入れる（Issue #181 の期待は、承認し直しで入口と同じ判定を当てることで、承認し直しを無くすことではない）。

## 要件
- R1: block した軽量フローの spec の `- 大きさ:` を S・M 以外に書き換えて `approve --by-advisor` を打ったとき、autopilot.py は人の返事が要ると ERROR を出して rc=1 で終わり、spec を blocked のまま残す。
- R2: block した軽量フローの M の spec の「## 前提」に `  - 未確認:` の前提を足すか `- QA の書き込み先:` を埋めて `approve --by-advisor` を打ったとき（`--queue` を付けたときも）、autopilot.py は人の返事が要ると ERROR を出して rc=1 で終わり、spec を blocked のまま残す。
- R3: 軽量フローの入口（light.py approve）に S・M・L の spec と、M に QA の書き込み先か未確認の前提を持つ spec を渡したとき、light.py は今と同じ ERROR の文と、同じ通す・断るの結果を返す。

## 非目標
- 人の発言での承認し直し（`--by-advisor` を付けない approve）の扱いは変えない（`light` の印は今までどおり残る）
- 合意ありの spec の承認し直しと、目的の spec の子の承認（`--queue --by-advisor` で phase が discovery）は変えない
- 承認の後の check で形を当て直すことはしない（承認の後の spec.md の変更は、今も check が止める）
- 入口が断るほかの形（依る spec のある spec）は、承認し直しで当て直さない（Issue #181 が挙げたのは大きさと M の 2 行で、依る spec は着手の順を決める行で、light の run の大きさや人が確かめる点を変えない）

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/light_rules.py（全体）
  - メモ: 入口の形の判定（大きさ S・M、M の QA の書き込み先と未確認の前提）を出す関数を足す
- 変える: plugins/spec-autopilot/scripts/light.py:1-97（m_errors、cmd_approve）
  - メモ: 形の判定を light_rules.py の関数に任せ、相談役の記録の判定（reply_errors）は残す。docstring の承認し直しの説明も直す
- 変える: plugins/spec-autopilot/commands/autopilot.md（全体）
  - メモ: L の 2（M の断る条件）と 4（block・done の後の approve）に、相談役の承認し直しでも入口と同じ形を当てることを書く
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1053-1084（cmd_approve）
  - メモ: `--by-advisor` の承認し直しで light_rules.py の関数を呼ぶ。light の印を読むのは light_rules.py の側にする（autopilot.py は文字列 "light" を持てない）
- 呼び出し元: plugins/spec-autopilot/scripts/light.py:38
  - メモ: light_rules から import する
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:56
  - メモ: light_rules から import する
- 別の実装: plugins/spec-autopilot/scripts/premises.py:23
  - メモ: lint が前提の確かめ方の書式を読む同じ正規表現。目的が別（書式の検査）で、light_rules.py は stages・deploy だけを import する層なので共有しない（tests/test_import_layers.py:264）
- 手本: plugins/spec-autopilot/scripts/light_rules.py:118（errors。state を受けて light の印を見て、autopilot.py の check が呼ぶ形）
- 手本: plugins/spec-autopilot/scripts/autopilot.py:1042（human_errors。承認し直しで人の返事を求める ERROR の文の手本）
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_advisor_approval.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_autopilot_r3_equivalence.py -q -n auto
  - メモ: 変えるモジュールを読むテスト。全量は PR の CI が回す（CLAUDE.md:5）

## 変えない挙動
- 軽量フローの spec の、文言だけを直した承認し直し: plugins/spec-autopilot/tests/test_light.py::test_light_block_reapproved_by_advisor_keeps_the_light_mark
- 自走の範囲を変えた承認し直しは人の返事を求める: plugins/spec-autopilot/tests/test_light.py::test_light_block_with_a_changed_scope_section_asks_the_human
- 人の発言での承認し直しは light の印を残す: plugins/spec-autopilot/tests/test_light.py::test_human_approval_after_a_light_block_keeps_the_light_mark
- 入口は S・M 以外を断る: plugins/spec-autopilot/tests/test_light.py::test_light_approve_refuses_a_size_other_than_s_or_m
- 入口は M の QA の書き込み先を断る: plugins/spec-autopilot/tests/test_light.py::test_m_approve_refuses_a_qa_write_target_and_shows_the_row
- 入口は M の未確認の前提を断る: plugins/spec-autopilot/tests/test_light.py::test_m_approve_refuses_an_unconfirmed_premise_and_shows_the_row
- human_errors の値: plugins/spec-autopilot/tests/test_autopilot_r3_equivalence.py::test_human_errors_matches_the_one_in_advisor_approval_before

## 前提
- 目的に届く: 入口で断られる形への変更は、承認し直しでも人に戻る。人の発言で承認し直したときの light の印は残るので、人が L の spec を見て承認したときは light の run のまま進む（非目標）
- 運用: なし（判定の直しで、新しく使う手順は無い）
- 普通のやり方: 入口と同じ条件を、状態を戻す別の入口でも同じ関数で当てる（同じ判定を 2 か所に書かない。利用者の CLAUDE.md の DRY）
- 過去: 前の文書の直し（#184）の独立レビューで見つかり、Issue #181 にした。承認し直しの門は phase と自走の範囲だけを見る
  - メモ: Issue #181
- 前提: block の後の承認し直しで大きさを L にしても、approve --by-advisor は rc=0 で通り、phase=building・light=True になる
  - コマンド: `python3 -m pytest <Issue の手順を写した一時テスト> -q -s` → `RC 0 building True`
- 前提: 入口は大きさが S・M 以外なら断り、M なら QA の書き込み先と未確認の前提を断る
  - path: plugins/spec-autopilot/scripts/light.py:44-56（m_errors）、plugins/spec-autopilot/scripts/light.py:74-78（大きさ）
- 前提: 承認し直しの門は phase と自走の範囲の節だけを見て、形を見ない
  - path: plugins/spec-autopilot/scripts/autopilot.py:1042-1050（human_errors）、plugins/spec-autopilot/scripts/autopilot.py:1064-1065（cmd_approve）
- 前提: light の印は、承認し直しでは外れない
  - path: plugins/spec-autopilot/scripts/building.py:46（prev が discovery のときだけ light を外す）
- 前提: light_rules.py は stages と deploy だけを import する下の層で、大きさを読む stated_size は stages にある
  - path: plugins/spec-autopilot/scripts/light_rules.py:8-9、plugins/spec-autopilot/scripts/stages.py:129
- 前提: autopilot.py は light を import できず、文字列 "light" も持てない。light の印を見る判定は light_rules.py に置き、autopilot.py はその関数を呼ぶ
  - path: plugins/spec-autopilot/tests/test_import_layers.py:253-261、plugins/spec-autopilot/scripts/light_rules.py:118-130

## 作り方
この spec の ADR のとおり、入口の形の判定（大きさ S・M、M の QA の書き込み先と未確認の前提）を light_rules.py の 1 つの関数に出す。light.py approve はその関数と相談役の記録の判定（M だけ）を呼び、ERROR の文と結果は今のままにする。light_rules.py には、state と spec の文を受け、light の印が無ければ空を返し、あれば形の判定を当てる関数も置く（autopilot.py は文字列 "light" を持てないので、印を読むのはこちら）。autopilot.py の cmd_approve は、`--by-advisor` のときにこの関数を呼び、ERROR があれば「人の返事が要る」を添えて rc=1 で返す（spec は blocked のまま）。human_errors は変えない（block の出力の案内にも使われ、同じ値を返すテストがある）。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | cmd_approve の `--by-advisor` で、light の spec に形の判定を当て、大きさが S・M 以外なら人の返事を求めて rc=1 で返す | 全部 |
| R2 | 同じ判定が、M の QA の書き込み先と未確認の前提を断る。`--queue --by-advisor` も blocked の spec は同じ道を通る | 全部 |
| R3 | 形の判定を light_rules.py の 1 つの関数にし、light.py approve と cmd_approve の両方がそれを呼ぶ。入口の文は関数に移して変えない | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | test_light.py の fixture で、S の軽量フローを承認し、block し、大きさを L にして相談役 2 本の記録を作り、`approve --by-advisor` を打つテストを足して回す | base で落ち、tip で通る（rc=1、出力に「人の返事」、phase=blocked） |
| R2 | 手元で実物 | 相談役 2 本で通した M の軽量フローを block し、未確認の前提を足すもの・QA の書き込み先を埋めるもの・`--queue` を付けるものの 3 本のテストを足して回す | base で落ち、tip で通る |
| R3 | 手元で実物 | 回帰テストを回し、入口の既存のテストが変わらず通ることと、light.py と autopilot.py が light_rules.py の同じ関数を呼ぶことをコードで読む | 回帰テストが通り、形の判定を書いた所が light_rules.py の 1 か所だけで、マージの前に CI の全量が通る |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: bug-fix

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
- 合意した要件を満たす方法が無いと分かったとき（park に積む。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
