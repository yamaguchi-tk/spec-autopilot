# 依る spec を block から戻したら、後の spec の古い待ちの記録を消す（autopilot.py を目安の行数に戻すリファクタを含む）

- ADR: docs/adr/2026-12-04-stale-waiting-on.md

## 目的
Issue #248。まとめて承認した後の spec B が、依る spec A の block を待っている（B の state.json の `waiting_on` に「依る spec A が block」）。A を承認し直して自走に戻しても、B の `waiting_on` は次の `lineup.py next` まで残り、`autopilot.py status` と朝の報告と通知が、B を「着手待ち: 依る spec A が block」と出し続ける。A はもう block ではないので、読んだ人は A がまだ止まっていると誤る。A を block から戻した時点で B の古い待ちの記録を消し、status と朝の報告が今の状態だけを出すようにする。

あわせて、直しで触る autopilot.py（1,511 行。利用者の規則の目安 1,500 行を超えている）を、挙動を変えずに目安の中に戻す。人の発言:「リファクタを入れて」。

## 要件
- R1: B が A の block を待っている（B の `waiting_on` がある）とき、A を `autopilot.py approve`（`--queue`・`--by-advisor` を含む）で承認し直すと、B の state.json から `waiting_on` が消え、B の `autopilot.py status` と `overnight.py report` に「着手待ち」・「今は待つ」の行が出ない。B を承認したセッションと A を承認し直すセッションが違っても同じ。
- R2: B が A の block を待っているとき、A を外の原因の block から `autopilot.py resume` で戻すと、B の state.json から `waiting_on` が消える。
- R3: A を承認し直す・戻すとき、依る spec が A でない queued の spec の `waiting_on` は、今のまま残る。
- R4: リファクタの後、autopilot.py の行数が 1,511 から 1,500 以下に届き、依る spec との対の記録（lineup-after.json）を読み書きする scripts のファイルが 2（autopilot.py・after.py）から 1（after.py）に減る。
- R5: リファクタの後、既存のテストが変わらず通る。テストを書き換えるのは、関数の置き場を名指しする tests/test_import_layers.py の `remember` の置き場の行だけにする。

## 非目標
- `waiting_on` を書く・消す・知らせる `lineup.py next` の判定を変えること（A がまた block になれば、次の next が書き直して知らせる今のままにする）
- 朝の報告（morning.py）・status（handbook.py）が `waiting_on` を読む側を変えること
- 承認のときに依る spec を 1 本に決められず、依る spec との対の記録（repo の外の lineup-after.json）を持たない後の spec の記録を消すこと（その spec の次の next が消す）
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:261-268（take_over）
  - メモ: take_over を新しい waits.py へ移し、autopilot.py は import で使う（挙動を変えない移動は別の commit にする）
- 変える: plugins/spec-autopilot/scripts/light.py:85（全体）
  - メモ: `ap.take_over` を `waits.take_over` にする（入口は autopilot.py が下の層から import しただけの名前を `ap.` で使わない。tests/test_import_layers.py の test_entries_use_only_names_defined_in_autopilot_and_none_re_exported_from_lower_modules）
- 新規: plugins/spec-autopilot/scripts/waits.py
  - メモ: take_over と、依る spec との対の記録で d を依る spec にする queued の spec の waiting_on を消す処理を置く。state・session・after だけを import する（session.py・after.py は stages だけを import する決まりがテストにあるので、そこには置かない）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:1028-1045（remember）
  - メモ: 対の記録を書く remember を、対の記録を読む pairs・pairs_file と同じ after.py へ移す（標準ライブラリだけを使うので、after.py の import の決まり〔stages だけ〕は崩れない）
- 変える: plugins/spec-autopilot/scripts/after.py（全体）
- 変える: plugins/spec-autopilot/tests/test_import_layers.py:329-340（test_after_and_building_define_the_moved_names_and_lineup_and_autopilot_import_them）
  - メモ: remember の置き場を autopilot から after に直す行だけを変える
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1052
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1054
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1131
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1231
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1240
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1252
- 別の実装: plugins/spec-autopilot/scripts/lineup.py:225-241
  - メモ: wait_for・clear_wait が waiting_on を書く・消す
- 別の実装: plugins/spec-autopilot/scripts/handbook.py:40-42
  - メモ: follow が waiting_on を読む（変えない）
- 別の実装: plugins/spec-autopilot/scripts/morning.py:43-44
  - メモ: _waiting が waiting_on を読む（変えない）
- 同じ入力: waiting_on、lineup-after.json
- 手本: plugins/spec-autopilot/scripts/lineup.py:124-139（released。対の記録から依る spec を引く）
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_outside_resume.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_handbook.py plugins/spec-autopilot/tests/test_import_layers.py -q -n auto && python3 -m pytest plugins/spec-autopilot/tests/test_autopilot.py -q -n auto -k "session or approve or resume or adopt"

## 変えない挙動
- 依る spec が block の間は、後の spec を queued のまま待たせて理由を書く: plugins/spec-autopilot/tests/test_lineup.py::test_next_does_not_rewrite_the_waiting_reason_nor_notify_again_while_the_reason_stays
- 理由が変わったら書き直して知らせる: plugins/spec-autopilot/tests/test_lineup.py::test_next_rewrites_the_waiting_reason_and_notifies_when_the_reason_changes
- 依る spec が done になれば、次の next が後の spec に着手して理由を消す: plugins/spec-autopilot/tests/test_lineup.py::test_next_starts_the_waiting_spec_once_its_dependency_is_done_and_clears_the_reason
- 待っている spec の status・朝の報告・通知に理由が出る: plugins/spec-autopilot/tests/test_lineup.py::test_status_and_report_and_notify_of_a_waiting_spec_show_the_reason
- 承認したセッションの記録に spec を足す: plugins/spec-autopilot/tests/test_autopilot.py::test_approve_records_the_spec_for_the_approving_session
- 再開したセッションの記録に spec を足す: plugins/spec-autopilot/tests/test_autopilot.py::test_resume_records_the_spec_for_the_session

## 前提
- 目的に届く: 承認のときに依る spec を 1 本に決めた後の spec（依る spec との対の記録を持つ）は、どのセッションで A を戻しても、その時点で古い記録が消える。対を持たない後の spec は、その spec の次の next まで残る（非目標）
- 運用: なし（承認・再開・引き継ぎのコマンドの中で動き、人の手順は増えない）
- 普通のやり方: 状態を変えた側が、その状態から導いた記録（キャッシュ）を同じ処理の中で捨てる（書いた側が無効にする write-invalidate。今の lineup.py next の clear_wait と同じ形）
- 過去: waiting_on は cut-needless-approvals の子 cna-1（着手を待つ spec を block にしない）で入り、その評価役が low としてこの件を挙げた（Issue #248。`gh pr list --state all --search 248` と、全 ref の docs/specs の spec.md の git grep で、同じ Issue を直す PR・spec は 0 件）
- 前提: A を approve で承認し直しても、B の waiting_on は残り、status が古い理由を出す
  - コマンド: `python3 -m pytest <一時のテスト: a・b を --queue で承認、a に着手、a を block、next、user_says、approve a>` → a は building、b の status に「今は待つ: 依る spec 2026-12-04-a が block」が出る（origin/main の b9ee3adf。一時のテストは消した）
- 前提: waiting_on を消すのは lineup.py の start と clear_wait だけで、approve・resume は B に触れない
  - path: plugins/spec-autopilot/scripts/lineup.py:156（start の pop）、plugins/spec-autopilot/scripts/lineup.py:239-241（clear_wait）
- 前提: A を block から戻す道（approve の building と queued、--by-advisor、外の原因の resume）は、どれも take_over を通る
  - path: plugins/spec-autopilot/scripts/autopilot.py:1048-1056（enqueue）、plugins/spec-autopilot/scripts/autopilot.py:1128-1133（cmd_approve）、plugins/spec-autopilot/scripts/autopilot.py:1226-1234（cmd_resume）
- 前提: 後の spec を --queue で承認するとき、依る spec が 1 本に決まれば、repo の外の lineup-after.json に「後の spec の絶対パス → 依る spec の絶対パス」の対を書く。セッションによらず読める
  - path: plugins/spec-autopilot/scripts/autopilot.py:1048-1052（enqueue が remember を呼ぶ）、plugins/spec-autopilot/scripts/autopilot.py:1028-1045（remember が resolve した絶対パスで書く）、plugins/spec-autopilot/scripts/after.py:18-34（pairs_file・pairs）
- 前提: 「依る spec が block」の待ちは、依る spec を引けたときだけ書き、引けた依る spec はふつう承認のときに対を書いたもの
  - path: plugins/spec-autopilot/scripts/lineup.py:143-151（dependency）、plugins/spec-autopilot/scripts/lineup.py:279-281（block の待ち）
- 前提: session.py・after.py は scripts のうち stages だけを import する決まりがテストにある
  - path: plugins/spec-autopilot/tests/test_import_layers.py:233-237、plugins/spec-autopilot/tests/test_import_layers.py:325
- 前提: autopilot.py は 1,511 行で、利用者の規則の目安（1 ファイル 1,500 行）を超えている
  - コマンド: `指標を測る道具のコマンド（ファイルの行数）: plugins/spec-autopilot/scripts/autopilot.py` → 1511
- 前提: lineup-after.json を読み書きする scripts のファイルは autopilot.py（remember が書く）と after.py（pairs が読む）の 2 つ
  - コマンド: `grep -l "pairs_file()" plugins/spec-autopilot/scripts/*.py` → autopilot.py・after.py の 2 件
- 前提: take_over（10 行）と remember（18 行）を移し、import を 1 行足すと、autopilot.py は 1,500 行以下になる
  - path: plugins/spec-autopilot/scripts/autopilot.py:261-269、plugins/spec-autopilot/scripts/autopilot.py:1028-1046
- 前提: テストは autopilot.remember を属性で呼ぶので、autopilot.py が after から import すれば今のまま通る
  - path: plugins/spec-autopilot/tests/test_lineup.py:890

## 作り方
先にリファクタを挙動を変えない commit にする: take_over（spec を自走させるセッションの記録に足す）を autopilot.py から新しい waits.py へ、対の記録を書く remember を after.py（対の記録を読む側）へ移す。その後、記録に足した後に、依る spec との対の記録（lineup-after.json）で依る spec が d の後の spec を引き、phase が queued で waiting_on があれば、それを消して保存する。A を block から戻す道は全部 take_over を通るので、1 か所で足りる。対の記録はセッションによらないので、別のセッションが承認した後の spec にも効く。対の記録が読めないときは何も消さず（次の next が今のまま、読めない理由で後の spec を block にする）、承認・再開は止めない。A がまだ待たせる状態なら、次の lineup.py next が今のまま書き直す。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | approve は building・queued のどちらでも take_over を通るので、そこで対の記録から B を引いて waiting_on を消す。status・report は waiting_on が無ければ待ちの行を出さない | 全部 |
| R2 | 外の原因の resume も take_over を通るので、同じ処理で消える | 全部 |
| R3 | 消すのは、対の記録で依る spec が d の spec だけにする | 全部 |
| R4 | take_over を waits.py へ、remember を after.py へ移す | 全部 |
| R5 | 移すだけの commit で、全量のテストを回す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | a・b を --queue で承認し、a を block にして next、人の発言の後に approve a（素の承認と --queue の 2 通りと、b を承認したのと別のセッションでの承認）。b の state.json・status・overnight.py report を見る自動テスト | base で落ち、tip で通る |
| R2 | 手元で実物 | 同じ形で a を外の原因の block にして resume a。b の state.json を見る自動テスト | base で落ち、tip で通る |
| R3 | 手元で実物 | a に依らない c に waiting_on を書いておき、a を承認し直した後の c の state.json を見る自動テスト | c の waiting_on が承認し直しの前と同じ |
| R4 | 手元で実物 | 前提と同じコマンド（ファイルの行数と、pairs_file() を呼ぶファイルの数）を、リファクタの前と後で回して並べる | autopilot.py が 1,500 行以下、対の記録を読み書きするファイルが 1、ほかの指標（after.py・waits.py の行数）が目安の中で、移しただけでない（対を読み書きする処理が 1 つのファイルに集まる） |
| R5 | 手元で実物 | リファクタの commit で全量のテストを回し、テストの差分を見る | 全部通り、テストの差分が test_import_layers.py の remember の置き場の行だけ |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: bug-fix、refactor

## モデル

## 自走の範囲
- 範囲: マージまで
- QA の環境:
- QA の書き込み先:
- デプロイの起動:
- デプロイの確かめ:
- ロールバック: revert の PR をマージし、デプロイの完了を確かめる
- 通知: なし
- AWS の profile: なし

## 止まる条件
- 合意した要件のどれかを満たす方法が無いと分かったとき（その要件だけを park に積み、ほかを進める。どの要件も進められないときだけ block）
- 承認した自走の範囲の外の操作が要るとき（実行せずに park に積む）
