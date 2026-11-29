# ladder.py の cmd_setup・report_lines の複雑度を 20 以下に下げる

- ADR: docs/adr/2026-11-29-r2-ladder.md

## 目的
人の発言:「結合度　凝集度　複雑さ 等々の必要なソフトウェアメトリクスを指標にして欲しい」「リファクタの spec」「承認する」「次の子へ進む」「次の子へ進む」「親の基準を緩める」「承認する」「入口として扱う」「承認する」「R2 を先に回す」「並列で進められるところは進めて」。親の spec（2026-11-28-metrics-refactor-goal）の R2・R5 のうち、ladder.py の分を受け持つ。親の R2 は「循環的複雑度が 20 を超える関数は 0 本になり、変える前に 20 を超えていた関数で値が上がったものは無い」と決め、子 3 は複雑度の高い順に、早期 return・条件の塊の抽出・分岐の表で下げると決めた。

観測: main の f0c8ca4 で測ると、scripts の複雑度が 20 を超える関数は 15 本あり、ladder.py には cmd_setup（28）・report_lines（25）の 2 本がある。

できあがったら、ladder.py の 2 本の複雑度は 20 以下になり、`ladder.py setup` の出力・終わり方・書く設定のファイルと、朝の報告の段を上げた行は変わらない。

## 要件
- R1: 測ったとき、ladder.py の cmd_setup・report_lines の循環的複雑度は 20 以下で、ladder.py に複雑度が 20 を超える関数は無い。
- R2: 測ったとき、指標の前後の比べ方で悪化が無く、「移しただけ」と出ず、ladder.py の LCOM4 は今の値（4）以下、import の輪は 0 のままになる。
- R3: テストの全量が通り、テストの期待は変えない。report_lines の戻り値と、cmd_setup の標準出力・終わりの値・SystemExit の文・書いた設定のファイルの中身は、変える前と後で同じ入力に同じになる。

## 非目標
- ladder.py の LCOM4 を 2 以下にすること（親の R3 の子で扱う）
- ladder.py 以外のファイルの複雑度（ほかの子で扱う）
- 関数の長さ（nloc）と引数の数（params）を目標にすること（親の作り方のとおり、複雑度を下げる抽出で一緒に下がる分だけ）
- 判定・文・順・CLI の出力・エラー文を変えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/ladder.py:151-169（report_lines）
- 変える: plugins/spec-autopilot/scripts/ladder.py:326-351（cmd_setup）
- 呼び出し元: plugins/spec-autopilot/scripts/morning.py:108
  - メモ: 朝の報告が report_lines を呼ぶ
- 呼び出し元: plugins/spec-autopilot/scripts/ladder.py:364
  - メモ: main が setup の副コマンドで cmd_setup を呼ぶ
- 手本: plugins/spec-autopilot/scripts/ladder.py:292（accepted_lines。表から行を導く小さい関数）
- 同じ入力: SPEC_AUTOPILOT_HOME、CLAUDE_CODE_SESSION_ID、raises、reviews
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_ladder.py plugins/spec-autopilot/tests/test_ladder_setup.py plugins/spec-autopilot/tests/test_init_models.py plugins/spec-autopilot/tests/test_input_kinds.py -q -n auto
  - メモ: ladder を参照するテストのうち、触ってはいけない test_autopilot.py・test_import_layers.py と、版数を見る test_spec_autopilot_wiring.py を除いたもの。全量は PR の CI が回す（CLAUDE.md:5）

## 変えない挙動
- テストの全量: plugins/spec-autopilot/tests/
- 段の設定の読み書き: plugins/spec-autopilot/tests/test_ladder_setup.py
- 段の上げ方と朝の報告の行: plugins/spec-autopilot/tests/test_ladder.py

## 前提
- 目的に届く: この子の後、scripts の複雑度が 20 を超える関数は 13 本残る。親の R2 は、後の子が全部を受け持ったときに届く
- 運用: 指標は repo の外の測る道具（refactor-metrics の skill）で測る。評価役は、手元の道具で着手の commit と tip を比べる
- 普通のやり方: 複雑度は、早期 return・条件の塊の抽出・分岐の表（dict）への置き換えで下げる（親の spec の作り方の子 3）
  - メモ: 親の spec の作り方、この spec の ADR
- 前提: 人は、親の spec の R4 の残りより先に R2 の子を回し、ファイルが重ならない子を並列のセッションで回すと決めた（目的の人の発言「R2 を先に回す」「並列で進められるところは進めて」）
  - 未確認: 人の発言で、repo のファイルには親の spec の順（R4 → R2）しか無い
- 過去: 前の R2 の子（2026-11-29-r2-deploy・2026-11-29-r2-transcript）は、中身を変えずに条件の塊を同じファイルの小さい関数と表に抜き出し、変える前と後の実装を並べて import して同じ入力の戻り値を突き合わせた
  - メモ: docs/specs/2026-11-29-r2-deploy/spec.md
- 前提: report_lines は、raises が空なら [] を返し、実装役の段上げの要件ごとに上げた後の最後のレビューで high が無いかを見て、タスクごとに束ね、件数と割合の行と、raises の順の段上げの行を返す
  - path: plugins/spec-autopilot/scripts/ladder.py:153-154（空なら []）、plugins/spec-autopilot/scripts/ladder.py:155-163（要件とタスク）、plugins/spec-autopilot/scripts/ladder.py:164-169（行）
- 前提: cmd_setup は、--session なら置き場を決めて無ければ SystemExit、--reset なら検査して消して返し、それ以外は段の検査・書き込み・セッションの読み替えの行の順に進む
  - path: plugins/spec-autopilot/scripts/ladder.py:328-331（--session）、plugins/spec-autopilot/scripts/ladder.py:333-338（--reset）、plugins/spec-autopilot/scripts/ladder.py:339-351（検査と書き込みと読み替え）
- 前提: ladder.py の 2 本は、テストの中でモジュールの名前を差し替えて（monkeypatch して）呼ばれていない
  - コマンド: `grep -rn "setattr(ladder" plugins/spec-autopilot/tests/` → 0 件
- 前提: 着手の前の値は、ladder.py の fan-out 1・fan-in 4・LCOM4 4、cmd_setup 28・report_lines 25
  - コマンド: `uv run -q --with lizard python <refactor-metrics の skill>/scripts/measure.py plugins/spec-autopilot/scripts --json` → ladder.py は fan_out 1・fan_in 4・lcom4 4、cmd_setup 28・report_lines 25
- 前提: 抜き出した関数は元の関数から呼ばれるので、ladder.py の LCOM4 は上がらない
  - 未確認: 抜き出す前の repo の中では確かめられない。評価役が着手の commit と tip で測る

## 作り方
この spec の ADR のとおり、中身（判定・文・順・戻り値・例外）を変えずに、条件の塊を ladder.py の中の小さい関数に抜き出す。report_lines は、要件ごとの通ったかの判定・タスクへの束ね・行の組み立てを別の関数にする。cmd_setup は、--session の置き場の決め方・--reset の処理・段の検査・セッションの読み替えの行を別の関数にし、cmd_setup はそれらを元の順に呼ぶだけにする。早期 return と SystemExit は、元の関数と同じ位置・同じ文で起きるようにする。抜き出した関数も複雑度は 20 以下にし、引数は 5 以下にする。新しいモジュールは作らない。

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 着手の commit と tip で指標の道具を回し、ladder.py の関数の複雑度を読む | cmd_setup・report_lines が 20 以下で、ladder.py に 20 を超える関数が 0 本 |
| R2 | 手元で実物 | 着手の commit を前、tip を後にして、指標の前後の比べ方を回す | 悪化 0、「移しただけ」と出ない、ladder.py の LCOM4 が 4 以下、輪が 0 |
| R3 | 手元で実物 | 回帰テストを回す。着手の commit と tip の ladder.py を並べて import し、report_lines には raises が空・評価役の段上げだけ・上げた後のレビューが無い・最後のレビューに high がある・タスクの行に無い要件・rows が None のものを、cmd_setup には一時の SPEC_AUTOPILOT_HOME で --session の有無と id の有無・--reset（all・役・不正な役・ほかの段と一緒）・受けない段・段なし・相談と検証と照合の段・実装と評価の段を渡し、戻り値・標準出力・SystemExit の文・書いた設定のファイルの中身を突き合わせる。全量は PR の CI で回す | 回帰テストが通り、突き合わせた値が全部同じで、テストの差分に期待の変更が無く、マージの前に CI の全量が通る |

- 目的の確かめ: R1

## 制約
- 予算: 45 分
- 大きさ: M
- playbook: refactor
- 親 spec: 2026-11-28-metrics-refactor-goal
- 親の要件: R2、R5
- 触らない: scripts の autopilot.py・premises.py・consent.py・rootcause.py・light.py・overnight.py・review_rules.py・stages.py・watch.py と tests の test_import_layers.py・test_autopilot.py（並列のセッションの子が変えている）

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
