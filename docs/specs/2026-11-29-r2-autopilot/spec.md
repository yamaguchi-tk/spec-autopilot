# autopilot.py の lint・impact・check・evidence_problem と premises.py の check の複雑度を 20 以下に下げる

- ADR: docs/adr/2026-11-29-r2-autopilot.md

## 目的
人の発言:「結合度　凝集度　複雑さ 等々の必要なソフトウェアメトリクスを指標にして欲しい」「リファクタの spec」「承認する」「次の子へ進む」「次の子へ進む」「親の基準を緩める」「承認する」「入口として扱う」「承認する」「R2 を先に回す」「並列で進められるところは進めて」「作って」。親の spec（2026-11-28-metrics-refactor-goal）の R2・R5 のうち、autopilot.py と premises.py の分を受け持つ。親の R2 は「循環的複雑度が 20 を超える関数は 0 本になり、変える前に 20 を超えていた関数で値が上がったものは無い」と決め、子 3 は複雑度の高い順に、早期 return・条件の塊の抽出・分岐の表で下げると決めた。

観測: main の 8b27541 に hidden-deps の done の記録を足した commit で測ると、autopilot.py には lint（45）・impact（28）・check（27）・evidence_problem（25）の 4 本があり、hidden-deps（PR 152）が autopilot.py から移した premises.py の check（28）も 20 を超える。autopilot.py の分は hidden-deps が同じファイルを変えるので後に回していた。

できあがったら、5 本の複雑度は 20 以下になり、lint・approve・check・done の出力とエラー文・NOTE の順は変わらない。

## 要件
- R1: 測ったとき、autopilot.py の lint・impact・check・evidence_problem と premises.py の check の循環的複雑度は 20 以下で、autopilot.py と premises.py に複雑度が 20 を超える関数は無い。
- R2: 測ったとき、指標の前後の比べ方で悪化が無く、「移しただけ」と出ず、autopilot.py の LCOM4 は今の値（9）以下、premises.py の LCOM4 は今の値（1）以下、import の輪は 0 のままで、autopilot.py は 1,500 行以下になる。
- R3: テストの全量が通り、テストの期待は変えない。lint の (errors, warnings)、impact の戻り値、check の (errors, notes)、evidence_problem の戻り値、premises.check の (errors, notes) は、変える前と後で同じ入力に同じ値（エラーと NOTE の順を含む）を返し、同じ例外を上げる。

## 非目標
- autopilot.py の 20 以下の関数（diff_size 20・cmd_approve 20・cmd_review 20 など）を下げること
- autopilot.py の LCOM4 を 2 以下にすること（親の R3 の子で扱う）
- overnight.py・review_rules.py・stages.py・watch.py の複雑度（並列のセッションの子が受け持つ）
- 関数の長さ（nloc）と引数の数（params）を目標にすること（親の作り方のとおり、複雑度を下げる抽出で一緒に下がる分だけ）
- 判定・文・順・CLI の出力・エラー文を変えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/autopilot.py:273-330（impact）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:450-522（lint）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:553-620（check）
- 変える: plugins/spec-autopilot/scripts/autopilot.py:682-726（evidence_problem）
- 変える: plugins/spec-autopilot/scripts/premises.py:38-78（check）
- 呼び出し元: plugins/spec-autopilot/scripts/lineup.py:122
  - メモ: 着手のときの lint。ほかに autopilot.py の 831・859・860・904 と light.py:41 が lint を呼ぶ
- 呼び出し元: plugins/spec-autopilot/hooks/stop.py:87
  - メモ: Stop hook の check。ほかに autopilot.py の 952・960・1063 と overnight.py:470 が check を呼ぶ
- 呼び出し元: plugins/spec-autopilot/scripts/overnight.py:82
  - メモ: QA の行の証拠の検査が evidence_problem を呼ぶ。autopilot.py:614 も呼ぶ。impact は autopilot.py の 395・501、premises.check は autopilot.py:480 だけが呼ぶ
- 手本: plugins/spec-autopilot/scripts/deploy.py:103（scope_lint。前の子 r2-deploy が値の形の検査を表と小さい関数に分けた形）
- 同じ入力: spec.md、state.json、qa.md、evidence
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_autopilot.py plugins/spec-autopilot/tests/test_qa_evidence.py plugins/spec-autopilot/tests/test_stop_bounds.py plugins/spec-autopilot/tests/test_consent.py plugins/spec-autopilot/tests/test_consent_adr.py plugins/spec-autopilot/tests/test_import_layers.py plugins/spec-autopilot/tests/test_light.py plugins/spec-autopilot/tests/test_lineup.py plugins/spec-autopilot/tests/test_size.py plugins/spec-autopilot/tests/test_stages.py plugins/spec-autopilot/tests/test_overnight.py plugins/spec-autopilot/tests/test_advisor_approval.py -q -n auto
  - メモ: lint・check・証拠・前提の節を回すテスト。全量は PR の CI が回す（CLAUDE.md:5）

## 変えない挙動
- テストの全量: plugins/spec-autopilot/tests/
- lint と check の出力: plugins/spec-autopilot/tests/test_autopilot.py
- QA の証拠の読み方: plugins/spec-autopilot/tests/test_qa_evidence.py
- Stop hook の走査の上限: plugins/spec-autopilot/tests/test_stop_bounds.py

## 前提
- 目的に届く: この子の後、scripts の複雑度が 20 を超える関数は、並列のセッションの子が受け持つ overnight.py・review_rules.py・stages.py・watch.py の分だけになり、それが終われば親の R2 に届く
- 運用: 指標は repo の外の測る道具（refactor-metrics の skill）で測る。評価役は、手元の道具で着手の commit と tip を比べる
  - path: docs/specs/2026-11-28-metrics-refactor-goal/spec.md:85（親の spec の運用）
- 普通のやり方: 複雑度は、早期 return・条件の塊の抽出・分岐の表（dict）への置き換えで下げる（親の spec の作り方の子 3）
  - メモ: 親の spec の作り方、この spec の ADR
- 過去: 前の R2 の子（2026-11-29-r2-deploy・2026-11-29-r2-ladder）は、中身を変えずに条件の塊を同じファイルの小さい関数と表に抜き出し、変える前と後の実装を並べて import して同じ入力の戻り値を突き合わせた。r2-deploy では、抜き出しで記録を読む順が変わり、壊れた入力で例外を上げなくなった欠陥を評価役が見つけた
  - メモ: docs/specs/2026-11-29-r2-deploy/spec.md
- 前提: lint は、節・要件・QA の方向性・予算・前提・制約・既存の repo の節・自分の ADR の語・段と範囲の規則・夜通しの前提・ADR の段の行・曖昧な語の順に errors と warnings を積み、途中で返らない
  - path: plugins/spec-autopilot/scripts/autopilot.py:457-522（積む順）
- 前提: check は、承認されていない・spec.md が無いときだけ先に返り、それ以外は errors と notes を積んで返す
  - path: plugins/spec-autopilot/scripts/autopilot.py:557-560（先に返る 2 つ）
- 前提: 5 本は、テストの中で autopilot・premises の名前を差し替えて（monkeypatch して）呼ばれていない。差し替えるのは premises.at_start と、autopilot の cmd_ の関数だけ
  - コマンド: `grep -rn "setattr(autopilot\|setattr(ap\b\|setattr(premises" plugins/spec-autopilot/tests/` → test_autopilot.py の premises.at_start と、test_spec_command.py・test_goal_command.py の cmd_ だけ
- 前提: 着手の前の値は、autopilot.py の LCOM4 9・fan-out 20・1,304 行、premises.py の LCOM4 1・fan-out 1、lint 45・impact 28・check 27・evidence_problem 25・premises.check 28
  - コマンド: `uv run -q --with lizard python <refactor-metrics の skill>/scripts/measure.py plugins/spec-autopilot/scripts --json` → 上の値（main の 8b27541 に hidden-deps の done の記録を足した commit で測った）
- 前提: 抜き出した関数は元の関数から呼ばれるので、autopilot.py・premises.py の LCOM4 は上がらない
  - 未確認: 抜き出す前の repo の中では確かめられない。評価役が着手の commit と tip で測る

## 作り方
この spec の ADR のとおり、中身（判定・文・順・戻り値・例外）を変えずに、条件の塊を同じファイルの中の小さい関数に抜き出す。lint は、節と要件の検査・前提と制約の検査・既存の repo の節と大きさの検査・段と範囲と夜通しの前提の検査を別の関数にし、lint はそれらを元の順に呼んで errors と warnings を積むだけにする。check は先に返る 2 つを残し、後ろの検査の塊を別の関数にする。impact・evidence_problem・premises.check は、行の種類ごとの分岐と突き合わせの塊を別の関数にする。state.json と spec.md を読む回数と順は変えない。抜き出した関数も複雑度は 20 以下にし、引数は 5 以下にする。新しいモジュールは作らない。

## 要件と作り方
| 要件 | 作り方 | 満たすか |
|---|---|---|
| R1 | 5 本の中の条件の塊を同じファイルの小さい関数に抜き出し、元の関数はそれらを順に呼ぶだけにする | 全部 |
| R2 | 抜き出した関数は元の関数からだけ呼ばれ、新しい import とモジュールを足さない | 全部 |
| R3 | 中身・読む順・積む順を変えずに移し、変える前と後の実装を並べて同じ入力の戻り値と例外を突き合わせるテストを先に足す | 全部 |

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 着手の commit と tip で指標の道具を回し、autopilot.py・premises.py の関数の複雑度を読む | 5 本が 20 以下で、2 つのファイルに 20 を超える関数が 0 本 |
| R2 | 手元で実物 | 着手の commit を前、tip を後にして、指標の前後の比べ方を回す | 悪化 0、「移しただけ」と出ない、autopilot.py の LCOM4 が 9 以下、premises.py の LCOM4 が 1 以下、輪が 0、autopilot.py が 1,500 行以下 |
| R3 | 手元で実物 | 回帰テストと足したテストを回す。着手の commit と tip の autopilot.py・premises.py を並べて import し、テストの fixture と同じ形の spec と state.json・qa.md・evidence（節が無い・要件が無い・重複・予算が無い・前提の行の誤り・大きさの誤り・既存の repo の節が無い・依る spec の承認・L の申告・自分の ADR の語・曖昧な語、check の承認されていない・spec.md が無い・stage が pr・QA の行の誤り・証拠のテストが無い）に lint・impact・check・evidence_problem・premises.check を回して戻り値と例外を突き合わせる。全量は PR の CI で回す | 回帰テストと足したテストが通り、突き合わせた値と例外が全部同じで、テストの差分に期待の変更が無く、マージの前に CI の全量が通る |

- 目的の確かめ: R1

## 制約
- 予算: 60 分
- 大きさ: M
- playbook: refactor
- 親 spec: 2026-11-28-metrics-refactor-goal
- 親の要件: R2、R5
- 触らない: scripts の overnight.py・review_rules.py・stages.py・watch.py（並列のセッションの子が変えている）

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
- 指標の前後の比べ方で悪化が出て、直すと別の指標が悪化するとき（その要件を park に積み、朝の報告に書く）
