# transcript.py の anomalies の複雑度を 20 以下に下げる

- ADR: docs/adr/2026-11-29-r2-transcript.md

## 目的
人の発言:「結合度　凝集度　複雑さ 等々の必要なソフトウェアメトリクスを指標にして欲しい」「リファクタの spec」「承認する」「次の子へ進む」「次の子へ進む」「親の基準を緩める」「承認する」「入口として扱う」「承認する」「R2 を先に回す」。親の spec（2026-11-28-metrics-refactor-goal）の R2・R5 のうち、transcript.py の分を受け持つ。親の R2 は「循環的複雑度が 20 を超える関数は 0 本になり、変える前に 20 を超えていた関数で値が上がったものは無い」と決め、子 3 は複雑度の高い順に、早期 return・条件の塊の抽出・分岐の表で下げると決めた。

観測: main の 70a9254 で測ると、scripts の複雑度が 20 を超える関数は 19 本あり、いちばん高いのは transcript.py の anomalies（53）。

できあがったら、anomalies の複雑度は 20 以下になり、done の朝の報告と Stop hook が数える異常の件数は変わらない。

## 要件
- R1: 測ったとき、transcript.py の anomalies の循環的複雑度は 20 以下で、transcript.py に複雑度が 20 を超える関数は無い。
- R2: 測ったとき、指標の前後の比べ方で悪化が無く、「移しただけ」と出ず、transcript.py の LCOM4 は今の値（2）以下、import の輪は 0 のままになる。
- R3: テストの全量が通り、テストの期待は変えない。anomalies は、変える前と後で同じ transcript と引数に同じ値を返し、同じ例外を投げる。

## 非目標
- transcript.py 以外のファイルの複雑度（後の子で扱う）
- 関数の長さ（nloc）と引数の数（params）を目標にすること（親の作り方のとおり、複雑度を下げる抽出で一緒に下がる分だけ）
- 異常の型・数え方・朝の報告の文を変えること
- 版数を上げること

## 影響範囲
- 変える: plugins/spec-autopilot/scripts/transcript.py:70-140（anomalies）
- 呼び出し元: plugins/spec-autopilot/scripts/autopilot.py:1266
  - メモ: done の朝の報告が承認からの件数を数える。1277 も
- 呼び出し元: plugins/spec-autopilot/hooks/stop.py:439
  - メモ: Stop hook が時間の上限（deadline）の中で数える。test_stop_bounds.py を回帰テストに入れる
- 手本: plugins/spec-autopilot/scripts/transcript.py:62（_polls。1 つの tool の呼び出しの判定を抜き出した小さい関数）
- 同じ入力: なし
- 回帰テスト: python3 -m pytest plugins/spec-autopilot/tests/test_anomalies.py plugins/spec-autopilot/tests/test_stop_bounds.py plugins/spec-autopilot/tests/test_stages.py plugins/spec-autopilot/tests/test_import_layers.py -q -n auto
  - メモ: anomalies を回すテストと Stop hook の時間の上限のテストと import の層のテスト。全量は PR の CI が回す（CLAUDE.md:5）

## 変えない挙動
- テストの全量: plugins/spec-autopilot/tests/
- 異常の数え方: plugins/spec-autopilot/tests/test_anomalies.py

## 前提
- 目的に届く: この子の後、scripts の複雑度が 20 を超える関数は 18 本残る。親の R2 は、後の子が全部を受け持ったときに届く
- 運用: 指標は repo の外の測る道具（refactor-metrics の skill）で測る。評価役は、手元の道具で着手の commit と tip を比べる
- 普通のやり方: 複雑度は、早期 return・条件の塊の抽出・分岐の表（dict）への置き換えで下げる（親の spec の作り方の子 3）
  - メモ: 親の spec の作り方、この spec の ADR
- 前提: 人は、親の spec の R4 の残り（2026-11-29-hidden-deps と出し直しの 0 件の判定の子）より先に、R2 の子を回すと決めた（目的の人の発言「R2 を先に回す」）
  - 未確認: 人の発言で、repo のファイルには親の spec の順（R4 → R2）しか無い
- 過去: R4 の子は、中身を変えずに関数とモジュールを移し、着手の commit と tip で同じ筋書きの出力を突き合わせて確かめた
  - メモ: docs/specs/2026-11-29-reexports-entries/spec.md
- 前提: anomalies は、transcript の行を 1 本のループで読み、assistant の行（tool の呼び出し）・tool の結果の行・人の行を、7 つの局所変数（on・own・agents・tools・streak・waiting・ended）で状態を持ちながら数える
  - path: plugins/spec-autopilot/scripts/transcript.py:74-78（局所変数）、plugins/spec-autopilot/scripts/transcript.py:79-140（ループ）
- 前提: anomalies は、ループの途中で done の出力を見たら件数を返し、終わりまで承認の出力が無ければ None を返し、deadline を過ぎたら transcript_lines が Overdue を投げる
  - path: plugins/spec-autopilot/scripts/transcript.py:123-124（done で返す）、plugins/spec-autopilot/scripts/transcript.py:140（None）、plugins/spec-autopilot/scripts/transcript.py:52（transcript_lines）
- 前提: transcript.py は scripts のほかのモジュールを import しない
  - コマンド: `grep -nE "^(import|from) " plugins/spec-autopilot/scripts/transcript.py` → 標準ライブラリだけ
- 前提: テストが transcript のモジュールで差し替えるのは anomalies 自身だけで、抜き出す関数を差し替えるテストは無い
  - コマンド: `grep -rnE "setattr\((tr|transcript)\b" plugins/spec-autopilot/tests/` → test_stop_bounds.py:89 の `monkeypatch.setattr(tr, "anomalies", counted)` だけ（anomalies を呼ばずに置き換える）
- 前提: 着手の前の値は、transcript.py の fan-out 0・fan-in 2・LCOM4 2、anomalies の複雑度 53
  - コマンド: `uv run -q --with lizard python <refactor-metrics の skill>/scripts/measure.py plugins/spec-autopilot/scripts --json` → transcript.py は fan_out 0・fan_in 2・lcom4 2、anomalies は ccn 53

## 作り方
この spec の ADR のとおり、中身（数え方・順・戻り値・例外）を変えずに、ループの中の行の種類ごとの処理を transcript.py の中の小さい関数に抜き出す。7 つの局所変数は、抜き出した関数が読み書きできるよう 1 つの dict にまとめる。行の種類（assistant・tool の結果・人）ごとの処理を別の関数にし、anomalies は行を読んで種類ごとの関数を呼び、done で返すか終わりに None を返すだけにする。早期 return は、元の関数と同じ戻り値になるときだけ使う。抜き出した関数も複雑度は 20 以下にし、引数は 5 以下にする。新しいモジュールは作らない。

## QA の方向性
| 要件 | 段 | 確かめ方 | 合格基準 |
|---|---|---|---|
| R1 | 手元で実物 | 着手の commit と tip で指標の道具を回し、transcript.py の関数の複雑度を読む | anomalies が 20 以下で、transcript.py に 20 を超える関数が 0 本 |
| R2 | 手元で実物 | 着手の commit を前、tip を後にして、指標の前後の比べ方を回す | 悪化 0、「移しただけ」と出ない、transcript.py の LCOM4 が 2 以下、輪が 0 |
| R3 | 手元で実物 | 回帰テストを回す。着手の commit と tip の transcript.py を並べて import し、tests/test_anomalies.py の fixture と同じ形の transcript（4 つの型のそれぞれ、wait と resume、subagent の行、Desktop の前景の agent、承認の出力が無いもの、done で終わるもの、since があるもの、壊れた行、deadline を過ぎるもの）に anomalies を回して戻り値と例外を突き合わせる。手元の transcript があれば、それにも回す。全量は PR の CI で回す | 回帰テストが通り、突き合わせた戻り値と例外が全部同じで、テストの差分に期待の変更が無く、マージの前に CI の全量が通る |

- 目的の確かめ: R1

## 制約
- 予算: 45 分
- 大きさ: M
- playbook: なし（refactor の playbook は手元の plugin を更新するまで lint が読めない）
- 親 spec: 2026-11-28-metrics-refactor-goal
- 親の要件: R2、R5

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
